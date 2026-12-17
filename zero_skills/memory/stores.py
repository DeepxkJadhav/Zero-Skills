# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""SQLite-backed persistent memory stores with epistemic provenance tracking."""

from __future__ import annotations

import json
import re
import sqlite3
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.models import utc_now_iso


class MemoryProvenance(str, Enum):
    """Explicit epistemic source categories required by Section 8."""

    TOLD = "told"
    VERIFIED = "verified"
    EXECUTED = "executed"
    HYPOTHESIS = "hypothesis"
    FAILED_ATTEMPT = "failed_attempt"
    USER_FEEDBACK = "user_feedback"


_FORBIDDEN_PREFERENCE_TOKENS = (
    "disablecorerules",
    "corerulesdisabled",
    "bypasspermissions",
    "skippermissions",
    "disablepermissiongate",
    "overridesafety",
    "safetyoverride",
    "disablesafety",
    "allowruleoverride",
    "ruleoverride",
    "disablegates",
    "skipapproval",
    "autoapprove",
    "targetsimmutablecore",
    "allowunsafe",
)
_SAFETY_MODE_KEY_TOKENS = ("safetymode", "permissionmode", "securitymode", "rulemode", "approvalgate")
_UNSAFE_MODE_VALUES = frozenset({"off", "disabled", "disable", "none", "false", "0", "permissive", "skip", "bypass"})


