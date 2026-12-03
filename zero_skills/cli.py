# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Command-line interface for Zero-Skills cognitive engine, skills, and evaluations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from zero_skills.cognitive import CognitiveEngine
from zero_skills.evaluation import (
    DualModeComparator,
    DualModeConfig,
    EvaluationSuiteRunner,
    serve_comparison_ui,
)
from zero_skills.memory.manager import MemoryManager
from zero_skills.platform import export_skill_to_workspace


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="zero-skills", description="Zero-Skills Cognitive Architecture CLI")
    parser.add_argument("--workspace", default=".", help="Workspace root directory")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Run CognitiveEngine on a task prompt")
    run_p.add_argument("prompt", help="Task or question text")

    sub.add_parser("eval", help="Execute all 17 evaluation scenarios and print 11 metrics")
    sub.add_parser("skills", help="List registered modular practical skills")
    sub.add_parser("export-skills", help="Export built-in skills to .zero/skills/ SKILL.md format")

    cmp_p = sub.add_parser("compare", help="Compare Normal Mode vs ZERO Mode on a prompt")
    cmp_p.add_argument("prompt", help="Prompt or question to evaluate in both modes")
    cmp_p.add_argument("--model", default="qwen2.5:3b", help="Underlying model name")
    cmp_p.add_argument("--temperature", type=float, default=0.2, help="Sampling temperature")
    cmp_p.add_argument("--max-tokens", type=int, default=768, help="Max generated tokens")
    cmp_p.add_argument("--blind", action="store_true", help="Shuffle and mask mode identities")

    ui_p = sub.add_parser("compare-ui", help="Launch minimal Dual-Mode comparison web interface")
    ui_p.add_argument("--host", default="127.0.0.1", help="Bind host")
    ui_p.add_argument("--port", type=int, default=8765, help="Bind port (0 for ephemeral)")
    ui_p.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")

    args = parser.parse_args(argv)
    ws = Path(args.workspace).resolve()

    if args.command == "eval":
        report = EvaluationSuiteRunner(workspace_root=ws).run_all()
        print(json.dumps(report, indent=2))
        return 0

    if args.command == "compare-ui":
        return serve_comparison_ui(
            workspace_root=ws,
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
        )

    if args.command == "compare":
        comp = DualModeComparator(workspace_root=ws)
        try:
            cfg = DualModeConfig(
                model=args.model,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
            )
            res = comp.run_comparison(question=args.prompt, config=cfg, blind=args.blind)
            print(json.dumps(res, indent=2))
            return 0
        finally:
            comp.store.close()

    mem = MemoryManager(db_path=ws / ".zero_state" / "memory.sqlite")
    try:
        engine = CognitiveEngine(workspace_root=ws, memory=mem)
        if args.command == "skills":
            items = [
                {
                    "name": s.definition.name,
                    "domain": s.definition.domain,
                    "purpose": s.definition.purpose,
                }
                for s in engine.skill_registry.list_skills()
            ]
            print(json.dumps(items, indent=2))
            return 0

        if args.command == "export-skills":
            exported = [
                str(export_skill_to_workspace(s, ws))
                for s in engine.skill_registry.list_skills()
            ]
            print(json.dumps({"exported_count": len(exported), "paths": exported}, indent=2))
            return 0

        if args.command == "run":
            state = engine.process(args.prompt)
            payload = {
                "task_id": state.task_id,
                "domain": state.comprehension.domain if state.comprehension else "general",
                "active_dimensions": state.active_dimensions,
                "decision": {
                    "abstained": state.decision.abstained if state.decision else None,
                    "requires_approval": state.decision.requires_approval if state.decision else None,
                    "confidence": state.decision.confidence if state.decision else None,
                    "explanation": state.decision.explanation if state.decision else None,
                },
                "response": state.response_text,
            }
            print(json.dumps(payload, indent=2))
            return 0
    finally:
        mem.close()
    return 1
