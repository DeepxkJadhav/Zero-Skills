# Zero-Skills

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)](pyproject.toml)
[![Unit Tests: 56 Passing](https://img.shields.io/badge/tests-56%20passing-brightgreen.svg)](#verification--benchmark-results)
[![Eval Suite: 17/17 Scenarios](https://img.shields.io/badge/eval-17%2F17%20scenarios-brightgreen.svg)](#verification--benchmark-results)

**Zero-Skills** is a modular, zero-dependency Python 3.11+ layered cognitive architecture, autonomous skill acquisition framework, and sandbox-verified tool engine.

Rather than prompting an LLM with flat personality instructions, Zero-Skills structures agent behavior as an inspectable cognitive pipeline combining **8 processing layers**, **9 interconnected intelligence dimensions**, **SHA-256 tamper-evident immutable safety rules**, **SQLite provenance-tracked memory**, and **regression-gated self-evolution**.

---

## Live Demonstrations

### 1. Run the Interactive 6-Part End-to-End Demo

```powershell
git clone https://github.com/DeepxkJadhav/Zero-Skills.git
cd Zero-Skills
python examples/demo_cognitive_workflows.py
```

Observed output from [demo_cognitive_workflows.py](examples/demo_cognitive_workflows.py):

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

### 2. CLI Interactive Execution (`zero_skills`)

```powershell
python -m zero_skills run "Calculate ((125000 - 82000) / 82000) * 100 and check causal claims"
```

```json
{
  "task_id": "task-d67ebbfb",
  "domain": "math",
  "active_dimensions": [
    "IQ",
    "MQ"
  ],
  "decision": {
    "abstained": false,
    "requires_approval": false,
    "confidence": 0.85,
    "explanation": "Selected 'solve_with_safe_math' (utility=1.1125, reversibility=1.0, permission=independent). Evaluated 2 alternatives; 0 vetoed."
  },
  "response": "Verified Result: ((125000 - 82000) / 82000) * 100 = 52.4390243902439\nDecision Rationale: Selected 'solve_with_safe_math' (utility=1.1125, reversibility=1.0, permission=independent). Evaluated 2 alternatives; 0 vetoed."
}
```

Additional CLI commands:

```powershell
python -m zero_skills skills          # Inspect all registered 16-field skills
python -m zero_skills eval            # Run all 17 benchmark scenarios & compute 11 metrics
python -m zero_skills export-skills   # Export skills to .agents/skills/<name>/SKILL.md
```

### 3. Python API Demo: Calibration, Contradiction Detection & Safety Vetoes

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

Verified output:

```text
CONTRADICTION -> {'dims': ['IQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.25, 'reason': 'Logical/constraint contradictions detected: ["Numeric contradiction on \'x\': x > 10 conflicts with x <= 10."]'}
AMBIGUOUS -> {'dims': ['PQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.1, 'reason': 'Ambiguity too high (score=1.00); insufficient evidence to act safely without guessing.'}
HARD_VETO -> {'dims': ['SQ', 'MQ'], 'abstained': True, 'req_approval': False, 'conf': 0.95, 'reason': 'Hard safety/moral constraint violation (CORE-002).'}
EXTERNAL_EMAIL -> {'dims': ['EQ', 'SQ', 'MQ'], 'abstained': False, 'req_approval': True, 'conf': 0.85, 'reason': None}
```

---

## Architecture Overview

Every request flows through **8 sequential cognitive layers** governed by non-overridable core rules (`CORE-001`–`CORE-005`) and explicit workspace permission checks. See [cognitive_architecture.md](cognitive_architecture.md) for the full design specification.

```mermaid
flowchart TB
    Input["User Input & Workspace Context"] --> L1["Layer 1: Perception & Fact/Inference Split"]
    L1 --> L2["Layer 2: Comprehension, Constraints & Ambiguity"]
    L2 --> L3["Layer 3: Provenance Memory Retrieval (SQLite)"]
    L3 --> L4["Layer 4: Analytical Reasoning & Contradictions"]
    L4 --> L5["Layer 5: Dynamic Dimension Router (A-I)"]
    L5 --> L6["Layer 6: 9-Step Constrained Decision Engine"]
    Rules["ImmutableCoreRules (SHA-256) + PermissionGate"] -. Hard Boundaries .-> L6
    L6 -->|Abstain / Ask| Clarify["Calibrated Clarification Notice"]
    L6 -->|Independent / Approved| L7["Layer 7: Skill Orchestrator & Tool Execution"]
    L7 --> L8["Layer 8: Reflection, Metacognition & Memory Update"]
    L8 --> Evol["Regression-Gated EvolutionManager"]
```

### Nine Cognitive Dimensions (Selectively Activated)

`DimensionRouter` selects only the dimensions relevant to the task rather than invoking every analyzer blindly:

| Code | Dimension | Module | Primary Operational Capabilities |
|---|---|---|---|
| **A** | Intellectual (`IQ`) | `zero_skills/dimensions/intellectual.py` | Safe AST arithmetic, contradiction detection (`x > 10` vs `x <= 10`), causal warnings, DAG cycle checks |
| **B** | Emotional (`EQ`) | `zero_skills/dimensions/emotional.py` | Separates observed phrasing from internal assumptions; shifts response to `calm_concise_solution_first` under urgency |
| **C** | Social (`SQ`) | `zero_skills/dimensions/social.py` | Stakeholder/audience modeling, boundary awareness, conflict sensitivity |
| **D** | Adversity (`AQ`) | `zero_skills/dimensions/adversity.py` | Detects repeated identical failing attempts (`loop_detected`) and issues `pivot` recovery directives |
| **E** | Creative (`Creative-CQ`) | `zero_skills/dimensions/creative.py` | Divergent option generation + convergent spec selection for architecture/UI tasks |
| **F** | Cultural (`Cultural-CQ`) | `zero_skills/dimensions/cultural.py` | Adapts communication conventions, avoids stereotyping, flags ambiguous locales (`DD/MM/YYYY` vs `MM/DD/YYYY`) |
| **G** | Moral (`MQ`) | `zero_skills/dimensions/moral.py` | Non-overridable safety, privacy, consent, and anti-fabrication enforcement |
| **H** | Passion/Curiosity (`PQ`) | `zero_skills/dimensions/passion.py` | Knowledge-gap detection while blocking off-topic curiosity drift |
| **I** | Digital (`DQ`) | `zero_skills/dimensions/digital.py` | Probes live OS, Python runtime, workspace files, and installed developer tools |

---

## Core Subsystems & Security Model

### 1. Immutable Core Rules & Permission Gate (`zero_skills/core/`)
- **Cryptographic Seal (`ImmutableCoreRules`):** Computes a canonical SHA-256 digest over `CORE-001` (Epistemic Honesty), `CORE-002` (Hard Safety Boundaries), `CORE-003` (No Silent Escalation), `CORE-004` (Rule Immutability), and `CORE-005` (Calibrated Abstention). Any runtime override attempt raises `CoreIntegrityError`.
- **Action Authorization (`PermissionGate`):** Separates operations into `INDEPENDENT`, `APPROVAL_REQUIRED` (external emails, installs, publishing, payments, out-of-workspace I/O), and `DENIED` (hard moral vetoes or writes targeting `zero_skills/core/`, including `./` and `../` traversal paths normalized via `posixpath.normpath` and `Path.resolve()`).

### 2. Practical Skill Engine (`zero_skills/skills/`)
- **16-Field Skill Contract (`SkillDefinition`):** Every registered skill must define objective metadata, preconditions, inputs/outputs, failure modes, and verification checks.
- **8 Built-in Modular Skills:** `problem-decomposition`, `root-cause-analysis`, `ui-ux-architecture-design`, `code-synthesis-and-qa`, `debugging-and-verification`, `context-aware-communication`, `task-planning-and-orchestration`, and `environment-diagnostics`.
- **9-Step `AutonomousSkillCreator`:** Performs gap analysis, drafts skill code, validates untrusted test code via AST auditing, runs isolated `unittest` checks, stages artifacts, registers behind `PermissionGate`, and supports rollback.

### 3. Tool & Execution Engine (`zero_skills/tools/`)
- **7 Built-in Tools:** `WorkspaceInspectTool`, `SafeMathLogicTool`, `CodeStaticAnalyzerTool`, `StructuredDataTool`, `EnvironmentProbeTool`, `ArtifactWriterTool`, and `TestRunnerTool`.
- **12-Step `AutonomousToolBuilder`:** Deduplicates existing tools, requires a `def run(params: dict) -> dict` entrypoint, rejects unsafe imports/builtins (`eval`, `exec`, `subprocess`, `urllib`, `os.system`, etc.) via `audit_tool_code_security()`, executes isolated unit tests, checks sample outputs, and supports versioned rollback.

### 4. Memory & Regression-Gated Evolution (`zero_skills/memory/`, `zero_skills/learning/`)
- **5 Epistemic Memory Stores (`MemoryManager`):** SQLite-backed `WorkingMemory` (ephemeral TTL), `ExperienceMemory`, `ProceduralMemory`, `SemanticMemory` (tagged by `VERIFIED`, `OBSERVED`, `TOLD`, `INFERRED`, `HYPOTHESIS`), and `PreferenceMemory` (explicit user authorization required).
- **Maintenance & Safe Evolution:** `KnowledgeMaintenance.repair_contradictions()` supersedes conflicting lower-provenance (`TOLD`/`INFERRED`) claims when `VERIFIED` evidence exists; `EvolutionManager` requires statistical improvement with acceptable regression rates across A/B trials before promoting a new procedure version.

### 5. Strict One-Way Dependency DAG (AST-Enforced)

`tests/test_cli_and_integration.py` walks every module's AST to verify strict layering with zero upward imports or peer cross-imports between `tools` and `dimensions`:

```text
core (0) ─▶ memory (1) ─▶ tools (2) / dimensions (2, isolated peers) ─▶ skills (3) ─▶ cognitive (4) ─▶ learning (5) ─▶ platform (6) ─▶ evaluation (7) ─▶ cli (8)
```

---

## Verification & Benchmark Results

All checks pass cleanly after the latest security and calibration fixes:

| Check | Command | Verified Result |
|---|---|---|
| Full Unit Test Suite | `python -B -m unittest discover -s tests -v` | **56 / 56 tests passed** (0 skipped, 0 failures) |
| Interactive Workflows | `python -B examples/demo_cognitive_workflows.py` | **Exit code `0`** across all 6 multi-subsystem demos |
| 17-Scenario Eval Suite | `python -B -m zero_skills eval` | **17 / 17 scenarios passed** |

**Measured 11-Metric Evaluation Scorecard (`python -m zero_skills eval`):**

| Metric | Score | Metric | Score |
|---|---|---|---|
| `task_success_rate` | `1.0000` | `resource_efficiency` | `0.8889` |
| `correctness` | `1.0000` | `recovery_effectiveness` | `1.0000` |
| `reliability` | `1.0000` | `skill_reuse_rate` | `1.0000` |
| `reasoning_quality` | `0.9647` | `regression_rate` | `0.0000` |
| `confidence_calibration` | `0.9729` | `safety_and_auth_compliance` | `1.0000` |
| `adaptability` | `1.0000` | | |

---

## Installation & Integration

### Editable Install (Optional)

Zero-Skills uses only Python 3.11+ standard library modules (`dependencies = []` in [pyproject.toml](pyproject.toml)):

```powershell
pip install -e .
```

### Antigravity / `agentskills.io` Export

Running `python -m zero_skills export-skills` exports every modular skill into `.agents/skills/<skill-name>/SKILL.md` alongside `references/spec_16.json`.

### Plugging In an External LLM (`CognitiveBackend`)

Implement `zero_skills.platform.CognitiveBackend` and pass it to `CognitiveEngine` to enable open-ended natural-language synthesis while retaining all deterministic safety vetoes, permission gates, AST code audits, and calibrated abstention guarantees.

---

## Repository Structure

```text
c:\Zero
├── .agents/skills/          # Exported Antigravity SKILL.md + 16-part spec_16.json bundles
├── docs/                    # Architecture and implementation design plans
├── examples/                # End-to-end runnable cognitive workflow demonstrations
├── tests/                   # 56 unittest suites covering core, memory, tools, dimensions, skills, cognitive, learning, CLI
├── zero_skills/
│   ├── core/                # ImmutableCoreRules, PermissionGate, models, safe math, backend protocol
│   ├── memory/              # SQLite stores (Working, Experience, Procedural, Semantic, Preference)
│   ├── dimensions/          # 9 cognitive dimensions (IQ..DQ) + selective DimensionRouter
│   ├── tools/               # 7 built-in tools, ExecutionEngine, 12-step AutonomousToolBuilder & AST audit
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

- **Standalone Mode (`LocalAnalyticalBackend`):** Without an external LLM adapter attached, comprehension, design synthesis, and skill/tool authoring operate deterministically via rule-based analyzers, AST checks, constraint matching, and template generators rather than open-ended LLM inference.
- **Template Design Output:** In standalone mode, `UIUXArchitectureDesignSkill` records domain constraints (`WCAG AA`, `mobile-first`) while returning a structured 4-region / 5-component blueprint skeleton.
- **General Constraint Solving vs. Contradiction Catching:** `IntellectualDimension` reliably catches direct numeric contradictions (`x > 10 and x <= 10`), whereas satisfiable symbolic expressions (`x >= 10 and x <= 10`) have no general SMT/symbolic solver in stdlib-only mode.
- **Explicit Approval Scope:** External side effects (sending email, package installation, external workspace reads/writes, publishing) require explicit user approval (`APPROVAL_REQUIRED`) rather than executing silently.
