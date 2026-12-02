# Zero-Skills

**Zero-Skills** is a modular, Python 3.11+ layered cognitive architecture and autonomous skill/tool development system organized into four integrated subsystems:

1. **Cognitive Engine** (`zero_skills/cognitive/`, `zero_skills/dimensions/`, `zero_skills/core/`) — Implements Layers 1–8 (Perception, Comprehension, Analytical Reasoning, Dynamic Multi-Dimensional Selection across IQ/EQ/SQ/AQ/Creative-CQ/Cultural-CQ/MQ/PQ/DQ, 9-Step Constrained Decision Engine, and Reflection/Metacognition) governed by tamper-evident `ImmutableCoreRules` and `PermissionGate`.
2. **Practical Skill Engine** (`zero_skills/skills/`) — Enforces a 16-part operational skill contract (`SkillDefinition`), supplies modular built-in skills across analytical, creative, technical, communication, and operational domains, orchestrates multi-skill pipelines (`SkillOrchestrator`), and builds/tests/stages new skills via a 9-step `AutonomousSkillCreator`.
3. **Tool & Execution Engine** (`zero_skills/tools/`) — Provides safe built-in tools (`WorkspaceInspectTool`, `SafeMathLogicTool`, `CodeStaticAnalyzerTool`, `StructuredDataTool`, `EnvironmentProbeTool`, `ArtifactWriterTool`, `TestRunnerTool`), loop-guarded `ExecutionEngine`, and a 12-step `AutonomousToolBuilder` with AST static security auditing, isolated staging, unit-test verification, approval gating, and rollback.
4. **Learning & Evolution Engine** (`zero_skills/learning/`, `zero_skills/memory/`) — Combines SQLite-backed provenance-tagged stores (`WorkingMemory`, `ExperienceMemory`, `ProceduralMemory`, `SemanticMemory`, `PreferenceMemory`) with multi-trial statistical reliability checks, contradiction maintenance, A/B regression gating, and reversible versioned evolution (`EvolutionManager`).

See [cognitive_architecture.md](cognitive_architecture.md) for the complete specification.

## Quickstart

Run the full test suite (Python 3.11+ standard library `unittest`):

```powershell
python -m unittest discover -s tests -v
```

Run the end-to-end demonstration workflows:

```powershell
python examples/demo_cognitive_workflows.py
```

Run the CLI:

```powershell
python -m zero_skills run "Design a modern observability dashboard for an application"
python -m zero_skills skills
python -m zero_skills eval
python -m zero_skills export-skills
```

## Integrating with Antigravity / External Agents

- **Workspace Skills**: Running `python -m zero_skills export-skills` exports every modular skill into `.agents/skills/<skill-name>/SKILL.md` (with `references/spec_16.json`), matching the standard `agentskills.io` format scanned by Antigravity.
- **External LLM Adapter**: Implement `zero_skills.platform.CognitiveBackend` to connect an external LLM provider for open-ended semantic generation while preserving all hard safety boundaries, permission gates, AST audits, and calibrated abstention rules in `CognitiveEngine`.

## Documented Limitations

- In standalone mode without an external LLM adapter attached (`LocalAnalyticalBackend`), language understanding, creative synthesis, and skill/tool authoring rely on deterministic rule-based, AST, graph, and constraint-logic procedures rather than open-ended generative LLM inference.
- Capabilities requiring external credentials, remote APIs, or privileged system operations pause at `PermissionGate` (`approval_required`) or report missing preconditions honestly rather than simulating success.
