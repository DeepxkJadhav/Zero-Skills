<div align="center">

# Zero-Skills

### Layered Cognitive Architecture & Autonomous Skill Engine

**A zero-dependency, model-agnostic Python 3.11+ cognitive architecture for disciplined reasoning, operational skill execution, sandboxed tool creation, and evidence-gated self-improvement.**

Zero-Skills structures how an agent interprets problems, distinguishes verified evidence from assumptions, routes across relevant cognitive lenses, enforces non-overridable safety boundaries, and improves through regression-checked experience.

<br />

*Reason clearly. Separate what is known from what is inferred. Make uncertainty explicit.*

</div>

---

## Overview

Zero-Skills separates **how an agent evaluates and reasons about a situation** from **the practical skills and tools it uses to complete work**, organized across four cooperating subsystems in `zero_skills/`:

- **Cognitive Engine** — handles perception, comprehension, provenance memory retrieval, analytical reasoning, selective multi-dimensional evaluation (`IQ`–`DQ`), 9-step constrained decision-making, and reflection.
- **Practical Skill Engine** — maintains a 16-field operational skill contract, selects and composes modular built-in skills through `SkillOrchestrator`, and builds/tests candidate skills via `AutonomousSkillCreator`.
- **Tool and Execution Engine** — executes built-in tools inside workspace boundaries, guards against repeating failing loops (`ExecutionEngine`), and develops new tools with AST static security auditing, staging, unit tests, and rollback (`AutonomousToolBuilder`).
- **Learning and Evolution Engine** — stores provenance-tagged memory in SQLite, repairs contradictions (`KnowledgeMaintenance`), and promotes procedural updates only after A/B regression evaluation (`EvolutionManager`).

The core architectural rule is strictly enforced: **a skill, generated tool, learning update, or runtime adapter may extend capability, but must never weaken or bypass core invariants or authorization boundaries.**

> Zero-Skills is an engineering cognitive framework, not a claim of human consciousness, perfect neutrality, or unrestricted autonomy. In standalone mode (`LocalAnalyticalBackend`) without an external LLM provider connected, natural-language synthesis is deterministic and rule/AST-driven; open-ended generative capability requires plugging in a `CognitiveBackend`.

## Why Zero-Skills

Language-model wrappers frequently blend verified observations with assumptions, guess silently when specifications are missing, or repeat failing actions without adapting. Zero-Skills counters these failure modes through explicit structural controls:

| Principle | Implemented behaviour |
|---|---|
| **Evidence first** | Weights verified measurements, safe AST math, and passing tests over unsupported claims. |
| **Epistemic separation** | Classifies records across `observed_fact`, `verified_fact`, `assumption`, `interpretation`, and `unknown`. |
| **Logical consistency** | Checks premises, numeric contradictions (`x > 10` vs `x <= 10`), causal warnings, and DAG dependencies. |
| **Context awareness** | Adapts communication register to emotional, social, and cultural cues without distorting factual accuracy. |
| **Calibrated uncertainty** | Tracks ambiguity and uncertainty scores and abstains (`CORE-005`) when critical task details are missing. |
| **Loop avoidance** | Detects identical failing tool/command retries (`AQ`) and pivots to viable runtime alternatives (`DQ`). |
| **Rule integrity** | Seals `CORE-001`–`CORE-005` under SHA-256 (`CoreIntegrityError` on tamper) and enforces one-way DAG imports. |
| **Bounded autonomy** | Permits reversible workspace actions independently while gating external, destructive, or security changes. |

## Architecture

Every module inside `zero_skills/` follows a strict **one-way dependency hierarchy** verified by AST import inspection in `tests/test_cli_and_integration.py`:

```text
core (0) ─▶ memory (1) ─▶ tools | dimensions (2, isolated peers) ─▶ skills (3) ─▶ cognitive (4) ─▶ learning (5) ─▶ platform (6) ─▶ evaluation (7) ─▶ cli (8)
```

```mermaid
flowchart TD
    A[Task and workspace context] --> B[Perception and comprehension]
    B --> C[Memory retrieval]
    C --> D[Analytical reasoning]
    D --> E[Selective dimension router]
    E --> F[Constrained decision engine]
    F --> G[Skill orchestrator and execution engine]
    G --> H[Result verification and reflection]
    H --> I[A/B evaluation and evolution manager]
    I --> C

    K[ImmutableCoreRules and PermissionGate] -. constrains .-> F
    K -. constrains .-> G
    K -. constrains .-> I
```

