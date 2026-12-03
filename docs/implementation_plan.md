<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# Zero-Skills Implementation Plan

> **Architecture Spec:** [cognitive_architecture.md](../cognitive_architecture.md)
> **Test Runner:** `python -m unittest discover -s tests -v` (Python 3.11.9 stdlib `unittest`; `pytest` is not installed in this environment).

## Global Constraints
- Python 3.11+ standard-library-first implementation (no mandatory external runtime dependencies).
- Strict one-way dependency order: `core -> memory -> tools -> dimensions -> skills -> cognitive -> learning -> platform -> evaluation`.
- Zero hardcoded intelligence scores or stubbed test passes.
- All 16 required skill fields validated at registration time.
- Immutable core rules sealed with integrity verification; no self-modification of safety or authorization constraints.
- Every task implemented via TDD (Red -> Green -> Refactor).

## Module Breakdown

1. **Task 1 — Core Layer (`zero_skills/core/`)**
   - `rules.py`: `ImmutableCoreRules` with SHA-256 tamper verification, hard safety/privacy/anti-deception rules.
   - `models.py`: `EpistemicStatus`, `EpistemicClaim`, `PerceptionContext`, `ComprehensionResult`, `DimensionSelection`, `AlternativeOption`, `DecisionResult`, `AttemptRecord`, `ExecutionReport`, `ReflectionReport`, `CognitiveRunResult`.
   - `permissions.py`: `ActionCategory`, `PermissionLevel`, `AuthorizationRequest`, `PermissionGate` enforcing independent vs approval-required boundaries.
   - Tests: `tests/test_core.py`.

2. **Task 2 — Memory & Experience Layer (`zero_skills/memory/`)**
   - `working.py`: `WorkingMemory` (ephemeral scratchpad, TTL/clear, observation log).
   - `stores.py`: SQLite-backed `ExperienceMemory`, `ProceduralMemory`, `SemanticMemory`, `PreferenceMemory` with provenance (`told`, `verified`, `executed`, `hypothesis`, `failed_attempt`, `user_feedback`), confidence, timestamps, contradiction links.
   - `manager.py`: `MemoryManager` unified query API separating verified facts from unverified assumptions.
   - Tests: `tests/test_memory.py`.

3. **Task 3 — Tool & Execution Layer (`zero_skills/tools/`)**
   - `base.py`: `ToolSpec`, `ToolSafetyClass`, `ToolResult`, `BaseTool`.
   - `builtins.py`: `WorkspaceInspectTool`, `SafeMathLogicTool`, `CodeStaticAnalyzerTool`, `StructuredDataTool`, `EnvironmentProbeTool`, `ArtifactWriterTool`, `TestRunnerTool`.
   - `registry.py`: `ToolRegistry` with discovery, safety inspection, version tracking.
   - `execution.py`: `ExecutionEngine` (Layer 7 monitor, loop guard, verification).
   - `lifecycle.py`: `AutonomousToolBuilder` (12-step lifecycle, AST security scanner blocking dangerous calls, staging sandbox, automated tests, authorization gate, rollback).
   - Tests: `tests/test_tools.py`.

4. **Task 4 — Nine Cognitive Dimensions (`zero_skills/dimensions/`)**
   - `base.py`: `DimensionName`, `DimensionReport`, `CognitiveDimension`, `DimensionRouter` (selective activation).
   - `intellectual.py` (`IQ`), `emotional.py` (`EQ`), `social.py` (`SQ`), `adversity.py` (`AQ`), `creative.py` (`Creative-CQ`), `cultural.py` (`Cultural-CQ`), `moral.py` (`MQ`), `passion.py` (`PQ`), `digital.py` (`DQ`).
   - Tests: `tests/test_dimensions.py`.

5. **Task 5 — Practical Skill Engine (`zero_skills/skills/`)**
   - `schema.py`: `SkillDefinition` enforcing all 16 fields, `SkillInput`, `SkillOutput`, `BaseSkill`.
   - `builtins/`: Operational skills across Analytical, Creative, Technical, Communication, Operational families.
   - `registry.py`: `SkillRegistry` with schema validation and gap matching.
   - `orchestrator.py`: `SkillOrchestrator` for multi-skill DAG collaboration.
   - `creator.py`: `AutonomousSkillCreator` implementing the 9-step creation & validation workflow.
   - Tests: `tests/test_skills.py`.

6. **Task 6 — Cognitive Processing Engine (`zero_skills/cognitive/`)**
   - `perception.py`: Layer 1 (Perception & Context) + Layer 2 (Comprehension).
   - `reasoning.py`: Layer 4 (Analytical Reasoning) + Layer 5 (Dynamic Multi-Dimensional Evaluation).
   - `decision.py`: Layer 6 (9-step Decision Engine with calibration & hard vetoes).
   - `metacognition.py`: Layer 8 (Reflection & Metacognition).
   - `engine.py`: `CognitiveEngine` orchestrating Layers 1–9.
   - Tests: `tests/test_cognitive_engine.py`.

7. **Task 7 — Learning & Evolution Engine (`zero_skills/learning/`)**
   - `evaluator.py`: Multi-trial evidence evaluator & A/B regression tester.
   - `maintenance.py`: Knowledge contradiction, duplication & staleness maintenance.
   - `evolution.py`: Layer 9 `EvolutionManager` with versioned ledger, rollback, and core-rule immutability guard.
   - Tests: `tests/test_learning.py`.

8. **Task 8 — Platform Bindings (`zero_skills/platform/`)**
   - `skill_bridge.py`: Export/import Zero-Skills modules to/from `.zero/skills/<name>/SKILL.md`.
   - `runtime_adapter.py`: `CognitiveBackend` protocol + deterministic `LocalAnalyticalBackend`.
   - Tests: `tests/test_learning_and_eval.py`.

9. **Task 9 — Evaluation Suite, CLI, Examples, Compatibility & Docs**
   - `zero_skills/evaluation/`: `metrics.py` (11 metrics), `scenarios.py` (17 scenarios), `runner.py`.
   - `zero_skills/cli.py`, `examples/`, compatibility wrappers (`__init__.py`, `core_decision_engine.py`, `memory.py`), `README.md`.
   - Tests: `tests/test_evaluation.py`.
