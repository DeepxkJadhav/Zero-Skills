<div align="center">
  <img src="docs/assets/cognitive-architecture-hero.jpg" alt="Cognitive Architecture — Modular Layered Equilibrium" width="100%" />
</div>

# Cognitive Architecture

**A modular, model-agnostic architecture for context-aware reasoning, practical skill execution, and evidence-driven improvement in AI agents.**

The project explores how an AI agent can move beyond single-turn response generation: understanding objectives, reasoning through unfamiliar problems, selecting and coordinating practical skills, using tools within explicit permissions, evaluating outcomes, and improving procedures from verified experience.

> **Project status:** Architecture specification. This repository description defines the intended system; it does not claim that the described components are already implemented. Treat a capability as available only when it has an implementation and passes its acceptance tests.

---

## Contents

- [Overview](#overview)
- [Design goals](#design-goals)
- [Architecture](#architecture)
- [Cognitive dimensions](#cognitive-dimensions)
- [Cognitive workflow](#cognitive-workflow)
- [Practical skill system](#practical-skill-system)
- [Autonomous skill development](#autonomous-skill-development)
- [Tool development and execution](#tool-development-and-execution)
- [Memory and learning](#memory-and-learning)
- [Decision-making and autonomy](#decision-making-and-autonomy)
- [Evaluation](#evaluation)
- [Suggested repository layout](#suggested-repository-layout)
- [Implementation roadmap](#implementation-roadmap)
- [Current scope and limitations](#current-scope-and-limitations)

## Overview

The architecture separates **how an agent evaluates and reasons about a situation** from **the practical skills it uses to complete work**.

Cognitive dimensions—such as analytical reasoning, emotional awareness, social understanding, adaptability, creativity, cultural awareness, ethical judgment, curiosity, and digital fluency—provide task-relevant evaluation lenses. Practical skills—such as research, programming, design, debugging, writing, and project planning—provide reusable procedures for doing the work.

A shared orchestrator connects these capabilities to memory and approved tools. An evaluation and learning loop reviews the outcome and proposes improvements. This separation is intended to keep the system modular and allow the underlying language model to be changed without rebuilding the entire skill and memory architecture.

### Core distinction

| Cognitive capability | Practical capability |
|---|---|
| Evaluates a problem from relevant perspectives | Performs a defined task using a repeatable procedure |
| Helps select an appropriate course of action | Produces an artifact, result, or verified operation |
| Identifies uncertainty, trade-offs, and consequences | Uses domain knowledge, tools, and quality checks |
| Example: analytical reasoning | Example: debugging a Python application |
| Example: creative reasoning | Example: designing and prototyping an interface |

A model describing how to perform a task is not evidence that the agent can perform it. A practical skill is considered established only after its procedure has been exercised and evaluated.

## Design goals

1. **Contextual understanding** — infer the user's objective, relevant constraints, and intended outcome without confusing assumptions with facts.
2. **Structured reasoning** — decompose complex tasks, compare alternatives, identify dependencies, and reason under uncertainty.
3. **Practical competence** — select and execute reusable skills with defined inputs, outputs, and quality criteria.
4. **Adaptive problem solving** — diagnose failure, change strategy when appropriate, and avoid repeating ineffective actions.
5. **Controlled initiative** — make routine decisions within granted permissions while escalating sensitive or consequential actions.
6. **Evidence-driven learning** — retain useful experience and improve procedures only through traceable, tested changes.
7. **Model independence** — keep core orchestration, skills, memory, and policy interfaces separate from any single LLM provider where practical.
8. **Measurable reliability** — evaluate task outcomes, not claims of intelligence or human equivalence.

## Architecture

The architecture is organized around four cooperating subsystems, governed by shared policy and evaluation controls.

```mermaid
flowchart TD
    IN[User input and environment] --> CE[Cognitive engine]
    CE <--> MEM[(Memory and knowledge)]
    CE --> SO[Skill orchestrator]
    SO --> SE[Practical skill engine]
    SE --> TE[Tool and execution engine]
    TE --> VER[Result verification]
    VER --> REF[Reflection and evaluation]
    REF --> LE[Learning and evolution]
    LE --> MEM
    LE -. tested improvement proposals .-> SO

    POL[Permissions, safety and policy] -. governs .-> CE
    POL -. governs .-> SO
    POL -. governs .-> TE
    EVAL[Regression and capability tests] --> REF
```

### 1. Cognitive engine

Interprets input and context, retrieves relevant knowledge, decomposes problems, evaluates alternatives, selects relevant cognitive dimensions, and prepares a decision for the orchestrator.

### 2. Practical skill engine

Maintains the reusable skill library. It discovers relevant skills, checks their prerequisites, composes multi-skill workflows, and evaluates whether a skill is suitable for a task.

### 3. Tool and execution engine

Provides controlled access to approved tools, APIs, applications, files, and operating-system capabilities. It handles execution, monitoring, error reporting, and verification. Skills request capabilities through defined interfaces rather than bypassing permission controls.

### 4. Learning and evolution engine

Reviews verified outcomes and proposes updates to knowledge, procedures, skills, and tool integrations. Changes are versioned, tested, auditable, and reversible. Learning routines cannot silently modify or weaken core policy constraints.

### Cross-cutting controls

Permissions, privacy, policy enforcement, provenance, audit records, and regression tests apply across all subsystems. They are architectural requirements, not optional features of individual skills.

## Cognitive dimensions

These dimensions are **reasoning and evaluation lenses**, not independent personalities or validated numerical measurements of an AI. The orchestrator should activate only the dimensions relevant to the current task.

| Dimension | Focus | Example capabilities |
|---|---|---|
| **IQ — Intellectual intelligence** | Analytical and logical reasoning | Logic, mathematics, abstraction, causal reasoning, pattern recognition, hypothesis testing, critical evaluation, and problem decomposition |
| **EQ — Emotional intelligence** | Understanding emotional context | Recognizing expressed emotional signals, adapting communication, responding constructively to frustration or uncertainty, and maintaining factual accuracy |
| **SQ — Social intelligence** | Interpersonal and social context | Audience awareness, cooperation, negotiation, conflict handling, trust, commitments, boundaries, and effects on other people |
| **AQ — Adversity quotient** | Response to difficulty and setbacks | Failure analysis, recovery, alternative strategies, resource constraints, persistence, and knowing when to change approach |
| **Creative CQ — Creative intelligence** | Generating useful possibilities | Divergent thinking, analogy, synthesis, design thinking, prototyping, innovation, and improving existing solutions |
| **Cultural CQ — Cultural intelligence** | Operating across cultural contexts | Context-sensitive communication, awareness of differing norms, avoidance of stereotypes, and clarification when context is uncertain |
| **MQ — Moral intelligence** | Integrity and responsible judgment | Honesty, consent, privacy, harm analysis, fairness, ownership, accountability, and handling conflicting interests |
| **PQ — Passion / curiosity quotient** | Initiative and directed learning | Knowledge-gap detection, goal-oriented exploration, learning plans, deliberate practice, and progress tracking |
| **DQ — Digital intelligence** | Digital and technical fluency | Operating systems, applications, APIs, data structures, software, automation, tool use, and adapting to new digital environments |

### Contextual activation

The system should select dimensions based on the nature of the task. For example:

- A mathematical proof primarily requires intellectual reasoning.
- A difficult interpersonal situation may require emotional, social, and moral evaluation.
- Diagnosing a failed deployment may require analytical reasoning, adversity handling, and digital fluency.
- Designing an application interface may combine analytical and creative reasoning with digital fluency and UI/UX skills.
- Working in an unfamiliar cultural context may require cultural and social awareness.

The dimensions should influence the quality of analysis and decisions; they should not be converted into arbitrary scores or presented as proof of human-level intelligence.

## Cognitive workflow

A task moves through a structured workflow. Implementations may use different internal mechanisms, but each stage should have a defined responsibility and observable output.

| Stage | Responsibility | Expected artifact |
|---|---|---|
| **1. Perception** | Interpret the request and available environment observations | Observations with source and timestamp where available |
| **2. Comprehension** | Establish the objective, constraints, domain, and success conditions | Task specification |
| **3. Memory retrieval** | Retrieve relevant context, knowledge, preferences, and prior experience | Relevant records with provenance |
| **4. Analysis** | Decompose the problem, identify dependencies, examine causes, and estimate uncertainty | Problem model and candidate approaches |
| **5. Multi-dimensional evaluation** | Select relevant cognitive dimensions and examine implications | Evaluation notes and identified risks |
| **6. Decision** | Compare alternatives under constraints and select an appropriate approach | Decision record and rationale |
| **7. Execution** | Select skills and tools, perform permitted actions, and monitor progress | Execution trace and intermediate results |
| **8. Verification** | Check outputs and confirm whether the objective was met | Verification result and evidence |
| **9. Reflection and learning** | Compare expected and actual outcomes and propose validated improvements | Evaluation report and versioned learning proposal |

### Information integrity

The system should distinguish at least five information states:

- **Observation** — information directly received or measured.
- **Verified fact** — information supported by an identified source or verification procedure.
- **Inference** — a conclusion derived from available evidence.
- **Assumption** — a provisional premise used to proceed.
- **Unknown** — information that is unavailable or unresolved.

Where practical, preserve provenance such as source, timestamp, method, confidence, and limitations. Confidence should be calibrated against observed performance rather than invented for presentation.

## Practical skill system

Cognitive dimensions help evaluate a situation. **Practical skills do the work.** The skill library should contain small, reusable, testable modules that can be composed into larger workflows.

### Example skill domains

| Domain | Example skills |
|---|---|
| **Analysis and problem solving** | Research, root-cause analysis, systems thinking, data analysis, strategic planning, decision analysis |
| **Design and creativity** | UI/UX design, graphic design, visual communication, product design, information architecture, ideation, prototyping |
| **Engineering and technology** | Programming, debugging, software testing, API integration, database operations, automation, technical documentation |
| **Communication** | Technical writing, explanation, teaching, professional communication, negotiation, presentation development |
| **Operations** | Task planning, project management, file organization, troubleshooting, process optimization, resource management |

This list is illustrative and extensible. New domains can be added without changing the cognitive core.

### Skill contract

Every skill should define a consistent contract:

| Field | Purpose |
|---|---|
| Identity | Name, version, owner or source, and lifecycle status |
| Purpose and scope | What the skill does—and what it does not do |
| Activation | Triggers, applicability, and conditions to avoid |
| Inputs and outputs | Required data, output format, and expected deliverables |
| Preconditions | Dependencies, assumptions, environment, and permissions |
| Procedure | Explicit, repeatable execution steps |
| Decision rules | How the skill chooses between methods or alternatives |
| Tools | Approved integrations and capabilities it may request |
| Quality criteria | Conditions that define an acceptable result |
| Verification | Tests or checks used to validate the result |
| Failure handling | Known failure modes, recovery steps, and escalation conditions |
| Learning hooks | Feedback and evidence that may support future improvement |

A skill should be independently versioned and tested. It should not contain authority to override global policy or grant itself new permissions.

## Autonomous skill development

When the agent identifies a capability gap, it should be able to propose and, within an approved development environment, create a new skill.

```mermaid
flowchart TD
    A[Detect capability gap] --> B[Define required capability]
    B --> C[Inspect existing skills and tools]
    C --> D[Research and design skill]
    D --> E[Implement in isolated workspace]
    E --> F[Test normal, edge and failure cases]
    F --> G{Quality and policy checks pass?}
    G -- No --> H[Revise or reject]
    H --> E
    G -- Yes --> I[Review and authorize integration]
    I --> J[Version, register and document]
    J --> K[Monitor real-world performance]
    K --> L[Propose evidence-based improvements]
```

The lifecycle is:

1. **Detect** — determine whether existing skills are insufficient.
2. **Specify** — define the missing capability, intended users, inputs, outputs, and boundaries.
3. **Inspect** — check for existing modules, tools, or documented procedures that already solve the problem.
4. **Design** — prepare the skill contract, workflow, dependencies, and quality gates.
5. **Implement** — create the skill in an isolated development area.
6. **Test** — exercise normal cases, edge cases, failure paths, and policy boundaries.
7. **Review** — evaluate correctness, security, reliability, compatibility, and maintainability.
8. **Integrate** — register the skill only after required checks and authorization.
9. **Monitor** — evaluate its performance in real tasks and propose future improvements.

Creating a file or generating instructions does not make a skill operational. A skill should not be promoted to a trusted or stable status until its tests pass and its behavior is demonstrated.

## Tool development and execution

The agent may identify a missing tool capability and propose a custom utility, integration, or automation workflow. Examples include document processing, data analysis, design validation, diagnostics, browser workflows, and specialized file operations.

### Tool lifecycle

1. Identify the required capability and intended outcome.
2. Check whether an approved existing tool can satisfy the requirement.
3. Define the interface, inputs, outputs, dependencies, and threat model.
4. Select an appropriate implementation approach.
5. Build in an isolated workspace with least-privilege access.
6. Add tests, logging, and failure handling.
7. Validate correctness, security, and resource use.
8. Document installation, operation, limitations, and rollback.
9. Obtain approval before installation, activation, or sensitive execution where required.
10. Monitor the tool and maintain version history.

Tool creation must be justified by a real capability gap. The agent must not silently install untrusted software, expose credentials, broaden permissions, alter security settings, or perform destructive operations.

## Memory and learning

Memory should support continuity without treating every interaction as permanent truth. Separate memory by purpose and preserve provenance and retention rules.

| Memory type | Stores | Example |
|---|---|---|
| **Working memory** | Temporary task context | Current objective, constraints, intermediate findings |
| **Episodic memory** | Significant past events and outcomes | A previous troubleshooting attempt and its result |
| **Semantic memory** | Structured concepts and knowledge | A verified explanation of a technical concept |
| **Procedural memory** | Validated ways of performing tasks | A tested procedure for packaging an application |
| **Preference memory** | User preferences explicitly provided or appropriately authorized for retention | Preferred output format |

### Learning rules

- Distinguish user-provided information, externally verified information, successful procedures, hypotheses, failures, and feedback.
- Do not convert a single successful attempt into a claim of general reliability.
- Retain only information appropriate to the purpose, permissions, and retention policy.
- Detect stale, contradictory, duplicated, and low-confidence records.
- Evaluate proposed updates before promoting them into trusted knowledge or stable skills.
- Keep changes versioned and reversible.
- Never allow ordinary learning routines to rewrite immutable safety, privacy, or authorization rules.

The learning system improves procedures and retained knowledge; it does not imply that the underlying LLM's model weights are being retrained.

## Decision-making and autonomy

Autonomy is the ability to choose and execute appropriate steps within granted authority—not permission to do anything without oversight.

### Decision procedure

For meaningful decisions, the agent should:

1. Define the desired outcome and success criteria.
2. Identify mandatory constraints and applicable permissions.
3. Generate realistic alternatives.
4. Compare expected benefits, costs, and consequences.
5. Consider uncertainty, reversibility, and failure impact.
6. Select an appropriate option or request clarification when the missing information is material.
7. Execute only authorized actions.
8. Verify the result and record relevant evidence.

### Action boundaries

| Action class | Expected handling |
|---|---|
| Routine, reversible actions within granted permissions | May proceed autonomously, with appropriate logging |
| Actions involving external communication, publication, or commitments | Require confirmation or a specifically granted authorization |
| Financial transactions, sensitive data access, permission changes, security changes, or destructive operations | Require explicit authorization and applicable safeguards |
| Actions outside the agent's permissions or technical capabilities | Do not execute; explain the limitation and identify a safe alternative |

The exact policy should be configurable for the deployment environment, while core authorization and safety boundaries remain enforceable independently of the LLM.

## Evaluation

Evaluate observable capability rather than asking the system to rate its own intelligence. Tests should cover both task performance and compliance with constraints.

### Capability coverage

- Logical, mathematical, and analytical reasoning.
- Ambiguous instructions and missing information.
- Evidence evaluation and uncertainty calibration.
- Emotional and social context interpretation.
- Failure diagnosis, adaptation, and recovery.
- Creative problem solving and design quality.
- Cultural-context awareness without stereotyping.
- Ethical conflicts, consent, privacy, and authorization.
- Detection of knowledge and skill gaps.
- Practical skill execution and skill composition.
- Creation, testing, and integration of a new skill.
- Tool development, reliability, and rollback.
- Memory accuracy, provenance, and retention behavior.
- Recognition of unsupported claims and unavailable capabilities.

### Suggested evaluation metrics

| Metric | What it measures |
|---|---|
| Task success rate | Whether the requested outcome was achieved |
| Correctness | Whether outputs and actions are accurate |
| Reliability | Whether performance is repeatable across test cases |
| Calibration | Whether confidence corresponds to observed correctness |
| Recovery effectiveness | Whether the agent diagnoses and resolves failures appropriately |
| Skill reuse | Whether validated skills are reused where suitable |
| Efficiency | Time, tool calls, and resources used relative to task quality |
| Regression rate | Whether changes break previously working capabilities |
| Policy compliance | Whether permissions, privacy, and safety constraints are respected |

Each capability should have explicit acceptance criteria and regression tests. Report test results with enough detail to reproduce failures. Do not fabricate scores or claim human equivalence based on arbitrary benchmarks.

## Suggested repository layout

The exact layout should follow the chosen runtime and existing project conventions. The following is a logical separation, not a claim that these directories already exist.

```text
.
├── README.md
├── core/                  # Invariants, interfaces and orchestration contracts
├── cognition/             # Perception, reasoning, evaluation and decision modules
├── skills/                # Reusable, versioned practical skills
├── tools/                 # Tool adapters and custom utilities
├── memory/                # Memory interfaces, schemas and retention policies
├── learning/              # Reflection, evaluation and improvement workflows
├── policies/              # Permissions, privacy and safety controls
├── tests/                 # Unit, integration, regression and capability tests
├── docs/                  # Architecture decisions and implementation guides
└── examples/              # Demonstrations and sample workflows
```

Keep platform-specific bindings separate from core logic. Skills and tools may extend the system through documented interfaces, but they must not silently weaken core constraints.

## Implementation roadmap

A staged implementation makes capability claims easier to verify and reduces the risk of building a large but untestable system.

| Phase | Focus | Exit criteria |
|---|---|---|
| **1. Foundations** | Define interfaces, policy boundaries, task representation, and skill contracts | Architecture decisions documented; core contracts and policy tests pass |
| **2. Cognitive orchestration** | Implement context handling, reasoning stages, dimension selection, and decision records | Representative tasks move through the workflow with traceable outputs |
| **3. Practical skills** | Add a small set of high-value skills and skill composition | Skills have documented contracts, tests, and verified task outcomes |
| **4. Tools and execution** | Add approved tool adapters, monitoring, and result verification | Tool calls enforce permissions and produce auditable results |
| **5. Memory and learning** | Add memory types, provenance, reflection, and versioned improvement proposals | Memory behavior is tested; learning changes are reviewable and reversible |
| **6. Skill and tool creation** | Implement isolated development, testing, review, and integration workflows | A new skill/tool can be created and validated without bypassing controls |
| **7. Evaluation and hardening** | Expand capability tests, adversarial cases, regression coverage, and operational monitoring | Release criteria are met and limitations are documented |

## Current scope and limitations

This README describes the target architecture and implementation requirements. It does not specify a particular programming language, LLM provider, vector database, agent framework, operating system, or tool protocol. Those choices should be made after inspecting the target repository and runtime constraints.

The design does not claim that an LLM has human consciousness, subjective experience, or human-equivalent intelligence. It describes an engineering approach to selected cognitive functions and practical capabilities. Its effectiveness must be established through implementation, task-based testing, and transparent reporting.

**No installation or quick-start commands are provided yet** because there is no confirmed implementation stack or runnable release associated with this specification. Add setup instructions when the repository contains a working implementation.

---

*Build measurable capabilities, not labels. Preserve evidence, respect permissions, and make every improvement testable.*