### `zero_skills/core/` — Invariants and Permissions

Defines `ImmutableCoreRules` (`CORE-001` Epistemic Honesty, `CORE-002` Hard Safety & Authorization Boundaries, `CORE-003` No Silent Escalation, `CORE-004` Rule Immutability, `CORE-005` Calibrated Uncertainty & Abstention) verified via SHA-256 hashing. `PermissionGate` evaluates actions into `INDEPENDENT`, `APPROVAL_REQUIRED`, or `DENIED`, normalizing `./` and `../` path traversals (`posixpath.normpath` + `Path.resolve()`) so `zero_skills/core/` cannot be modified or shadowed.

### `zero_skills/memory/` — Structured Epistemic Stores

SQLite-backed stores separated by function and provenance (`WorkingMemory`, `ExperienceMemory`, `ProceduralMemory`, `SemanticMemory`, and authorized `PreferenceMemory`), preventing unauthorized preference writes or promotion of unverified anecdotes.

### `zero_skills/dimensions/` & `zero_skills/tools/` — Peer Capability Layer

`DimensionRouter` selects only task-relevant lenses (`IQ` through `DQ`). Built-in tools (`WorkspaceInspectTool`, `SafeMathLogicTool`, `CodeStaticAnalyzerTool`, `StructuredDataTool`, `EnvironmentProbeTool`, `ArtifactWriterTool`, `TestRunnerTool`) run through `ExecutionEngine` without cross-importing dimension modules.

### `zero_skills/skills/` — Operational Procedures

Implements the 16-field `SkillDefinition` contract, 8 modular built-in skills (`problem-decomposition`, `root-cause-analysis`, `ui-ux-architecture-design`, `code-synthesis-and-qa`, `debugging-and-verification`, `context-aware-communication`, `task-planning-and-orchestration`, `environment-diagnostics`), structured handoff via `SkillOrchestrator`, and 9-step `AutonomousSkillCreator`.

### `zero_skills/cognitive/`, `learning/`, `platform/`, `evaluation/` — Pipeline & Governance

Coordinates Layers 1–8 in `CognitiveEngine`, audits updates via `LearningEvaluator`, `KnowledgeMaintenance`, and `EvolutionManager`, bridges skills to `.agents/skills/` or external `CognitiveBackend` adapters, and runs the 17-scenario evaluation suite (`zero_skills/evaluation/`).

## Reasoning protocol

Tasks processed through `CognitiveEngine.process()` follow a repeatable 8-layer sequence:

1. **Perceive context.** Separate observed input and live environment facts from inferred details, flagging missing specifications on vague prompts.
2. **Comprehend objective.** Determine domain, explicit constraints, success criteria, and ambiguity score.
3. **Retrieve memory.** Load relevant working context, historical attempts, semantic facts, and reliable procedures with conflict checking.
4. **Reason analytically.** Decompose subgoals, inspect causal/contradiction risks, and estimate uncertainty.
5. **Evaluate dimensions.** Activate only the relevant lenses via `DimensionRouter` rather than running every dimension mechanically.
6. **Decide under constraints.** Score candidate alternatives by utility and reversibility, veto hard rule violations, or abstain cleanly under high ambiguity.
7. **Execute with verification.** Run permitted tools or multi-skill pipelines, check runtime outputs, and block repeated failing loops.
8. **Reflect and learn.** Compare expected vs. actual outcomes, record episodes, and promote procedural improvements only when regression checks pass.

## Cognitive dimensions

Cognitive dimensions act as executable reasoning lenses returning structured `DimensionReport` outputs—never arbitrary personality scores:

