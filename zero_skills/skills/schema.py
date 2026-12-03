"""Standard 16-part Skill Contract and operational BaseSkill interface (Section 5)."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from zero_skills.tools.execution import ExecutionEngine


class SkillValidationError(ValueError):
    """Raised when a skill fails the 16-field operational contract."""


@dataclass(frozen=True)
class SkillDefinition:
    """Complete 16-field operational specification for every practical skill."""

    name: str
    purpose: str
    description_and_activation: str
    required_knowledge: List[str]
    required_inputs: List[str]
    preconditions_and_dependencies: List[str]
    execution_procedure: List[str]
    available_tools: List[str]
    decision_rules: List[str]
    quality_criteria: List[str]
    verification_procedure: List[str]
    common_failure_cases: List[str]
    recovery_procedures: List[str]
    learning_mechanisms: List[str]
    example_tasks: List[str]
    automated_tests: List[str]
    domain: str = "general"
    triggers: List[str] = field(default_factory=list)
    version: int = 1

    def validate(self) -> None:
        """Validate that all 16 required specification fields are present and well-formed."""
        if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{1,62}", self.name):
            raise SkillValidationError(
                f"Skill name '{self.name}' must be lowercase alphanumeric/hyphen slug (2-63 chars)."
            )
        string_fields = ("purpose", "description_and_activation")
        for f_name in string_fields:
            if not str(getattr(self, f_name, "")).strip():
                raise SkillValidationError(f"Skill '{self.name}' missing required field '{f_name}'.")

        list_fields = (
            "required_knowledge",
            "required_inputs",
            "preconditions_and_dependencies",
            "execution_procedure",
            "available_tools",
            "decision_rules",
            "quality_criteria",
            "verification_procedure",
            "common_failure_cases",
            "recovery_procedures",
            "learning_mechanisms",
            "example_tasks",
            "automated_tests",
        )
        for f_name in list_fields:
            val = getattr(self, f_name, None)
            if not isinstance(val, list) or len(val) == 0 or not any(str(x).strip() for x in val):
                raise SkillValidationError(
                    f"Skill '{self.name}' must define non-empty list for mandatory field '{f_name}'."
                )

    def to_skill_markdown(self) -> str:
        """Render standard SKILL.md bundle format preserving all 16 operational sections."""
        desc = self.description_and_activation.replace('"', "'")
        sections = [
            f"---\nname: {self.name}\ndescription: \"{desc}\"\n---\n<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->",
            f"# {self.name}",
            f"## 1. Name\n`{self.name}` (v{self.version}, domain: `{self.domain}`)",
            f"## 2. Purpose\n{self.purpose}",
            f"## 3. Description and Activation Conditions\n{self.description_and_activation}",
            "## 4. Required Knowledge\n" + "\n".join(f"- {x}" for x in self.required_knowledge),
            "## 5. Required Inputs\n" + "\n".join(f"- {x}" for x in self.required_inputs),
            "## 6. Preconditions and Dependencies\n"
            + "\n".join(f"- {x}" for x in self.preconditions_and_dependencies),
            "## 7. Step-by-Step Execution Procedure\n"
            + "\n".join(f"{idx}. {x}" for idx, x in enumerate(self.execution_procedure, 1)),
            "## 8. Available Tools and Integrations\n" + "\n".join(f"- {x}" for x in self.available_tools),
            "## 9. Decision Rules\n" + "\n".join(f"- {x}" for x in self.decision_rules),
            "## 10. Quality Criteria\n" + "\n".join(f"- {x}" for x in self.quality_criteria),
            "## 11. Verification Procedure\n" + "\n".join(f"- {x}" for x in self.verification_procedure),
            "## 12. Common Failure Cases\n" + "\n".join(f"- {x}" for x in self.common_failure_cases),
            "## 13. Recovery Procedures\n" + "\n".join(f"- {x}" for x in self.recovery_procedures),
            "## 14. Learning and Improvement Mechanisms\n"
            + "\n".join(f"- {x}" for x in self.learning_mechanisms),
            "## 15. Example Tasks\n" + "\n".join(f"- {x}" for x in self.example_tasks),
            "## 16. Automated / Reproducible Tests\n" + "\n".join(f"- `{x}`" for x in self.automated_tests),
        ]
        return "\n\n".join(sections) + "\n"


@dataclass
class SkillInput:
    """Typed context passed into skill execution, including upstream skill outputs."""

    objective: str
    context: Dict[str, Any] = field(default_factory=dict)
    upstream_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class SkillOutput:
    """Structured output returned by a skill for downstream skill handoffs and verification."""

    skill_name: str
    success: bool
    summary: str
    artifacts: Dict[str, Any] = field(default_factory=dict)
    verified: bool = False
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None


class BaseSkill(ABC):
    """Operational practical skill module enforcing validation, execution, verification, and recovery."""

    definition: SkillDefinition

    def __init__(self) -> None:
        self.definition.validate()

    @abstractmethod
    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        """Run practical skill procedure using authorized tools and structured inputs."""
        raise NotImplementedError

    def verify(self, output: SkillOutput) -> bool:
        """Verify quality criteria on produced artifacts."""
        return output.success and bool(output.summary.strip())

    def recover(self, error: str, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        """Attempt structured fallback recovery if primary execution fails."""
        return SkillOutput(
            skill_name=self.definition.name,
            success=False,
            summary=f"Recovery attempted after error: {error}",
            artifacts={"recovery_suggestions": list(self.definition.recovery_procedures)},
            verified=False,
            error=error,
        )
