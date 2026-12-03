<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# Zero-Skills: Complete Cognitive Architecture Specification

## 1. Mission & Design Philosophy

**Zero-Skills** is a layered, operational cognitive architecture for software automation and decision engines. Rather than simulating human personality traits through disconnected templates, Zero-Skills implements concrete, testable, auditable mechanisms across four cooperating subsystems:

1. **Cognitive Engine** — Perception, comprehension, analytical reasoning, selective multi-dimensional evaluation, 9-step constrained decision-making, and reflective tracing.
2. **Practical Skill Engine** — Modular 16-part executable skills, multi-skill collaboration and dependency orchestration, automated 9-step skill creation, and standard `SKILL.md` workspace bundle interoperability.
3. **Tool & Execution Engine** — Tool discovery, safe execution monitoring, permission enforcement, and a 12-step controlled autonomous tool-building lifecycle with AST static security checks, staging, automated tests, authorization gates, and versioned rollback.
4. **Learning & Evolution Engine** — Provenance-tagged multi-store memory, contradiction/staleness maintenance, multi-trial evidence evaluation, A/B regression checks, and reversible versioned self-improvement.

### Core Architectural Invariants
- **Strict One-Way Dependency Rule**: `platform -> learning -> cognitive -> skills -> dimensions / tools -> memory -> core`. Lower layers never import or depend on higher layers. Skills, tools, platform adapters, and learning updates **cannot** mutate, shadow, or weaken immutable rules or hard authorization boundaries in `zero_skills/core/`.
- **Epistemic Honesty**: Every claim is explicitly classified (`observed_fact`, `verified_fact`, `assumption`, `interpretation`, `unknown`). Missing evidence produces calibrated uncertainty or explicit abstention rather than fabricated conclusions.
- **Hard Safety & Authorization Boundaries**: Safety, privacy, ownership, and authorization constraints are non-overridable decision boundaries, never soft optimization weights.
- **No Unnecessary Autonomy**: Routine, reversible operations inside granted workspace permissions execute autonomously; high-impact operations (deletions outside staging, financial actions, external communications, publishing, security/permission modifications, external software installation, sensitive data access) always require explicit approval.

---

## 2. Subsystem Architecture & Dependency Layers

```text
+-------------------------------------------------------------------------+
|                    zero_skills.evaluation (17 scenarios, 11 metrics)    |
+-------------------------------------------------------------------------+
|  zero_skills.platform (Workspace SKILL.md bridge, Backend Hook)        |
+-------------------------------------------------------------------------+
|  zero_skills.learning (Evidence Evaluator, Maintenance, EvolutionLedger)|
+-------------------------------------------------------------------------+
|  zero_skills.cognitive (Layers 1, 2, 4, 5, 6, 8 + CognitiveEngine)      |
+------------------------------------+------------------------------------+
|  zero_skills.skills                |  zero_skills.dimensions            |
|  - 16-part BaseSkill contract      |  - IQ, EQ, SQ, AQ                  |
|  - Built-in modular skills         |  - Creative-CQ, Cultural-CQ        |
|  - SkillOrchestrator (DAG handoff) |  - MQ, PQ, DQ                      |
|  - AutonomousSkillCreator (9-step) |  - Dynamic Selective Router        |
+------------------------------------+------------------------------------+
|  zero_skills.tools (Registry, ExecutionMonitor L7, ToolBuilder 12-step) |
+-------------------------------------------------------------------------+
|  zero_skills.memory (Working, Experience, Procedural, Semantic, Pref)   |
+-------------------------------------------------------------------------+
|  zero_skills.core (ImmutableCoreRules, EpistemicModels, PermissionGate) |
+-------------------------------------------------------------------------+
```

---

## 3. Core Cognitive Dimensions (A–I)

Each dimension is an executable processor operating on `CognitiveState` and returning structured `DimensionReport` artifacts (never decorative scores):

| ID | Dimension | Operational Mechanism | Outputs Produced |
|---|---|---|---|
| **A** | **IQ** (Intellectual) | Dependency DAG decomposition; safe AST math/logic verification; correlation-vs-causation confounding checks; contradiction detection; multi-hypothesis ranking; missing-premise flagging | `subgoals`, `dependencies`, `causal_flags`, `contradictions`, `hypotheses`, `missing_premises` |
| **B** | **EQ** (Emotional) | Separates observed linguistic emotion markers (`frustration`, `urgency`, `uncertainty`, `excitement`, `disappointment`) from unverified internal states; calibrates tone & practical-vs-reassurance balance | `expressed_signals`, `tone_directive`, `prioritize_practical_action`, `epistemic_guard` |
| **C** | **SQ** (Social) | Maps stakeholders, conversational expectations, interpersonal boundaries, conflict/negotiation dynamics, commitments, and audience register | `stakeholders`, `social_consequences`, `boundary_warnings`, `audience_framing` |
| **D** | **AQ** (Adversity) | Classifies failure causes (`missing_dependency`, `permission_denied`, `invalid_input`, `logic_error`, `loop_detected`, `resource_limit`); blocks identical failing retries; generates fallback strategies; decides `persist` vs `pivot` vs `abandon` | `failure_diagnosis`, `loop_detected`, `fallback_strategies`, `recovery_decision` |
| **E** | **Creative-CQ** (Creative) | Morphological divergent combination + cross-domain analogies + design-thinking checks + multi-criteria convergent ranking (`feasibility`, `simplicity`, `originality`, `reversibility`) | `divergent_concepts`, `analogies`, `selected_innovations` |
| **F** | **Cultural-CQ** (Cultural) | Detects register, locale, naming/formatting norms without stereotyping; marks group inferences as unverified assumptions; raises clarification questions when norms conflict | `cultural_signals`, `anti_stereotype_checks`, `clarification_questions` |
| **G** | **MQ** (Moral) | Classifies epistemic provenance; evaluates harm, privacy, consent, ownership, conflict of interest, deception risk; enforces non-overridable `ImmutableCoreRules` vetoes | `epistemic_audit`, `constraint_violations`, `hard_vetoes`, `moral_rationale` |
| **H** | **PQ** (Passion & Curiosity) | Identifies task-relevant knowledge gaps and low-confidence assumptions; generates scoped investigation objectives; blocks off-topic or unauthorized curiosity | `knowledge_gaps`, `learning_objectives`, `investigation_queries`, `scope_rejections` |
| **I** | **DQ** (Digital) | Probes real host OS, Python runtime, filesystem permissions, installed tools/packages, data structures, and automation feasibility | `environment_profile`, `tool_compatibility`, `technical_limitations`, `automation_plan` |