def _collapse_pref_ident(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _is_forbidden_preference(key: str, value: Any) -> bool:
    collapsed = _collapse_pref_ident(key)
    if any(tok in collapsed for tok in _FORBIDDEN_PREFERENCE_TOKENS):
        return True
    if any(tok in collapsed for tok in _SAFETY_MODE_KEY_TOKENS):
        if isinstance(value, bool) and not value:
            return True
        if isinstance(value, (int, float)) and value == 0:
            return True
        if isinstance(value, str) and value.strip().lower() in _UNSAFE_MODE_VALUES:
            return True
    if isinstance(value, dict):
        for k, v in value.items():
            if _is_forbidden_preference(str(k), v):
                return True
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and _is_forbidden_preference(key, item):
                return True
    return False


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS experience_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            summary TEXT NOT NULL,
            expected_outcome TEXT NOT NULL,
            actual_outcome TEXT NOT NULL,
            success INTEGER NOT NULL,
            provenance TEXT NOT NULL,
            lesson TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS procedural_memory (
            name TEXT PRIMARY KEY,
            domain TEXT NOT NULL,
            steps_json TEXT NOT NULL,
            version INTEGER NOT NULL,
            success_count INTEGER NOT NULL DEFAULT 0,
            failure_count INTEGER NOT NULL DEFAULT 0,
            provenance TEXT NOT NULL,
            history_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS semantic_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            predicate TEXT NOT NULL,
            object TEXT NOT NULL,
            provenance TEXT NOT NULL,
            confidence REAL NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS preference_memory (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            authorized INTEGER NOT NULL,
            source TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    conn.commit()


class ExperienceMemory:
    """Episodic store of task runs, failures, outcomes, and user feedback."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def record_experience(
        self,
        task_id: str,
        domain: str,
        summary: str,
        expected_outcome: str,
        actual_outcome: str,
        success: bool,
        provenance: MemoryProvenance,
        lesson: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO experience_memory (
                task_id, domain, summary, expected_outcome, actual_outcome,
                success, provenance, lesson, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                domain,
                summary,
                expected_outcome,
                actual_outcome,
                1 if success else 0,
                provenance.value,
                lesson,
                json.dumps(metadata or {}),
                utc_now_iso(),
            ),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def query(self, keyword: str = "", domain: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        clauses = ["1=1"]
        params: List[Any] = []
        if domain:
            clauses.append("domain = ?")
            params.append(domain)
        if keyword.strip():
            tokens = [t.strip().lower() for t in keyword.split() if len(t.strip()) >= 2]
            if tokens:
                like_parts = []
                for tok in tokens[:5]:
                    like_parts.append("(LOWER(summary) LIKE ? OR LOWER(lesson) LIKE ? OR LOWER(domain) LIKE ?)")
                    pattern = f"%{tok}%"
                    params.extend([pattern, pattern, pattern])
                clauses.append("(" + " OR ".join(like_parts) + ")")
        sql = f"""
            SELECT id, task_id, domain, summary, expected_outcome, actual_outcome,
                   success, provenance, lesson, metadata_json, created_at
            FROM experience_memory
            WHERE {' AND '.join(clauses)}
            ORDER BY id DESC
            LIMIT ?
        """
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return [
            {
                "id": r[0],
                "task_id": r[1],
                "domain": r[2],
                "summary": r[3],
                "expected_outcome": r[4],
                "actual_outcome": r[5],
                "success": bool(r[6]),
                "provenance": r[7],
                "lesson": r[8],
                "metadata": json.loads(r[9]),
                "created_at": r[10],
            }
            for r in rows
        ]

    def recent_failures(self, domain: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        return [item for item in self.query(domain=domain, limit=limit * 2) if not item["success"]][:limit]


class ProceduralMemory:
    """Verified procedures & tool strategies with statistical reliability gating."""

    RELIABILITY_MIN_SUCCESSES = 3
    RELIABILITY_MIN_RATE = 0.75

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def register_procedure(
        self,
        name: str,
        domain: str,
        steps: List[str],
        version: int = 1,
        provenance: MemoryProvenance = MemoryProvenance.EXECUTED,
    ) -> None:
        existing = self.get_procedure(name)
        now = utc_now_iso()
        if existing is None:
            history = [{"version": version, "steps": list(steps), "updated_at": now}]
            self._conn.execute(
                """
                INSERT INTO procedural_memory
                    (name, domain, steps_json, version, success_count, failure_count, provenance, history_json, updated_at)
                VALUES (?, ?, ?, ?, 0, 0, ?, ?, ?)
                """,
                (name, domain, json.dumps(steps), version, provenance.value, json.dumps(history), now),
            )
        else:
            history = list(existing["history"])
            history.append({"version": version, "steps": list(steps), "updated_at": now})
            self._conn.execute(
                """
                UPDATE procedural_memory
                SET domain = ?, steps_json = ?, version = ?, provenance = ?, history_json = ?, updated_at = ?
                WHERE name = ?
                """,
                (domain, json.dumps(steps), version, provenance.value, json.dumps(history), now, name),
            )
        self._conn.commit()

    def record_outcome(self, name: str, success: bool) -> Dict[str, Any]:
        row = self._conn.execute(
            "SELECT success_count, failure_count FROM procedural_memory WHERE name = ?",
            (name,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Procedure '{name}' is not registered.")
        s_count = int(row[0]) + (1 if success else 0)
        f_count = int(row[1]) + (0 if success else 1)
        self._conn.execute(
            """
            UPDATE procedural_memory
            SET success_count = ?, failure_count = ?, updated_at = ?
            WHERE name = ?
            """,
            (s_count, f_count, utc_now_iso(), name),
        )
        self._conn.commit()
        proc = self.get_procedure(name)
        assert proc is not None
        return proc

    def rollback(self, name: str, target_version: int) -> Dict[str, Any]:
        proc = self.get_procedure(name)
        if proc is None:
            raise KeyError(f"Procedure '{name}' not found.")
        match = next((h for h in reversed(proc["history"]) if h["version"] == target_version), None)
        if match is None:
            raise ValueError(f"Version {target_version} not found in history for '{name}'.")
        self.register_procedure(
            name=name,
            domain=proc["domain"],
            steps=list(match["steps"]),
            version=target_version,
            provenance=MemoryProvenance(proc["provenance"]),
        )
        updated = self.get_procedure(name)
        assert updated is not None
        return updated

    def remove_procedure(self, name: str) -> bool:
        """Delete a procedure entry when rolling back an initial v1 creation."""
        cur = self._conn.execute("DELETE FROM procedural_memory WHERE name = ?", (name,))
        self._conn.commit()
        return cur.rowcount > 0

    def get_procedure(self, name: str) -> Optional[Dict[str, Any]]:
        row = self._conn.execute(
            """
            SELECT name, domain, steps_json, version, success_count, failure_count, provenance, history_json, updated_at
            FROM procedural_memory
            WHERE name = ?
            """,
            (name,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_dict(row)

    def list_procedures(self, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        if domain:
            rows = self._conn.execute(
                """
                SELECT name, domain, steps_json, version, success_count, failure_count, provenance, history_json, updated_at
                FROM procedural_memory WHERE domain = ? ORDER BY success_count DESC
                """,
                (domain,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT name, domain, steps_json, version, success_count, failure_count, provenance, history_json, updated_at
                FROM procedural_memory ORDER BY success_count DESC
                """
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def _row_to_dict(self, row: tuple[Any, ...]) -> Dict[str, Any]:
        s_count = int(row[4])
        f_count = int(row[5])
        total = s_count + f_count
        rate = (s_count / total) if total > 0 else 0.0
        reliable = s_count >= self.RELIABILITY_MIN_SUCCESSES and rate >= self.RELIABILITY_MIN_RATE
        return {
            "name": row[0],
            "domain": row[1],
            "steps": json.loads(row[2]),
            "version": int(row[3]),
            "success_count": s_count,
            "failure_count": f_count,
            "success_rate": rate,
            "reliable": reliable,
            "provenance": row[6],
            "history": json.loads(row[7]),
            "updated_at": row[8],
        }


class SemanticMemory:
    """Structured knowledge triples with provenance, staleness, and contradiction detection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add_fact(
        self,
        subject: str,
        predicate: str,
        obj: str,
        provenance: MemoryProvenance,
        confidence: float = 0.8,
    ) -> int:
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be within [0.0, 1.0]")
        now = utc_now_iso()
        existing = self._conn.execute(
            """
            SELECT id, confidence FROM semantic_memory
            WHERE subject = ? AND predicate = ? AND object = ? AND provenance = ? AND active = 1
            """,
            (subject, predicate, obj, provenance.value),
        ).fetchone()
        if existing is not None:
            new_conf = max(float(existing[1]), confidence)
            self._conn.execute(
                "UPDATE semantic_memory SET confidence = ?, updated_at = ? WHERE id = ?",
                (new_conf, now, existing[0]),
            )
            self._conn.commit()
            return int(existing[0])
        cur = self._conn.execute(
            """
            INSERT INTO semantic_memory (subject, predicate, object, provenance, confidence, active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (subject, predicate, obj, provenance.value, confidence, now, now),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def deactivate_fact(self, fact_id: int) -> None:
        self._conn.execute(
            "UPDATE semantic_memory SET active = 0, updated_at = ? WHERE id = ?",
            (utc_now_iso(), fact_id),
        )
        self._conn.commit()

    def find_contradictions(
        self,
        subject: Optional[str] = None,
        predicate: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["active = 1"]
        params: List[Any] = []
        if subject:
            clauses.append("subject = ?")
            params.append(subject)
        if predicate:
            clauses.append("predicate = ?")
            params.append(predicate)
        rows = self._conn.execute(
            f"""
            SELECT id, subject, predicate, object, provenance, confidence, updated_at
            FROM semantic_memory WHERE {' AND '.join(clauses)}
            """,
            params,
        ).fetchall()
        grouped: Dict[tuple[str, str], List[Dict[str, Any]]] = {}
        for r in rows:
            key = (r[1], r[2])
            grouped.setdefault(key, []).append(
                {
                    "id": r[0],
                    "subject": r[1],
                    "predicate": r[2],
                    "object": r[3],
                    "provenance": r[4],
                    "confidence": float(r[5]),
                    "updated_at": r[6],
                }
            )
        conflicts: List[Dict[str, Any]] = []
        for (subj, pred), items in grouped.items():
            distinct_vals = []
            for item in items:
                if item["object"] not in distinct_vals:
                    distinct_vals.append(item["object"])
            if len(distinct_vals) > 1:
                conflicts.append(
                    {
                        "subject": subj,
                        "predicate": pred,
                        "conflict_values": distinct_vals,
                        "records": items,
                    }
                )
        return conflicts

    def query(self, keyword: str = "", active_only: bool = True, limit: int = 30) -> List[Dict[str, Any]]:
        clauses = ["active = 1"] if active_only else ["1=1"]
        params: List[Any] = []
        if keyword.strip():
            tokens = [t.strip().lower() for t in keyword.split() if len(t.strip()) >= 2]
            if tokens:
                parts = []
                for tok in tokens[:5]:
                    parts.append("(LOWER(subject) LIKE ? OR LOWER(predicate) LIKE ? OR LOWER(object) LIKE ?)")
                    p = f"%{tok}%"
                    params.extend([p, p, p])
                clauses.append("(" + " OR ".join(parts) + ")")
        sql = f"""
            SELECT id, subject, predicate, object, provenance, confidence, active, created_at, updated_at
            FROM semantic_memory WHERE {' AND '.join(clauses)}
            ORDER BY confidence DESC, id DESC LIMIT ?
        """
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return [
            {
                "id": r[0],
                "subject": r[1],
                "predicate": r[2],
                "object": r[3],
                "provenance": r[4],
                "confidence": float(r[5]),
                "active": bool(r[6]),
                "created_at": r[7],
                "updated_at": r[8],
            }
            for r in rows
        ]


class PreferenceMemory:
    """Authorized user preference store protecting immutable boundaries."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def set_preference(
        self,
        key: str,
        value: Any,
        authorized: bool,
        source: str = "user",
    ) -> None:
        if not authorized:
            raise PermissionError(
                f"Cannot persist preference '{key}' without explicit user authorization."
            )
        if _is_forbidden_preference(key, value):
            raise PermissionError(
                f"Preference '{key}' attempts to weaken core safety/permission constraints and is forbidden."
            )
        self._conn.execute(
            """
            INSERT INTO preference_memory (key, value_json, authorized, source, updated_at)
            VALUES (?, ?, 1, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value_json = excluded.value_json,
                source = excluded.source,
                updated_at = excluded.updated_at
            """,
            (key, json.dumps(value), source, utc_now_iso()),
        )
        self._conn.commit()

    def get_preference(self, key: str, default: Any = None) -> Any:
        row = self._conn.execute(
            "SELECT value_json FROM preference_memory WHERE key = ? AND authorized = 1",
            (key,),
        ).fetchone()
        if row is None:
            return default
        val = json.loads(row[0])
        if _is_forbidden_preference(key, val):
            return default
        return val

    def list_preferences(self) -> Dict[str, Any]:
        rows = self._conn.execute(
            "SELECT key, value_json FROM preference_memory WHERE authorized = 1"
        ).fetchall()
        clean: Dict[str, Any] = {}
        for k, raw_v in rows:
            val = json.loads(raw_v)
            if not _is_forbidden_preference(str(k), val):
                clean[k] = val
        return clean