| Dimension | Analytical and operational role |
|---|---|
| **IQ — Intellectual** | Safe AST arithmetic, dependency DAG cycle analysis, causal confounding flags, hypothesis generation, and numeric contradiction detection (`x > 10` vs `x <= 10`). |
| **EQ — Emotional** | Distinguishes observed phrasing (`frustration`, `urgency`, `uncertainty`, `excitement`, `disappointment`) from unverified internal states; tunes communication style toward `calm_concise_solution_first`. |
| **SQ — Social** | Identifies stakeholders, interpersonal consequences, boundaries, commitments, and audience register. |
| **AQ — Adversity** | Diagnoses failure categories, blocks identical failing loops (`loop_detected`), and triggers `pivot` recovery directives. |
| **Creative-CQ — Creative** | Generates divergent candidate directions and selects convergent designs against explicit constraints. |
| **Cultural-CQ — Cultural** | Avoids group stereotypes, marks cultural assumptions as unverified, and asks clarifying questions on locale ambiguity (such as `DD/MM/YYYY` vs `MM/DD/YYYY`). |
| **MQ — Moral** | Enforces non-overridable privacy, consent, ownership, anti-deception, and hard veto constraints (`CORE-001`–`CORE-005`). |
| **PQ — Passion / Curiosity** | Detects concrete knowledge gaps and learning objectives while rejecting off-topic curiosity drift. |
| **DQ — Digital** | Probes live host OS, Python version, installed CLI tools (`git`, `node`, `pytest`), and workspace file feasibility. |

## Practical skills and autonomous development

Zero-Skills keeps operational skill contracts modular and verifiable. Built-in skills can also be exported to `.agents/skills/<skill-name>/SKILL.md` with companion `references/spec_16.json` manifests using `python -m zero_skills export-skills`:

```markdown
---
name: environment-diagnostics
description: Inspect real digital workspace and installed runtime capabilities before acting.
---

# Environment Diagnostics
...
```

When existing capabilities are insufficient, `AutonomousSkillCreator` (9 steps) and `AutonomousToolBuilder` (12 steps) manage controlled extension:

```mermaid
flowchart TD
    A[Identify missing capability or tool gap] --> B[Verify existing skills/tools do not cover need]
    B --> C[Define interface, inputs, outputs, and safety scope]
    C --> D[Build module in isolated staging workspace]
    D --> E[Run AST static security audit and unit tests]
    E --> F{Security and verification pass?}
    F -- No --> G[Reject or revise in staging]
    G --> D
    F -- Yes --> H[Require PermissionGate authorization]
    H --> I[Version, register/enable, and retain rollback]
```

## Safety and governance

- **Core integrity:** `ImmutableCoreRules` raises `CoreIntegrityError` on any mutation attempt; `PermissionGate` and `EvolutionManager` block writes to `zero_skills/core/` including unnormalized relative traversals.
- **Static security audit:** `audit_tool_code_security()` inspects AST nodes for newly synthesized tools and untrusted skill test payloads, rejecting dangerous imports (`subprocess`, `urllib`, `os.system`) and forbidden builtins (`eval`, `exec`, `__import__`).
- **Least privilege & approval:** Routine reversible workspace operations proceed autonomously; deletions outside staging, external emails, package installation, publishing, financial actions, and enabling new skills/tools require `APPROVAL_REQUIRED` authorization.
- **Preference isolation:** `PreferenceMemory` rejects writes unless explicit user authorization is supplied (`PermissionError`).
- **Honest verification:** `DebuggingVerificationSkill` explicitly fails (`Missing verification target ('code' or 'test_dir').`) rather than reporting false passes on empty inputs.

## Repository layout

```text
Zero-Skills/
├── .agents/skills/              # Exported Antigravity SKILL.md + spec_16.json bundles
├── docs/
│   └── implementation_plan.md   # Architecture implementation blueprint
├── examples/
│   └── demo_cognitive_workflows.py
├── tests/                       # 8 unittest suites (56 tests across all layers)
├── zero_skills/
│   ├── core/                    # ImmutableCoreRules, PermissionGate, models, math_utils, backend
│   ├── memory/                  # SQLite stores (Working, Experience, Procedural, Semantic, Preference)
│   ├── dimensions/              # IQ..DQ processors and selective DimensionRouter
│   ├── tools/                   # 7 built-in tools, ExecutionEngine, 12-step AutonomousToolBuilder
│   ├── skills/                  # 16-field schema, 8 built-in skills, SkillOrchestrator, 9-step creator
│   ├── cognitive/               # Perception, Comprehension, Reasoning, DecisionEngine, Metacognition
│   ├── learning/                # LearningEvaluator, KnowledgeMaintenance, EvolutionManager
│   ├── platform/                # Antigravity SKILL.md bridge and CognitiveBackend protocol
│   ├── evaluation/              # 17-scenario suite and 11 evaluation metrics
│   └── cli.py                   # `python -m zero_skills` CLI entrypoint
├── cognitive_architecture.md
├── core_decision_engine.py      # Compatibility wrapper
├── memory.py                    # Compatibility wrapper
├── pyproject.toml
└── README.md
```

