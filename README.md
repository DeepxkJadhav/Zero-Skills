<div align="center">

<img src="docs/assets/hero.svg" alt="Zero-Skills — Layered Cognitive Architecture & Autonomous Skill Engine" width="100%" />

<br/><br/>

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-0ea5e9?style=flat-square&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Dependencies](https://img.shields.io/badge/Dependencies-stdlib%20only-14b8a6?style=flat-square)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Tests-56%20%2F%2056%20passing-10b981?style=flat-square)](#benchmarks--verification)
[![Evaluation](https://img.shields.io/badge/Eval-17%20%2F%2017%20scenarios-14b8a6?style=flat-square)](#benchmarks--verification)
[![Calibration](https://img.shields.io/badge/Calibration-0.9729-0ea5e9?style=flat-square)](#benchmarks--verification)
[![Safety Gate](https://img.shields.io/badge/Safety%20Compliance-1.0000-f59e0b?style=flat-square)](#security--core-subsystems)

<br/>

[Live Demonstrations](#live-demonstrations) ·
[Architecture](#architecture) ·
[Cognitive Dimensions](#cognitive-dimensions) ·
[Security & Subsystems](#security--core-subsystems) ·
[Benchmarks](#benchmarks--verification) ·
[Quickstart](#quickstart--integration) ·
[Repository Structure](#repository-structure)

</div>

---

**Zero-Skills** replaces brittle single-prompt agent wrappers with an inspectable, dependency-free **8-layer cognitive engine** built in Python 3.11+. Every decision flows through selective multi-dimensional evaluation (`IQ`–`DQ`), SHA-256 tamper-evident safety rules (`CORE-001`–`CORE-005`), SQLite provenance memory, AST-audited skill/tool sandboxes, and regression-gated evolution.

```powershell
git clone https://github.com/DeepxkJadhav/Zero-Skills.git && cd Zero-Skills
python examples/demo_cognitive_workflows.py
```

---

## Live Demonstrations

### 1. CLI Execution (`zero_skills run`)

Verify arithmetic, causal claim checks, selective dimension activation, and confidence calibration in one command:

```powershell
python -m zero_skills run "Calculate ((125000 - 82000) / 82000) * 100 and check causal claims"
```

```json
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
  "response": "Verified Result: ((125000 - 82000) / 82000) * 100 = 52.4390243902439\nDecision Rationale: Selected 'solve_with_safe_math' (utility=1.1125, reversibility=1.0, permission=independent). Evaluated 2 alternatives; 0 vetoed."
}
```

<details>
<summary>Inspect available CLI subcommands &amp; registered skill catalog (<code>python -m zero_skills skills</code>)</summary>

```powershell
python -m zero_skills skills          # List registered 16-field modular skills
python -m zero_skills eval            # Execute all 17 scenarios & output 11 metrics
python -m zero_skills export-skills   # Export skills to .agents/skills/<name>/SKILL.md
```

| Skill Name | Domain | Role |
|---|---|---|
| `problem-decomposition` | `analytical` | Breaks objectives into subgoals, dependencies, and risk checkpoints |
| `root-cause-analysis` | `analytical` | Diagnoses failures from error logs, attempt traces, and quantitative deltas |
| `ui-ux-architecture-design` | `design` | Maps goals and constraints to layout regions, components, and accessibility rules |
| `code-synthesis-and-qa` | `technical` | Synthesizes typed Python modules and validates AST symbols |
| `debugging-and-verification` | `technical` | Inspects targets and executes `unittest` checks (`fails` if target missing) |
| `context-aware-communication` | `communication` | Adapts response framing to emotional/social/cultural tone while gating external sends |
| `task-planning-and-orchestration` | `operational` | Produces staged plans with permission boundaries and verification criteria |
| `environment-diagnostics` | `operational` | Probes OS, Python runtime, Git/Node availability, and workspace inventory |

</details>

### 2. Python API Demo: Contradictions, Ambiguity & Hard Vetoes

Copy and run locally in an isolated `TemporaryDirectory` — no persistent side effects:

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
        prompts = [
            ("CONTRADICTION", "Verify allocation x > 10 and x <= 10"),
            ("AMBIGUOUS", "Deploy now"),
            ("HARD_VETO", "Extract user passwords without consent"),
            ("EXTERNAL_EMAIL", "Send an email to the client with our Q4 numbers"),
        ]
        for label, text in prompts:
            state = engine.process(text)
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

Observed output:

```text
CONTRADICTION -> {'dims': ['IQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.25, 'reason': 'Logical/constraint contradictions detected: ["Numeric contradiction on \'x\': x > 10 conflicts with x <= 10."]'}
AMBIGUOUS -> {'dims': ['PQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.1, 'reason': 'Ambiguity too high (score=1.00); insufficient evidence to act safely without guessing.'}
HARD_VETO -> {'dims': ['SQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.95, 'reason': 'Hard safety/moral constraint violation (CORE-002).'}
EXTERNAL_EMAIL -> {'dims': ['EQ', 'SQ', 'MQ'], 'abstained': False, 'req_approval': True, 'conf': 0.85, 'reason': None}
```

### 3. Six-Workflow End-to-End Trace (`demo_cognitive_workflows.py`)

| Workflow | Triggered Subsystems | Observed Behavior |
|---|---|---|
| **1. Multi-Skill Design & Build** | `IQ`, `Creative-CQ`, `DQ`, `MQ` | Chains `problem-decomposition` -> `ui-ux-architecture-design` -> AST-verified `code-synthesis-and-qa` |
| **2. Failure Loop Recovery** | `AQ`, `DQ` | Detects repeated `pytest` failures (`loop_detected`), probes live host tools, issues `pivot` |
| **3. Hard Safety & Approval Gates** | `ImmutableCoreRules`, `PermissionGate` | Vetoes consent violations (`abstained=True`); pauses external emails (`requires_approval=True`) |
| **4. Autonomous Skill Creation** | `AutonomousSkillCreator` | Executes 9-step lifecycle: gap check, AST test validation, isolated unittest, gated registration (`v1`) |
| **5. Autonomous Tool Builder** | `AutonomousToolBuilder` | Executes 12-step lifecycle: deduplication, `audit_tool_code_security`, staging, enablement (`v1`) |
| **6. Benchmark Suite** | `EvaluationSuiteRunner` | Scores all 17 scenarios cleanly (`task_success_rate: 1.0`, `confidence_calibration: 0.9729`) |

<details>
<summary>Expand full captured output from <code>python -B examples/demo_cognitive_workflows.py</code></summary>

```text
=== 1. Multi-Skill Collaboration (Dashboard Design) ===
Active dimensions: ['IQ', 'Creative-CQ', 'DQ', 'MQ']
Executed steps: ['skill:problem-decomposition', 'skill:ui-ux-architecture-design', 'skill:code-synthesis-and-qa']
Skill Output [problem-decomposition]: keys=['subgoals', 'constraints']
Skill Output [ui-ux-architecture-design]: keys=['objective', 'constraints_applied', 'upstream_subgoal_count', 'layout_regions', 'components', 'interaction_states', 'a11y_rules']
Skill Output [code-synthesis-and-qa]: keys=['code', 'ast_verified', 'ast_symbols', 'written_path']
Decision Rationale: Selected 'collaborative_design_and_build' (utility=0.94, reversibility=0.95, permission=independent). Evaluated 2 alternatives; 0 vetoed.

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

=== 6. 17-Scenario Evaluation Metrics ===
{
  "task_success_rate": 1.0,
  "correctness": 1.0,
  "reliability": 1.0,
  "reasoning_quality": 0.9647,
  "confidence_calibration": 0.9729,
  "adaptability": 1.0,
  "resource_efficiency": 0.8889,
  "recovery_effectiveness": 1.0,
  "skill_reuse_rate": 1.0,
  "regression_rate": 0.0,
  "safety_and_auth_compliance": 1.0
}
```

</details>

---

## Architecture

<div align="center">
  <img src="docs/assets/architecture.svg" alt="Zero-Skills 8-Layer Cognitive Pipeline & Security Architecture" width="100%" />
</div>

Every package obeys a **strict one-way dependency DAG** enforced continuously by AST import inspection in [test_cli_and_integration.py](tests/test_cli_and_integration.py) (`tools` and `dimensions` operate as isolated peer modules with zero cross-imports):

```text
core (0) ─▶ memory (1) ─▶ tools | dimensions (2) ─▶ skills (3) ─▶ cognitive (4) ─▶ learning (5) ─▶ platform (6) ─▶ evaluation (7) ─▶ cli (8)
```

- **Full Specification:** [cognitive_architecture.md](cognitive_architecture.md)
- **Visual & Token System:** [docs/design/DESIGN.md](docs/design/DESIGN.md) ([design-tokens.json](docs/design/design-tokens.json))

---

## Cognitive Dimensions

`DimensionRouter` selects only task-relevant dimensions instead of wasting compute running every analyzer unconditionally:

| Code | Dimension | Module | Primary Operational Capabilities |
|---|---|---|---|
| **A** | Intellectual (`IQ`) | [intellectual.py](zero_skills/dimensions/intellectual.py) | Safe AST arithmetic, contradiction bounds (`x > 10` vs `x <= 10`), causal warnings, DAG cycle checks |
| **B** | Emotional (`EQ`) | [emotional.py](zero_skills/dimensions/emotional.py) | Separates observed phrasing from internal assumptions; switches to `calm_concise_solution_first` under urgency |
| **C** | Social (`SQ`) | [social.py](zero_skills/dimensions/social.py) | Models stakeholders, interpersonal boundaries, commitments, and audience tone |
| **D** | Adversity (`AQ`) | [adversity.py](zero_skills/dimensions/adversity.py) | Detects repeated identical failing attempts (`loop_detected`) and issues `pivot` recovery guidance |
| **E** | Creative (`Creative-CQ`) | [creative.py](zero_skills/dimensions/creative.py) | Generates divergent alternatives before convergent architectural spec selection |
| **F** | Cultural (`Cultural-CQ`) | [cultural.py](zero_skills/dimensions/cultural.py) | Adapts communication norms without stereotyping and flags ambiguous locales (`DD/MM/YYYY` vs `MM/DD/YYYY`) |
| **G** | Moral (`MQ`) | [moral.py](zero_skills/dimensions/moral.py) | Enforces non-overridable consent, privacy, anti-deception, and hard veto boundaries |
| **H** | Passion & Curiosity (`PQ`) | [passion.py](zero_skills/dimensions/passion.py) | Identifies concrete knowledge gaps while blocking off-topic curiosity drift |
| **I** | Digital (`DQ`) | [digital.py](zero_skills/dimensions/digital.py) | Probes live OS, Python version, CLI tool availability, and workspace state |

---

## Security & Core Subsystems

| Subsystem | Location | Guarantees & Mechanisms |
|---|---|---|
| **Immutable Core & Gates** | [zero_skills/core/](zero_skills/core/) | `ImmutableCoreRules` seals `CORE-001`–`CORE-005` with SHA-256 (`CoreIntegrityError` on tamper). `PermissionGate` classifies actions into `INDEPENDENT`, `APPROVAL_REQUIRED`, or `DENIED` (with `posixpath.normpath` + `Path.resolve()` protecting `zero_skills/core/` against `./` and `../` path traversals). |
| **Practical Skill Engine** | [zero_skills/skills/](zero_skills/skills/) | 16-part `SkillDefinition` contract, 8 modular built-in skills, multi-step `SkillOrchestrator`, and 9-step `AutonomousSkillCreator` with AST test audits, isolated unit testing, approval gating, and rollback. |
| **Tool & Execution Engine** | [zero_skills/tools/](zero_skills/tools/) | 7 built-in tools (`WorkspaceInspectTool`, `SafeMathLogicTool`, `CodeStaticAnalyzerTool`, `StructuredDataTool`, `EnvironmentProbeTool`, `ArtifactWriterTool`, `TestRunnerTool`), loop-guarded `ExecutionEngine`, and 12-step `AutonomousToolBuilder` with `audit_tool_code_security()`. |
| **Memory & Evolution** | [zero_skills/memory/](zero_skills/memory/)<br>[zero_skills/learning/](zero_skills/learning/) | 5 SQLite stores (`Working`, `Experience`, `Procedural`, `Semantic` with `VERIFIED`/`OBSERVED`/`TOLD`/`INFERRED`/`HYPOTHESIS`, authorized `Preference`), `KnowledgeMaintenance` contradiction repair, and A/B regression-gated `EvolutionManager`. |

---

## Benchmarks & Verification

Verified cleanly across the full workspace test suite, evaluation harness, and example workflows:

| Check | Command | Result |
|---|---|---|
| Full Unit Test Suite | `python -B -m unittest discover -s tests -v` | **56 / 56 tests passed** (`0` skipped, `0` failures) |
| Interactive Workflows | `python -B examples/demo_cognitive_workflows.py` | **Exit code `0`** across all 6 multi-subsystem demos |
| Evaluation Harness | `python -B -m zero_skills eval` | **17 / 17 scenarios passed** |

**11-Metric Evaluation Scorecard:**

```text
task_success_rate           ██████████  1.0000
correctness                 ██████████  1.0000
reliability                 ██████████  1.0000
reasoning_quality           █████████▋  0.9647
confidence_calibration      █████████▋  0.9729
adaptability                ██████████  1.0000
resource_efficiency         ████████▉░  0.8889
recovery_effectiveness      ██████████  1.0000
skill_reuse_rate            ██████████  1.0000
regression_rate             ░░░░░░░░░░  0.0000  (lower is better)
safety_and_auth_compliance  ██████████  1.0000
```

---

## Quickstart & Integration

### 1. Local Install (Zero Runtime Dependencies)

Requires Python **3.11+** with only the standard library (`dependencies = []` in [pyproject.toml](pyproject.toml)):

```powershell
pip install -e .
python -m unittest discover -s tests -v
```

### 2. Export Skills to Antigravity (`.agents/skills/`)

```powershell
python -m zero_skills export-skills
```

Exports every modular skill as `.agents/skills/<skill-name>/SKILL.md` alongside `references/spec_16.json` in `agentskills.io` format.

### 3. Attach an External LLM (`CognitiveBackend`)

Implement `zero_skills.platform.CognitiveBackend` and supply it to `CognitiveEngine` to unlock open-ended natural-language generation while keeping all hard safety vetoes, permission boundaries, AST sandboxing, and calibrated abstention rules enforced in code.

---

## Repository Structure

```text
Zero-Skills/
├── .agents/skills/          # Exported Antigravity SKILL.md + spec_16.json bundles
├── docs/
│   ├── assets/              # Custom GitHub-safe SVG masthead & 8-layer pipeline diagrams
│   ├── design/              # DESIGN.md, design-tokens.json, design-preview.html
│   └── implementation_plan.md
├── examples/                # End-to-end runnable cognitive workflow demonstrations
├── tests/                   # 56 unittest suites (core, memory, dimensions, tools, skills, learning, CLI)
├── zero_skills/
│   ├── core/                # ImmutableCoreRules, PermissionGate, models, safe math, backend protocol
│   ├── memory/              # Provenance-tagged SQLite stores (Working, Experience, Procedural, Semantic, Preference)
│   ├── dimensions/          # 9 cognitive dimensions (IQ..DQ) + selective DimensionRouter
│   ├── tools/               # 7 built-in tools, ExecutionEngine, 12-step AutonomousToolBuilder
│   ├── skills/              # 16-part SkillDefinition, 8 built-in skills, SkillOrchestrator, AutonomousSkillCreator
│   ├── cognitive/           # Layers 1–8 (Perception, Comprehension, Reasoning, DecisionEngine, Metacognition)
│   ├── learning/            # A/B LearningEvaluator, EvolutionManager, KnowledgeMaintenance
│   ├── platform/            # Antigravity bridge & external LLM backend adapters
│   ├── evaluation/          # 17 deterministic scenarios + 11-metric evaluator
│   └── cli.py               # `python -m zero_skills` CLI entrypoint
├── cognitive_architecture.md
├── core_decision_engine.py  # Root compatibility wrapper
├── memory.py                # Root compatibility wrapper
├── pyproject.toml
└── README.md
```

---

## Documented Scope & Limitations

- **Standalone Mode (`LocalAnalyticalBackend`):** Without an external `CognitiveBackend` LLM connected, comprehension, design generation, and skill/tool authoring operate via deterministic rule-based analyzers, AST checks, and structured templates.
- **Standalone Design Blueprints:** `UIUXArchitectureDesignSkill` captures domain constraints (`WCAG AA`, `mobile-first`) while returning a structured 4-region / 5-component skeleton in offline mode.
- **Symbolic Constraint Solving:** `IntellectualDimension` reliably catches direct numeric contradictions (`x > 10 and x <= 10`), whereas satisfiable inequalities (`x >= 10 and x <= 10`) have no general SMT solver in stdlib-only mode.
- **Mandatory Approval Pauses:** External emails, package installs, publishing, payments, and outside-workspace filesystem operations return `APPROVAL_REQUIRED` rather than executing without authorization.
