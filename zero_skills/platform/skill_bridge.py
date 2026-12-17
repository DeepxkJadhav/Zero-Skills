# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Workspace SKILL.md module bundle bridge."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from zero_skills.skills.schema import BaseSkill


def export_skill_to_workspace(skill: BaseSkill, target_root: Path) -> Path:
    """Export a Zero-Skills module into standard `.zero/skills/<name>/SKILL.md` format."""
    skill.definition.validate()
    dest_dir = Path(target_root).resolve() / ".zero" / "skills" / skill.definition.name
    ref_dir = dest_dir / "references"
    ref_dir.mkdir(parents=True, exist_ok=True)

    (dest_dir / "SKILL.md").write_text(skill.definition.to_skill_markdown(), encoding="utf-8")
    payload = {"copyright": "Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE."}
    payload.update(skill.definition.__dict__)
    (ref_dir / "spec_16.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )
    return dest_dir


def discover_workspace_skills(target_root: Path) -> List[Dict[str, str]]:
    """Scan `<target_root>/.zero/skills/*/SKILL.md` and parse frontmatter metadata."""
    skills_dir = Path(target_root).resolve() / ".zero" / "skills"
    if not skills_dir.exists():
        return []
    found: List[Dict[str, str]] = []
    for entry in sorted(skills_dir.iterdir()):
        skill_md = entry / "SKILL.md"
        if entry.is_dir() and skill_md.is_file():
            content = skill_md.read_text(encoding="utf-8", errors="replace")
            fm_match = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", content)
            name = entry.name
            desc = ""
            if fm_match:
                raw = fm_match.group(1)
                n_m = re.search(r"^name:\s*['\"]?(.*?)['\"]?$", raw, re.MULTILINE)
                d_m = re.search(r"^description:\s*['\"]?(.*?)['\"]?$", raw, re.MULTILINE)
                if n_m:
                    name = n_m.group(1).strip()
                if d_m:
                    desc = d_m.group(1).strip()
            found.append({"id": entry.name, "name": name, "description": desc, "path": str(skill_md)})
    return found
