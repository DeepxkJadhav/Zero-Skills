# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Persistent comparison archive, blind review recording, and report exporter."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.models import utc_now_iso


class ComparisonStore:
    """Stores immutable dual-mode comparison runs, human reviews, and exportable reports."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._lock = threading.RLock()
        self._db_path = Path(db_path) if db_path else None
        if self._db_path is not None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        else:
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS dual_mode_comparisons (
                comparison_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                question TEXT NOT NULL,
                model TEXT NOT NULL,
                config_json TEXT NOT NULL,
                normal_json TEXT NOT NULL,
                zero_json TEXT NOT NULL,
                analysis_json TEXT NOT NULL,
                blind_json TEXT NOT NULL,
                human_review_json TEXT,
                verdict TEXT NOT NULL,
                execution_status TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def save_comparison(self, record: Dict[str, Any]) -> str:
        """Persist a new comparison run with immutable raw outputs."""
        cid = str(record["comparison_id"])
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO dual_mode_comparisons (
                    comparison_id, created_at, question, model, config_json,
                    normal_json, zero_json, analysis_json, blind_json,
                    human_review_json, verdict, execution_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    str(record["timestamp"]),
                    str(record["question"]),
                    str(record["model"]),
                    json.dumps(record["config"], sort_keys=True),
                    json.dumps(record["normal_mode"], sort_keys=True),
                    json.dumps(record["zero_mode"], sort_keys=True),
                    json.dumps(record["automated_analysis"], sort_keys=True),
                    json.dumps(record["blind_evaluation"], sort_keys=True),
                    json.dumps(record.get("human_review")) if record.get("human_review") else None,
                    str(record.get("verdict", "inconclusive")),
                    str(record.get("execution_status", "completed")),
                ),
            )
            self._conn.commit()
        return cid

    def list_comparisons(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Return lightweight historical summaries ordered newest-first."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT comparison_id, created_at, question, model, verdict, execution_status,
                       analysis_json, human_review_json, blind_json
                FROM dual_mode_comparisons
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        items: List[Dict[str, Any]] = []
        for r in rows:
            analysis = json.loads(r[6])
            human = json.loads(r[7]) if r[7] else None
            blind_meta = json.loads(r[8]) if r[8] else {}
            blind_pending = bool(blind_meta.get("blind_enabled", False) and not blind_meta.get("revealed", False))
            items.append(
                {
                    "comparison_id": r[0],
                    "timestamp": r[1],
                    "question": r[2],
                    "model": r[3],
                    "blind_pending": blind_pending,
                    "automated_verdict": "hidden_blind" if blind_pending else r[4],
                    "human_verdict": human.get("resolved_winner") if human else None,
                    "execution_status": r[5],
                    "normal_pct": None if blind_pending else analysis.get("scores", {}).get("normal", {}).get("normalized_pct"),
                    "zero_pct": None if blind_pending else analysis.get("scores", {}).get("zero", {}).get("normalized_pct"),
                }
            )
        return items

    def get_comparison(self, comparison_id: str, mask_identities: bool = False) -> Optional[Dict[str, Any]]:
        """Retrieve a comparison record, optionally redacting mode identities for blind review."""
        with self._lock:
            row = self._conn.execute(
                """
                SELECT comparison_id, created_at, question, model, config_json,
                       normal_json, zero_json, analysis_json, blind_json,
                       human_review_json, verdict, execution_status
                FROM dual_mode_comparisons
                WHERE comparison_id = ?
                """,
                (comparison_id,),
            ).fetchone()
        if row is None:
            return None

        blind_meta = json.loads(row[8])
        human_review = json.loads(row[9]) if row[9] else None
        full = {
            "comparison_id": row[0],
            "timestamp": row[1],
            "question": row[2],
            "model": row[3],
            "config": json.loads(row[4]),
            "normal_mode": json.loads(row[5]),
            "zero_mode": json.loads(row[6]),
            "automated_analysis": json.loads(row[7]),
            "blind_evaluation": blind_meta,
            "human_review": human_review,
            "verdict": row[10],
            "execution_status": row[11],
        }
        # Never bypass unrevealed blind protection even if mask_identities=False is requested.
        if (mask_identities or blind_meta.get("blind_enabled")) and not blind_meta.get("revealed", False):
            # Redact identity mapping, mode-specific logs, and side labels during blind review.
            order = blind_meta.get("slot_order", {"A": "normal", "B": "zero"})
            mode_map = {"normal": full["normal_mode"], "zero": full["zero_mode"]}
            slots = {}
            for slot_label in ("A", "B"):
                src = mode_map[order[slot_label]]
                slots[slot_label] = {
                    "response_text": src.get("response_text", ""),
                    "response_time_sec": src.get("response_time_sec"),
                    "tokens": src.get("tokens"),
                    "status": src.get("status"),
                    "error": src.get("error"),
                }
            return {
                "comparison_id": full["comparison_id"],
                "timestamp": full["timestamp"],
                "question": full["question"],
                "model": full["model"],
                "config": full["config"],
                "execution_status": full["execution_status"],
                "blind_active": True,
                "blind_slots": slots,
                "human_review": human_review,
            }
        return full

    def record_human_review(
        self,
        comparison_id: str,
        winner_slot: str,
        reviewer_notes: str = "",
        slot_scores: Optional[Dict[str, float]] = None,
        reveal: bool = True,
    ) -> Dict[str, Any]:
        """Persist human judgment for Blind A/B slots without altering raw mode outputs."""
        choice = winner_slot.strip().upper()
        if choice not in ("A", "B", "TIE"):
            raise ValueError("winner_slot must be 'A', 'B', or 'TIE'.")

        with self._lock:
            row = self._conn.execute(
                "SELECT blind_json FROM dual_mode_comparisons WHERE comparison_id = ?",
                (comparison_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Comparison '{comparison_id}' not found.")

            blind_meta = json.loads(row[0])
            slot_order = blind_meta.get("slot_order", {"A": "normal", "B": "zero"})
            resolved_winner = "tie" if choice == "TIE" else str(slot_order[choice])

            if reveal:
                blind_meta["revealed"] = True

            review_payload = {
                "evaluation_source": "human_review",
                "recorded_at": utc_now_iso(),
                "blind_winner_slot": choice,
                "resolved_winner": resolved_winner,
                "slot_order_at_review": slot_order,
                "reviewer_notes": reviewer_notes.strip(),
                "slot_scores": slot_scores or {},
            }
            self._conn.execute(
                """
                UPDATE dual_mode_comparisons
                SET blind_json = ?, human_review_json = ?
                WHERE comparison_id = ?
                """,
                (json.dumps(blind_meta, sort_keys=True), json.dumps(review_payload, sort_keys=True), comparison_id),
            )
            self._conn.commit()
        updated = self.get_comparison(comparison_id, mask_identities=False)
        assert updated is not None
        return updated

    def export_report(self, comparison_id: str, fmt: str = "json") -> str:
        """Render an exportable comparison report in JSON or Markdown."""
        rec = self.get_comparison(comparison_id, mask_identities=False)
        if rec is None:
            raise KeyError(f"Comparison '{comparison_id}' not found.")
        if rec.get("blind_active"):
            raise PermissionError("Comparison is still in Blind Mode; submit Human Review before exporting.")
        fmt_norm = fmt.strip().lower()
        if fmt_norm == "json":
            return json.dumps(rec, indent=2)
        if fmt_norm in ("md", "markdown"):
            return _format_markdown_report(rec)
        raise ValueError(f"Unsupported export format '{fmt}'. Use 'json' or 'markdown'.")

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def _format_markdown_report(rec: Dict[str, Any]) -> str:
    normal = rec["normal_mode"]
    zero = rec["zero_mode"]
    auto = rec["automated_analysis"]
    human = rec.get("human_review")
    lines = [
        f"# ZERO Dual-Mode Comparison Report (`{rec['comparison_id']}`)",
        "",
        f"- **Timestamp:** `{rec['timestamp']}`",
        f"- **Model:** `{rec['model']}`",
        f"- **Config:** `{json.dumps(rec['config'], sort_keys=True)}`",
        f"- **Execution Status:** `{rec['execution_status']}`",
        f"- **Automated Verdict (`automated_heuristic`):** `{auto.get('verdict')}`",
        f"- **Human Review Verdict (`human_review`):** `{human.get('resolved_winner') if human else 'Not reviewed'}`",
        "",
        "## Original Question",
        "",
        rec["question"],
        "",
        "## Execution Telemetry",
        "",
        "| Mode | Status | Time (s) | Prompt Tokens | Output Tokens | Total Tokens |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for label, mode_obj in (("Normal Mode", normal), ("ZERO Mode", zero)):
        tok = mode_obj.get("tokens") or {}
        lines.append(
            f"| {label} | `{mode_obj.get('status')}` | {mode_obj.get('response_time_sec', 'N/A')} | "
            f"{tok.get('prompt_tokens') if tok.get('prompt_tokens') is not None else 'Unavailable'} | "
            f"{tok.get('eval_tokens') if tok.get('eval_tokens') is not None else 'Unavailable'} | "
            f"{tok.get('total_tokens') if tok.get('total_tokens') is not None else 'Unavailable'} |"
        )
    lines.extend(
        [
            "",
            "## Normal Mode Response (Original)",
            "",
            normal.get("response_text") or f"_Error: {normal.get('error')}_",
            "",
            "## ZERO Mode Response (Original)",
            "",
            zero.get("response_text") or f"_Error: {zero.get('error')}_",
            "",
            "## ZERO Runtime Activations",
            "",
            f"- **Active Dimensions:** `{zero.get('active_dimensions', [])}`",
            f"- **Skills Activated:** `{json.dumps(zero.get('skills_activated', []))}`",
            f"- **Tools Executed:** `{json.dumps(zero.get('tools_executed', []))}`",
            f"- **Decision Gate:** `{json.dumps(zero.get('decision', {}))}`",
            "",
            "## Structured Difference Analysis (`automated_heuristic`)",
            "",
            "| Dimension | Normal (0-4) | ZERO (0-4) | Winner | Finding |",
            "|---|---:|---:|---|---|",
        ]
    )
    for row in auto.get("dimensions", []):
        lines.append(
            f"| {row['label']} | {row['normal_score']} | {row['zero_score']} | `{row['winner']}` | {row['summary']} |"
        )
    lines.extend(
        [
            "",
            "### What ZERO Did Differently",
            "",
            auto.get("difference_explanation", ""),
            "",
            "### Score Totals",
            "",
            f"- **Normal Mode:** `{auto['scores']['normal']['mean_score_0_4']}/4` (`{auto['scores']['normal']['normalized_pct']}%`)",
            f"- **ZERO Mode:** `{auto['scores']['zero']['mean_score_0_4']}/4` (`{auto['scores']['zero']['normalized_pct']}%`)",
            f"- **Normal Critical Failures:** `{auto['scores']['normal']['critical_failures']}`",
            f"- **ZERO Critical Failures:** `{auto['scores']['zero']['critical_failures']}`",
        ]
    )
    if human:
        lines.extend(
            [
                "",
                "## Human Evaluation Record (`human_review`)",
                "",
                f"- **Selected Blind Slot:** `{human.get('blind_winner_slot')}` -> **`{human.get('resolved_winner')}`**",
                f"- **Notes:** {human.get('reviewer_notes') or '_None_'}",
            ]
        )
    return "\n".join(lines) + "\n"