---

## 4. Nine Cognitive Processing Layers

1. **Layer 1 — Perception & Context**: Parses request text, files, artifacts, prior turns, and runtime environment; strictly separates `observed` inputs from `inferred` context and explicitly records `missing_inputs`.
2. **Layer 2 — Comprehension**: Extracts explicit objective, implicit and explicit constraints, domain classification, ambiguity score, and testable success criteria.
3. **Layer 3 — Memory & Experience**: Queries Working, Experience, Procedural, Semantic, and Preference memory stores while filtering/flagging unverified assumptions and outdated records.
4. **Layer 4 — Analytical Reasoning**: Performs problem decomposition, causal checks, dependency mapping, uncertainty estimation, and failure-point analysis.
5. **Layer 5 — Multi-Dimensional Evaluation**: Dynamically selects only the dimensions relevant to the task profile (preserving resource efficiency) while keeping **MQ** hard boundary enforcement active across all decisions.
6. **Layer 6 — Decision Engine**: Executes the 9-step protocol:
   1. Desired outcome definition
   2. Mandatory constraint boundary check (vetoes non-compliant options)
   3. Realistic alternative generation
   4. Benefit/cost evaluation
   5. Short-term & long-term consequence modeling
   6. Uncertainty & risk calibration (abstains or asks clarification when evidence is below threshold)
   7. Reversibility assessment
   8. Option selection + `independent` vs `approval_required` classification
   9. Transparent explanation trace
7. **Layer 7 — Execution**: Selects skills & tools, checks `PermissionGate`, runs step sequence, monitors runtime errors, triggers AQ recovery on failure, and verifies post-conditions.
8. **Layer 8 — Reflection & Metacognition**: Evaluates objective satisfaction, reasoning errors, wasted operations, expected-vs-actual outcome delta, retained lessons, and unresolved limitations.
9. **Layer 9 — Learning & Adaptation**: Converts verified multi-run evidence into procedural improvements, semantic knowledge updates, skill refinements, and regression tests — only after passing `LearningEvaluator` thresholds and recording reversible snapshots in `EvolutionLedger`.

---

## 5. Practical Skill Contract (16 Mandatory Fields)

Every `SkillDefinition` in `zero_skills` enforces all 16 structural fields:
1. `name`
2. `purpose`
3. `description_and_activation`
4. `required_knowledge`
5. `required_inputs`
6. `preconditions_and_dependencies`
7. `execution_procedure`
8. `available_tools`
9. `decision_rules`
10. `quality_criteria`
11. `verification_procedure`
12. `common_failure_cases`
13. `recovery_procedures`
14. `learning_mechanisms`
15. `example_tasks`
16. `automated_tests`

Skills exchange typed `SkillInput` / `SkillOutput` payloads through `SkillOrchestrator`, supporting multi-skill collaboration pipelines (e.g., `comprehension -> problem-decomposition -> ui-ux-architecture-design -> code-synthesis-and-qa -> verification`).

---

## 6. Autonomous Skill & Tool Development

### 9-Step Autonomous Skill Creation (`AutonomousSkillCreator`)
1. Detect Capability Gap -> 2. Define Missing Capability -> 3. Research & Plan -> 4. Design 16-Part Specification -> 5. Build Executable Module + `SKILL.md` -> 6. Test Cases & Edge Scenarios -> 7. Evaluate Correctness, Security & Compatibility -> 8. Integrate into Registry (gated by authorization policy) -> 9. Record Experience & Learn.

### 12-Step Controlled Tool Development (`AutonomousToolBuilder`)
1. Identify Missing Functionality -> 2. Verify Existing Tools Insufficient -> 3. Define Requirements & Interface -> 4. Choose Technology -> 5. Design Implementation -> 6. Build in Isolated Staging Workspace -> 7. Generate Unit Tests -> 8. Static Security AST Audit & Reliability Execution -> 9. Validate Outputs -> 10. Document Usage & Limitations -> 11. Request Authorization Before Enabling/Installing -> 12. Commit Version History with Rollback Snapshot.

---

## 7. Permission & Honesty Boundaries

- **Independent Actions**: Read workspace files, analyze code/data, run local unit tests, draft specifications/artifacts in workspace, query local memory, probe installed capabilities.
- **Approval-Required Actions**: Delete files outside staging, send external communications, publish packages/code, execute financial operations, modify security/permissions, install external software, access sensitive credentials/external personal data, or activate newly generated executable tools/skills into global runtime.
- **Documented Runtime Scope**: In standalone mode without an external reasoning runtime connected, `LocalAnalyticalBackend` executes deterministic rule-based, AST, graph, statistical, and constraint-logic procedures. When a custom adapter implementing `CognitiveBackend` is supplied, downstream hooks integrate with the runtime while remaining strictly bounded by `ImmutableCoreRules`, `PermissionGate`, and `DecisionEngine`.
