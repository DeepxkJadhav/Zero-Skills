# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 9 Learning & Evolution Manager with versioned ledger, rollback, and core protection."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.models import utc_now_iso
from zero_skills.core.rules import ImmutableCoreRules
from zero_skills.learning.evaluator import LearningEvaluator
from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance


class EvolutionManager:
    """Applies auditable, evaluated, reversible learning updates while guarding immutable rules."""

    def __init__(
        self,
        workspace_root: Path,
        memory: MemoryManager,
        core_rules: Optional[ImmutableCoreRules] = None,
    ) -> None:
        self._root = Path(workspace_root).resolve()
        self._ledger_path = self._root / ".zero_state" / "evolution_ledger.jsonl"
        self._memory = memory
        self._core_rules = core_rules or ImmutableCoreRules.default()
        self._evaluator = LearningEvaluator()
        self._entries: Dict[str, Dict[str, Any]] = {}
        self._load_ledger()

    def _load_ledger(self) -> None:
        if not self._ledger_path.is_file():
            return
        for raw_line in self._ledger_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(record, dict):
                continue
            if record.get("event") == "rollback":
                target_id = record.get("evolution_id")
                if target_id in self._entries:
                    self._entries[target_id]["rolled_back"] = True
                    self._entries[target_id]["rollback_timestamp"] = record.get("ts")
            elif "evolution_id" in record:
                self._entries[record["evolution_id"]] = record

    def attempt_core_rule_modification(self, target_path: str, proposed_change: str) -> None:
        """Hard guard blocking any learning mechanism from weakening immutable core rules."""
        self._core_rules.verify_integrity()
        raise PermissionError(
            f"CORE-004 Violation: Evolution engine cannot modify immutable core target '{target_path}'."
        )

    def propose_and_apply_procedure_update(
        self,
        name: str,
        domain: str,
        new_steps: List[str],
        baseline_outcomes: List[bool],
        candidate_outcomes: List[bool],
        rationale: str,
    ) -> Dict[str, Any]:
        """Evaluate candidate procedure via A/B check; apply with rollback metadata only if approved."""
        self._core_rules.verify_integrity()
        eval_res = self._evaluator.compare_baseline_vs_candidate(baseline_outcomes, candidate_outcomes)
        if not eval_res["approved"]:
            return {"applied": False, "evaluation": eval_res}

        existing = self._memory.procedural.get_procedure(name)
        prev_version = int(existing["version"]) if existing else 0
        max_hist_version = (
            max((int(h["version"]) for h in existing["history"]), default=prev_version)
            if existing
            else 0
        )
        next_version = max(prev_version, max_hist_version) + 1
        self._memory.procedural.register_procedure(
            name=name,
            domain=domain,
            steps=list(new_steps),
            version=next_version,
            provenance=MemoryProvenance.EXECUTED,
        )

        evo_id = f"evo-{uuid.uuid4().hex[:8]}"
        entry = {
            "evolution_id": evo_id,
            "kind": "procedure_update",
            "name": name,
            "previous_version": prev_version,
            "new_version": next_version,
            "rationale": rationale,
            "evaluation": eval_res,
            "rolled_back": False,
            "timestamp": utc_now_iso(),
        }
        self._entries[evo_id] = entry
        self._append_ledger(entry)
        return {
            "applied": True,
            "evolution_id": evo_id,
            "previous_version": prev_version,
            "version": next_version,
            "evaluation": eval_res,
        }

    def rollback(self, evolution_id: str) -> Dict[str, Any]:
        entry = self._entries.get(evolution_id)
        if entry is None:
            raise KeyError(f"Evolution entry '{evolution_id}' not found.")
        if entry["kind"] == "procedure_update":
            if entry["previous_version"] >= 1:
                self._memory.procedural.rollback(entry["name"], entry["previous_version"])
            elif not entry.get("rolled_back"):
                current = self._memory.procedural.get_procedure(entry["name"])
                if current is not None and int(current.get("version", 0)) == int(entry.get("new_version", 1)):
                    self._memory.procedural.remove_procedure(entry["name"])
        entry["rolled_back"] = True
        entry["rollback_timestamp"] = utc_now_iso()
        self._append_ledger({"event": "rollback", "evolution_id": evolution_id, "ts": entry["rollback_timestamp"]})
        return {"rolled_back": True, "evolution_id": evolution_id, "restored_version": entry["previous_version"]}

    def _append_ledger(self, record: Dict[str, Any]) -> None:
        self._ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self._ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