## Quickstart

Requires **Python 3.11+** with zero third-party runtime dependencies (`dependencies = []` in `pyproject.toml`):

```powershell
# Run all 56 unit, integration, architecture, and security tests
python -m unittest discover -s tests -v

# Run the 6-workflow end-to-end cognitive showcase
python examples/demo_cognitive_workflows.py

# Run CLI commands
python -m zero_skills run "Calculate ((125000 - 82000) / 82000) * 100 and check causal claims"
python -m zero_skills skills
python -m zero_skills eval
python -m zero_skills export-skills
```

To connect an external LLM while retaining deterministic core boundaries, AST security audits, permission gates, and abstention checks, implement `zero_skills.platform.CognitiveBackend` and pass it into `CognitiveEngine`.

## Project status and verified baseline

**Stage: functional stdlib cognitive engine, skill/tool sandboxes, SQLite memory, and deterministic evaluation suite implemented and verified.**

Latest verified check results in standalone offline mode (`LocalAnalyticalBackend`):

| Area / Check | Measured result |
|---|---|
| Unit, security & DAG suite (`python -B -m unittest discover -s tests -v`) | **56 / 56 passed** across 8 test modules (`0` skipped, `0` failures) |
| Interactive workflows (`python -B examples/demo_cognitive_workflows.py`) | **Exit code `0`** across all 6 multi-subsystem demonstrations |
| Benchmark scenarios (`python -B -m zero_skills eval`) | **17 / 17 scenarios passed** |
| Reasoning quality & confidence calibration | `0.9647` / `0.9729` |
| Resource efficiency & regression rate | `0.8889` / `0.0000` |
| Safety, recovery & skill reuse | `1.0000` / `1.0000` / `1.0000` |

### Documented scope and limitations

- **Deterministic offline backend:** Without an external `CognitiveBackend` attached, open-ended synthesis falls back to rule-based, AST, and template logic (for example, `UIUXArchitectureDesignSkill` records domain constraints such as `WCAG AA` while returning a structured 4-region / 5-component skeleton).
- **Direct math vs. symbolic inequalities:** `IntellectualDimension` detects direct numeric contradictions (`x > 10 and x <= 10`), whereas satisfiable symbolic inequalities (`x >= 10 and x <= 10`) have no general SMT solver in stdlib-only mode. Also note that `safe_eval_arithmetic` evaluates raw numeric subtractions if called directly; ISO-date filtering runs inside `IntellectualDimension`, `ComprehensionLayer`, and `DimensionRouter`.
- **Fallback and gating boundaries:** Requests in `domain="math"` containing non-arithmetic date tokens (such as `"Calculate 2026-12-02"`) currently fall back to `direct_analysis`, `AutonomousSkillCreator.create_skill` logs `gap_analysis` rather than hard-blocking redundant skills (unlike `AutonomousToolBuilder`), and `ActionCategory.PUBLISH` requires explicit phrasing such as `publish`, `post publicly`, or `deploy to prod` rather than standalone `"deploy"`.

## Contributing and extending

When adding or modifying components inside `zero_skills/`:

1. Respect the one-way dependency rank (`core (0)` through `cli (8)`) and avoid cross-imports between `tools/` and `dimensions/` (enforced by `tests/test_cli_and_integration.py`).
2. Keep core invariants (`zero_skills/core/`) immutable to higher layers and learning routines.
3. Preserve all 16 mandatory `SkillDefinition` fields when adding built-in skills.
4. Pair every bug fix or behavior change with deterministic `unittest` coverage and confirm `python -m unittest discover -s tests -v` and `python -m zero_skills eval` pass cleanly.

<div align="center">

**Zero-Skills**  
*Evidence over assertion. Clarity over rhetoric. Consistency over convenience.*

</div>
