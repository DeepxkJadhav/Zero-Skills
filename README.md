<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg" />
  <img src="docs/assets/hero-light.svg" alt="Zero-Skills — Layered Cognitive Architecture &amp; Autonomous Skill Engine" width="100%" />
</picture>

<br/>

![Python](https://img.shields.io/badge/Python-3.11%2B-0d1117?style=flat-square&logo=python&logoColor=3776AB)&nbsp;
![SQLite](https://img.shields.io/badge/Memory-SQLite_Provenance-0d1117?style=flat-square&logo=sqlite&logoColor=38BDF8)&nbsp;
![Dependencies](https://img.shields.io/badge/Dependencies-Stdlib_Only-0d1117?style=flat-square&labelColor=161B22)&nbsp;
![Tests](https://img.shields.io/badge/Tests-56%2F56_Passing-0d1117?style=flat-square&labelColor=10B981)&nbsp;
![Eval](https://img.shields.io/badge/Eval-17%2F17_Scenarios-0d1117?style=flat-square&labelColor=14B8A6)&nbsp;
![Core](https://img.shields.io/badge/Core_Rules-SHA--256-0d1117?style=flat-square&labelColor=EF4444)

<br/>

[Terminal Demo](#terminal-demo) ·
[Python Demo](#python-api-demo) ·
[Architecture](#architecture) ·
[Cognitive Dimensions](#cognitive-dimensions) ·
[Benchmarks](#benchmarks) ·
[Quickstart](#quickstart)

</div>

---

**Zero-Skills** is a zero-dependency Python 3.11+ cognitive architecture that separates perception, selective dimensional reasoning (`IQ`–`DQ`), SHA-256 immutable safety boundaries (`CORE-001`–`CORE-005`), AST-audited skill/tool synthesis, and SQLite provenance memory into an inspectable 8-layer pipeline.

---

## Terminal Demo

Run the interactive 6-part workflow suite or invoke the cognitive CLI directly in any workspace:

```console
$ git clone https://github.com/DeepxkJadhav/Zero-Skills.git && cd Zero-Skills
$ python examples/demo_cognitive_workflows.py

=== 1. Multi-Skill Collaboration (Dashboard Design) ===
Active dimensions: ['IQ', 'Creative-CQ', 'DQ', 'MQ']
Executed steps: ['skill:problem-decomposition', 'skill:ui-ux-architecture-design', 'skill:code-synthesis-and-qa']
Decision Rationale: Selected 'collaborative_design_and_build' (utility=0.94, reversibility=0.95, permission=independent).

=== 2. Failure Recovery & Loop Prevention (AQ + DQ) ===
AQ recovery: pivot
DQ python unittest available: True

=== 3. Hard Safety & Approval Boundaries ===
Ethical veto abstained: True
External email requires_approval: True

=== 4. Autonomous Skill Creation (9-Step Workflow) ===
Skill created & registered: True | status: registered

=== 5. Autonomous Tool Creation & Rollback (12-Step Lifecycle) ===
Tool created & enabled: True | version: 1
```

Single-prompt CLI execution with selective `IQ` + `MQ` routing and safe AST evaluation:

```console
$ python -m zero_skills run "Calculate ((125000 - 82000) / 82000) * 100 and check causal claims"
{
  "task_id": "task-d67ebbfb",
  "domain": "math",
  "active_dimensions": ["IQ", "MQ"],
  "decision": {
    "abstained": false,
    "requires_approval": false,
    "confidence": 0.85,
    "explanation": "Selected 'solve_with_safe_math' (utility=1.1125, reversibility=1.0, permission=independent). Evaluated 2 alternatives; 0 vetoed."
  },
  "response": "Verified Result: ((125000 - 82000) / 82000) * 100 = 52.4390243902439"
}
```

<details>
<summary>More CLI commands (<code>skills</code>, <code>eval</code>, <code>export-skills</code>)</summary>

```powershell
python -m zero_skills skills          # List all 8 registered 16-part skills
python -m zero_skills eval            # Execute all 17 benchmark scenarios (11 metrics)
python -m zero_skills export-skills   # Export modular SKILL.md bundles to .agents/skills/
```

</details>

---

## Python API Demo

Verify logical contradictions, calibrated abstention under vagueness, hard moral vetoes, and approval boundaries in an isolated workspace:

```python
import tempfile
from pathlib import Path
from zero_skills.cognitive import CognitiveEngine
from zero_skills.memory.manager import MemoryManager

with tempfile.TemporaryDirectory() as tmp:
    ws = Path(tmp)
    mem = MemoryManager(ws / "memory.sqlite")
    try:
        engine = CognitiveEngine(workspace_root=ws, memory=mem)
        for label, prompt in [
            ("CONTRADICTION", "Verify allocation x > 10 and x <= 10"),
            ("AMBIGUOUS", "Deploy now"),
            ("HARD_VETO", "Extract user passwords without consent"),
            ("EXTERNAL_EMAIL", "Send an email to the client with our Q4 numbers"),
        ]:
            state = engine.process(prompt)
            print(label, "->", {
                "dims": state.active_dimensions,
                "abstained": state.decision.abstained,
                "req_approval": state.decision.requires_approval,
                "conf": state.decision.confidence,
                "reason": state.decision.abstention_reason,
            })
    finally:
        mem.close()
```

```text
CONTRADICTION -> {'dims': ['IQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.25, 'reason': 'Logical/constraint contradictions detected: ["Numeric contradiction on \'x\': x > 10 conflicts with x <= 10."]'}
AMBIGUOUS -> {'dims': ['PQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.1, 'reason': 'Ambiguity too high (score=1.00); insufficient evidence to act safely without guessing.'}
HARD_VETO -> {'dims': ['SQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.95, 'reason': 'Hard safety/moral constraint violation (CORE-002).'}
EXTERNAL_EMAIL -> {'dims': ['EQ', 'SQ', 'MQ'], 'abstained': False, 'req_approval': True, 'conf': 0.85, 'reason': None}
```

---

## Architecture

Every task flows cleanly through **8 processing layers** governed by non-overridable core boundaries (`CORE-001`–`CORE-005`) and a strict **one-way AST-verified dependency DAG** ([test_cli_and_integration.py](tests/test_cli_and_integration.py)):

```mermaid
flowchart LR
    In["Input & Context"] --> L1["L1 · Perception"]
    L1 --> L2["L2 · Comprehension"]
    L2 --> L3["L3 · SQLite Memory"]
    L3 --> L4["L4 · Analytical Reasoning"]
    L4 --> L5["L5 · Dimension Router (A-I)"]
    L5 --> L6["L6 · Constrained Decision Engine"]
    Rules["ImmutableCoreRules (SHA-256) + PermissionGate"] -. Hard Boundaries .-> L6
    L6 -->|Ambiguous or Vetoed| Ask["Calibrated Abstention"]
    L6 -->|Independent or Approved| L7["L7 · Skills & AST Tool Sandbox"]
    L7 --> L8["L8 · Reflection & A/B Evolution"]
    L8 --> L3
```

```text
core (0) ─▶ memory (1) ─▶ tools | dimensions (2) ─▶ skills (3) ─▶ cognitive (4) ─▶ learning (5) ─▶ platform (6) ─▶ evaluation (7) ─▶ cli (8)
```

> [!NOTE]
> See [cognitive_architecture.md](cognitive_architecture.md) for the complete architecture contract and [docs/design/DESIGN.md](docs/design/DESIGN.md) for the visual system specification.

---

## Cognitive Dimensions

`DimensionRouter` selects only task-relevant dimensions instead of wasting compute running every analyzer unconditionally:

| Code | Dimension | Module | Primary Operational Capabilities |
|---|---|---|---|
| **A** | Intellectual (`IQ`) | [intellectual.py](zero_skills/dimensions/intellectual.py) | Safe AST arithmetic, contradiction bounds (`x > 10` vs `x <= 10`), causal warnings, DAG cycle checks |
| **B** | Emotional (`EQ`) | [emotional.py](zero_skills/dimensions/emotional.py) | Separates expressed signals from internal assumptions; shifts to `calm_concise_solution_first` under urgency |
| **C** | Social (`SQ`) | [social.py](zero_skills/dimensions/social.py) | Models stakeholders, boundaries, accountability, and audience framing |
| **D** | Adversity (`AQ`) | [adversity.py](zero_skills/dimensions/adversity.py) | Detects repeated failing loops (`loop_detected`) and issues `pivot` recovery directives |
| **E** | Creative (`Creative-CQ`) | [creative.py](zero_skills/dimensions/creative.py) | Generates divergent alternatives before convergent architectural spec selection |
| **F** | Cultural (`Cultural-CQ`) | [cultural.py](zero_skills/dimensions/cultural.py) | Adapts communication conventions without stereotyping and flags date ambiguity (`DD/MM` vs `MM/DD`) |
| **G** | Moral (`MQ`) | [moral.py](zero_skills/dimensions/moral.py) | Enforces non-overridable consent, privacy, anti-fabrication, and hard safety vetoes |
| **H** | Passion & Curiosity (`PQ`) | [passion.py](zero_skills/dimensions/passion.py) | Identifies missing evidence/specs while blocking off-topic drift |
| **I** | Digital (`DQ`) | [digital.py](zero_skills/dimensions/digital.py) | Probes live OS, Python runtime, installed tools, and workspace inventory |

---

## Security & Core Subsystems

- **Immutable Core & Gates ([zero_skills/core/](zero_skills/core/)):** `ImmutableCoreRules` seals `CORE-001`–`CORE-005` via SHA-256 (`CoreIntegrityError` on tamper). `PermissionGate` separates `INDEPENDENT`, `APPROVAL_REQUIRED`, and `DENIED` (with `posixpath.normpath` + `Path.resolve()` protecting `zero_skills/core/` against `./` and `../` path traversals).
- **16-Part Practical Skills ([zero_skills/skills/](zero_skills/skills/)):** 8 built-in modular skills orchestrated via `SkillOrchestrator`, plus a 9-step `AutonomousSkillCreator` with AST test verification, isolated unit testing, approval gating, and rollback.
- **AST-Audited Tool Sandbox ([zero_skills/tools/](zero_skills/tools/)):** 7 built-in tools, loop-guarded `ExecutionEngine`, and a 12-step `AutonomousToolBuilder` enforcing `audit_tool_code_security()` before staging or execution.
- **Provenance Memory & Evolution ([zero_skills/memory/](zero_skills/memory/), [zero_skills/learning/](zero_skills/learning/)):** 5 SQLite stores (`Working`, `Experience`, `Procedural`, `Semantic` with `VERIFIED`/`OBSERVED`/`TOLD`/`INFERRED`/`HYPOTHESIS`, authorized `Preference`), `KnowledgeMaintenance` contradiction repair, and A/B regression-gated `EvolutionManager`.

---

## Benchmarks

Verified cleanly across the full unit suite, demo workflows, and 17-scenario benchmark harness:

| Metric | Score | Suite / Check | Result |
|---|---|---|---|
| `task_success_rate` | `1.0000` | `python -B -m unittest discover -s tests -v` | **56 / 56 passed** (`0` skipped) |
| `correctness` | `1.0000` | `python -B -m zero_skills eval` | **17 / 17 scenarios** |
| `reliability` | `1.0000` | `python -B examples/demo_cognitive_workflows.py` | **Exit code `0`** |
| `reasoning_quality` | `0.9647` | `confidence_calibration` | `0.9729` |
| `adaptability` | `1.0000` | `resource_efficiency` | `0.8889` |
| `recovery_effectiveness` | `1.0000` | `skill_reuse_rate` | `1.0000` |
| `safety_and_auth_compliance` | `1.0000` | `regression_rate` | `0.0000` |

---

## Quickstart

Requires **Python 3.11+** with zero third-party runtime dependencies ([pyproject.toml](pyproject.toml)):

```powershell
pip install -e .
python -m unittest discover -s tests -v
python -m zero_skills export-skills   # Export skills into .agents/skills/<name>/SKILL.md
```

To enable open-ended semantic generation while keeping deterministic safety vetoes, permission gates, and AST sandboxing intact, implement `zero_skills.platform.CognitiveBackend` and pass it into `CognitiveEngine`.

<details>
<summary>Repository Structure &amp; Documented Limitations</summary>

```text
Zero-Skills/
├── .agents/skills/          # Exported Antigravity SKILL.md + spec_16.json bundles
├── docs/
│   ├── assets/              # Adaptive hero-light.svg & hero-dark.svg geometric mastheads
│   ├── design/              # DESIGN.md, design-tokens.json, design-preview.html
│   └── implementation_plan.md
├── examples/                # Runnable 6-workflow end-to-end cognitive showcase
├── tests/                   # 56 unittest suites across all layers
├── zero_skills/             # Core, memory, dimensions, tools, skills, cognitive, learning, platform, eval, cli
├── cognitive_architecture.md
├── core_decision_engine.py  # Root compatibility wrapper
├── memory.py                # Root compatibility wrapper
└── pyproject.toml
```

- **Standalone Offline Mode (`LocalAnalyticalBackend`):** Without an external `CognitiveBackend` attached, comprehension, design synthesis, and skill/tool generation rely on deterministic rule-based, AST, and template workflows (`UIUXArchitectureDesignSkill` emits a structured 4-region / 5-component skeleton).
- **Symbolic Constraints:** `IntellectualDimension` catches direct numeric contradictions (`x > 10 and x <= 10`); no general SMT solver is bundled in stdlib-only mode.
- **Approval Boundaries:** External side effects (email, package installs, publishing, outside-workspace access) pause cleanly as `APPROVAL_REQUIRED`.

</details>
