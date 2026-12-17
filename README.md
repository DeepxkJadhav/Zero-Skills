<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

<div align="center">

# ZERO (`zero-skills`)

### Deterministic Cognitive Decision Architecture & Modular Workflow Engine

**Sole Author & Exclusive Copyright Holder: [Deepak Sitaram Jadhav](https://github.com/DeepxkJadhav)**  
*Zero external dependencies. Standard-library Python `3.11+`. Strict invariant boundaries. Full provenance auditability.*

</div>

---

> [!CAUTION]
> **ALL RIGHTS RESERVED — PROPRIETARY SOFTWARE**  
> Copyright © 2026 **Deepak Sitaram Jadhav**. Every file, module, schema, rule engine, algorithm, skill specification, evaluation suite, and document in this project is the exclusive intellectual property of **Deepak Sitaram Jadhav**. Unauthorized copying, modification, redistribution, public mirroring, extraction into other codebases, or commercial use is strictly prohibited. See [LICENSE](LICENSE) and [NOTICE](NOTICE) for full binding terms.

---

## Overview

**ZERO (`zero-skills`)** is a layered, deterministic Python architecture for structured reasoning, bounded decision-making, provenance-tracked persistent memory, modular 16-part procedural skills, and staged developer tool execution.

Instead of relying on ad-hoc scripts or unverified control flow, ZERO enforces strict responsibility boundaries across isolated layers:

- **Immutable Core Boundaries (`zero_skills/core/`):** Tamper-evident `CORE-001`–`CORE-005` constraints sealed with SHA-256 hashes and enforced by `PermissionGate`.
- **Provenance Memory (`zero_skills/memory/`):** SQLite-backed `WorkingMemory`, `ExperienceMemory`, `ProceduralMemory`, `SemanticMemory`, and authorized `PreferenceMemory`.
- **Execution & Staged Tooling (`zero_skills/tools/`):** Loop-guarded `ExecutionEngine` plus 12-step staged `AutonomousToolBuilder` with static AST checks and rollback snapshots.
- **Selective Cognitive Lenses (`zero_skills/dimensions/`):** Structured analytical processors (`IQ`, `EQ`, `SQ`, `AQ`, `Creative-CQ`, `Cultural-CQ`, `MQ`, `PQ`, `DQ`) activated per task profile.
- **Modular Skill Runtime (`zero_skills/skills/`):** 9 built-in validated 16-field `SkillDefinition` modules (including `security-and-sandbox-audit`), DAG-ordered `SkillOrchestrator`, and 9-step staged `AutonomousSkillCreator`.
- **Platform & Workspace Bridge (`zero_skills/platform/`):** Runtime backend adapter (`CognitiveBackend`, `LocalAnalyticalBackend`) and `.zero/skills/` bundle export/discovery.
- **Built-in Evaluation Harness (`zero_skills/evaluation/`):** Isolated deterministic scenario runner (`EvaluationSuiteRunner`) and metrics reporter.

```mermaid
flowchart TD
    A[Task or Request] --> B[Layer 1-2: Perception & Comprehension]
    B --> C[Layer 3: Provenance Memory Query]
    C --> D[Layer 4-5: Analytical & Dimensional Routing]
    D --> E[Layer 6: 9-Step Decision Engine + PermissionGate]
    E --> F[Layer 7: Execution Engine / Skill Orchestrator]
    F --> G[Layer 8-9: Reflection & Versioned Evolution]

    R[ImmutableCoreRules CORE-001..005] -. constrains .-> E
    R -. constrains .-> F
    R -. constrains .-> G
```

---

## Requirements

- **Python:** `>= 3.11` (tested on Python `3.11.9`)
- **Runtime Dependencies:** None (`stdlib`-first: `sqlite3`, `ast`, `hashlib`, `unittest`, `subprocess`, `json`)

---

## Developer Installation

### Option 1: Install Direct from GitHub (Unmodified Evaluation Build)

```bash
pip install git+https://github.com/DeepxkJadhav/Zero-Skills.git
```

### Option 2: Clone Locally & Install Editable

```bash
git clone https://github.com/DeepxkJadhav/Zero-Skills.git
cd Zero-Skills
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
```

Verify installation:

```bash
zero-skills skills
python -m unittest discover -s tests -v
```

---

## Developer Quick Start

### 1. CLI Commands

You can invoke the package via `zero-skills` or `python -m zero_skills`:

```bash
# Inspect registered modular skills
zero-skills skills

# Execute the cognitive workflow engine on a concrete prompt
zero-skills --workspace . run "Calculate (18 * 4) + 12"

# Export built-in 16-part skill specifications into .zero/skills/<name>/SKILL.md
zero-skills --workspace . export-skills

# Run the built-in 17-scenario verification suite
zero-skills eval

# Execute an isolated Normal Mode vs ZERO Mode comparison against a local Ollama model
zero-skills --workspace . compare "Calculate (240 - 45) / 1.5 + 18 and verify the result." --model qwen2.5:3b

# Launch the interactive Dual-Mode Comparison Workbench web interface (http://127.0.0.1:8765)
zero-skills --workspace . compare-ui
```

### 2. Python API Integration

```python
from pathlib import Path
from zero_skills.cognitive import CognitiveEngine
from zero_skills.core.models import AttemptRecord
from zero_skills.memory import MemoryManager

ws = Path("./my_workspace")
mem = MemoryManager(db_path=ws / ".zero_state" / "memory.sqlite")
try:
    engine = CognitiveEngine(workspace_root=ws, memory=mem)

    # Multi-skill workflow execution
    result = engine.process(
        "Design a modern observability dashboard for an application",
        context={"constraints": ["responsive", "high contrast"]},
    )
    print("Dimensions:", result.active_dimensions)
    print("Response:", result.response_text)

    # Failure-loop detection and pivot recovery
    recovery = engine.process(
        "Run project test suite",
        prior_attempts=[
            AttemptRecord("run_tests", "pytest", False, "CommandNotFound", "pytest not found"),
            AttemptRecord("run_tests", "pytest", False, "CommandNotFound", "pytest not found"),
        ],
    )
    print("Recovery decision:", recovery.dimension_reports["AQ"]["recovery_decision"])
finally:
    mem.close()
```

### 3. Controlled Staged Skill & Tool Development

High-impact registrations (`ActionCategory.REGISTER_SKILL`, `ActionCategory.ENABLE_TOOL`) are gated behind `PermissionGate`:

```python
from pathlib import Path
from zero_skills.core.permissions import ActionCategory, PermissionGate
from zero_skills.tools import AutonomousToolBuilder, ToolRegistry

ws = Path("./my_workspace")
gate = PermissionGate(ws, approved_categories=[ActionCategory.ENABLE_TOOL])
builder = AutonomousToolBuilder(ws, ToolRegistry.with_builtins(ws), gate)

outcome = builder.create_tool(
    name="slug_normalizer",
    requirement="Convert headings into lowercase hyphen slugs",
    description="Normalize text into lowercase hyphenated slugs",
    input_schema={"title": "str"},
    output_schema={"slug": "str"},
    code="def run(p):\n    return {'slug': '-'.join(str(p.get('title', '')).lower().split())}\n",
    tests_code=(
        "import unittest\nfrom tool import run\n"
        "class T(unittest.TestCase):\n"
        "    def test_ok(self):\n"
        "        self.assertEqual(run({'title': 'Zero Skills'})['slug'], 'zero-skills')\n"
    ),
    validation_cases=[({"title": "Hello World"}, ["slug"])],
)
print(outcome["enabled"], outcome["version"])
```

Run the full runnable walkthrough:

```bash
python examples/demo_cognitive_workflows.py
```

---

## Repository Structure

```text
Zero-Skills/
├── LICENSE                         # Exclusive Proprietary All-Rights-Reserved License
├── NOTICE                          # Sole Ownership & Attribution Notice (Deepak Sitaram Jadhav)
├── README.md                       # Developer documentation & installation guide
├── pyproject.toml                  # Python packaging & console entrypoint metadata
├── cognitive_architecture.md       # Layered specification & dependency architecture
├── core_decision_engine.py         # Root compatibility exports
├── memory.py                       # Root memory compatibility exports
├── zero_skills/
│   ├── cli.py                      # `zero-skills` console CLI entrypoint
│   ├── core/                       # ImmutableCoreRules, EpistemicModels, PermissionGate, SafeMath
│   ├── memory/                     # Working, Experience, Procedural, Semantic, Preference stores
│   ├── tools/                      # Built-in tools, ExecutionEngine, 12-step AutonomousToolBuilder
│   ├── dimensions/                 # IQ, EQ, SQ, AQ, Creative-CQ, Cultural-CQ, MQ, PQ, DQ
│   ├── skills/                     # 16-part BaseSkill contract, orchestrator, 9-step builder
│   ├── cognitive/                  # Perception, Reasoning, DecisionEngine, Metacognition, Engine
│   ├── learning/                   # LearningEvaluator, KnowledgeMaintenance, EvolutionManager
│   ├── platform/                   # skill_bridge.py & runtime_adapter.py
│   └── evaluation/                 # 17-scenario suite + Dual-Mode comparison UI, analysis, and archive
├── .zero/skills/                   # Exported SKILL.md & spec_16.json module bundles
├── examples/                       # End-to-end developer usage examples
├── docs/                           # Implementation plan & developer references
└── tests/                          # Comprehensive stdlib unittest suite covering every layer & dual-mode flow
```

---

## Core Design Rules

- **Strict One-Way Dependency Order:** `core -> memory -> tools | dimensions -> skills -> cognitive -> learning -> platform -> evaluation -> cli` (verified via AST import inspection in `tests/test_cli_and_integration.py`).
- **Safety & Permission Boundaries:** Deletions outside staging, external communications, publishing, financial actions, security/permission edits, software installation, and sensitive data access require explicit `PermissionGate` authorization.
- **Tamper Verification:** `ImmutableCoreRules` enforces SHA-256 seal integrity (`allow_rule_override` locked to `False`).

---

## Exclusive Copyright, Ownership & Restrictions

**Copyright © 2026 Deepak Sitaram Jadhav. All Rights Reserved.**

- **Sole Owner & Author:** **Deepak Sitaram Jadhav** (`Gujarat, India`, `deepak.s.jadhav07@gmail.com`)
- **Permitted Developer Access:** Installing an unmodified copy locally from the official repository for local non-commercial execution and compatibility testing only.
- **Strictly Prohibited Without Prior Written Authorization:**
  - Copying, duplicating, mirroring, redistributing, selling, or sublicensing any portion of this repository.
  - Modifying, adapting, or creating derivative software, templates, skill packs, or commercial services based on any file, schema, or architecture in this project.
  - Extracting modules, code snippets, or 16-part skill definitions into third-party packages or proprietary products.
  - Removing or altering any copyright headers, [LICENSE](LICENSE), or [NOTICE](NOTICE) files.

For commercial licensing, enterprise partnerships, or written permissions, contact **deepak.s.jadhav07@gmail.com**.
