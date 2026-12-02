# ZERO

A modular cognitive framework for context-aware reasoning, practical skills, and evaluated improvement.

## What is ZERO?

ZERO is a model-independent framework for making AI behaviour more deliberate, consistent, and verifiable. It brings together structured reasoning, context awareness, practical skills, controlled tool use, and learning from evaluated experience. Treating cognitive patterns as an engineering structure does not imply human-level intelligence.

## How it works

```mermaid
flowchart TD
    A[Understand] --> B[Reason]
    B --> C[Decide]
    C --> D[Use a skill or tool]
    D --> E[Verify]
    E --> F[Learn]
    F --> B
```

Each stage has a defined role. Core rules govern every action, and results are evaluated before they become reusable knowledge.

## Cognitive dimensions

ZERO selects only the dimensions relevant to a task to guide analysis and decisions, without scoring personality traits.

| Dimension | Focus |
|:--|:--|
| **IQ** | Logic and analysis |
| **EQ** | Emotional awareness and regulation |
| **SQ** | Social understanding |
| **AQ** | Adaptation and resilience |
| **Creative CQ** | Original thinking and design |
| **Cultural CQ** | Context across cultures |
| **MQ** | Integrity and ethical judgement |
| **PQ** | Curiosity and purposeful learning |
| **DQ** | Digital and technical fluency |

## Practical skills

ZERO relies on focused, reusable skills across research, problem solving, design, programming, debugging, data analysis, planning, communication, testing, and tool creation. Each skill defines when to use it, what inputs it needs, how it runs, how results are checked, and how failures are handled.

## Architecture

| Layer | Responsibility |
|:--|:--|
| `core/` | Invariants and behavioural rules |
| `skills/` | Reusable procedures and capabilities |
| `platforms/` | Runtime-specific integrations |
| `tests/` | Evaluation cases and evidence |
| `harness/` | Validation, governance, and reporting |

Dependencies flow outward. A skill, tool, or platform binding can add capability while leaving every core rule intact.

## Design principles

- Separate facts, inferences, and unknowns, and ground claims in evidence.
- Compare options, constraints, and consequences before taking action.
- Build skills that carry out executable work and produce verifiable outputs.
- Test and verify results before promoting them into reusable procedures.
- Restrict tool use and consequential actions to explicit permission boundaries.
- Keep updates tested, traceable, and reversible so core rules hold.

## Project status

The foundational specification and repository structure are in place. Operational validation is still in progress, and the current pilot has not passed its tested cases.

See [`harness/PILOT.md`](harness/PILOT.md), [`harness/GAPS.md`](harness/GAPS.md), and [`harness/GOVERNANCE.md`](harness/GOVERNANCE.md) for the validation record and governance process.
