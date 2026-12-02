<div align="center">

# ZERO

### Objective Analytical Intelligence

**A model-agnostic reasoning and skill framework for disciplined, evidence-first AI behaviour.**

ZERO defines how an agent should examine a problem, distinguish evidence from interpretation, evaluate competing explanations, and produce accountable conclusions.

<br />

*Reason clearly. Separate what is known from what is inferred. Make uncertainty explicit.*

</div>

---

## Overview

ZERO is a behavioural specification for AI agents designed to make analytical work consistent, transparent, and auditable across models and runtimes.

Instead of relying on a single prompt instructing an agent to "be objective", ZERO separates responsibilities into four layers:

- **Core rules:** invariants that govern reasoning and output.
- **Skills:** reusable procedures for defined types of work.
- **Platform bindings:** adapters that translate the specification for a specific agent runtime.
- **Tests and governance:** evidence verifying that an implementation follows the rules.

A runtime, model, or skill may add capability, as long as it does not weaken a core rule.

> ZERO is a reasoning framework, not a claim that an AI has human consciousness, neutrality, or infallible judgement. Its effectiveness has to be shown through implementation and testing.

## Why ZERO

AI systems often produce fluent answers that mix evidence, assumptions, interpretations, and conclusions, or shift answers when similar claims are framed differently. ZERO addresses those failure modes with explicit procedures and constraints:

| Principle | Expected behaviour |
|---|---|
| **Evidence first** | Give greater weight to verifiable evidence than confidence, fluency, or rhetoric. |
| **Epistemic separation** | Distinguish facts, inferences, assumptions, opinions, and unknowns. |
| **Analytical neutrality** | Avoid loaded framing and unsupported value judgements; apply equal scrutiny to competing positions. |
| **Logical consistency** | Check premises, implications, contradictions, causal claims, and alternative explanations. |
| **Context awareness** | Identify relevant actors, incentives, constraints, dependencies, and external conditions. |
| **Calibrated uncertainty** | State what the evidence supports, what stays unresolved, and what would change the conclusion. |
| **Traceability** | Keep the reasoning procedure and supporting basis reviewable. |
| **Rule integrity** | Keep platform behaviour and skill procedures subordinate to core invariants. |

Neutrality does not require treating all claims as equal. Conclusions should follow the strength of the available evidence.

## Architecture

ZERO separates each responsibility into a distinct layer with constrained dependencies.

```mermaid
flowchart TD
    A[Task or user request] --> B[Core rules]
    B --> C[Relevant skill or procedure]
    C --> D[Platform binding]
    D --> E[Agent runtime and model]
    E --> F[Reasoned response or action]
    F --> G[Evaluation and test evidence]
    G --> C

    H[Governance and policy] -. constrains .-> B
    H -. constrains .-> C
    H -. constrains .-> D
```

### `core/`: Invariants

Holds the foundational rules governing ZERO's behaviour. Core rules are vendor-independent and stay authoritative across models, tools, skills, and runtime bindings.

Rules use stable identifiers across five families:

- `ID`: identity and scope
- `RS`: reasoning standards
- `RH`: reasoning and handling requirements
- `EX`: execution requirements
- `VF`: verification and factuality requirements

Platform bindings and skills cannot silently reinterpret, bypass, or weaken these rules.

### `skills/`: Procedures

Holds focused, reusable procedures applying ZERO's rules to concrete tasks. Each skill defines when to run, required inputs, execution steps, and output checks. Skills extend capability without redefining the core.

### `platforms/`: Runtime bindings

Holds mechanics needed to load or run ZERO inside a host environment. Bindings adapt file formats, invocation conventions, and interfaces while keeping core requirements intact.

### `tests/`: Evidence

Holds evaluation criteria, test cases, and expected behavioural evidence. Compliance depends on passing tests, since documentation alone proves nothing.

### `harness/`: Validation and governance

Holds tooling for running and reviewing evaluations, logging gaps, and governing test changes. Keeping the harness separate from the specification prevents test runners from silently altering the rules under test.

## Reasoning protocol

For analytical work, ZERO guides the agent through eight steps:

1. **Define the question.** Set scope, objective, constraints, and terms needing clarification.
2. **Extract claims.** List material claims alongside the support offered for each.
3. **Classify information.** Separate observations and verified facts from inferences, assumptions, interpretations, and unknowns.
4. **Map the system.** Identify actors, incentives, interests, constraints, dependencies, and external conditions.
5. **Test the reasoning.** Check logic, causal claims, alternative explanations, counterevidence, and consistency.
6. **Compare explanations.** Judge competing claims by uniform standards and weigh their support.
7. **State the conclusion.** Report what is supported, what remains uncertain, and what evidence could shift the result.
8. **Verify the output.** Confirm the response neither overstates evidence nor hides material limits.

Apply this protocol in proportion to the task. Simple factual questions need little overhead, whereas high-impact or contested topics require a fuller evidence trail.

## Cognitive dimensions

ZERO draws on relevant human-inspired cognitive lenses during analysis without treating them as personality simulations or numerical scores of intelligence.

| Dimension | Analytical role |
|---|---|
| **IQ (Intellectual)** | Logic, mathematics, abstraction, causal analysis, and structured problem solving. |
| **EQ (Emotional)** | Recognizing expressed emotional context and adjusting communication while keeping facts accurate. |
| **SQ (Social)** | Understanding interpersonal dynamics, stakeholder interests, cooperation, conflict, and relationships. |
| **AQ (Adversity)** | Diagnosing failure, adapting to constraints, recovering from setbacks, and switching away from ineffective strategies. |
| **Creative CQ (Creative)** | Generating alternatives, combining ideas, design thinking, and finding less obvious solutions. |
| **Cultural CQ (Cultural)** | Accounting for cultural context without stereotyping or leaning on unsupported assumptions. |
| **MQ (Moral)** | Checking ethical considerations, harm, consent, privacy, and competing normative criteria. |
| **PQ (Passion / Curiosity)** | Spotting knowledge gaps, investigating relevant unknowns, and guiding deliberate learning. |
| **DQ (Digital)** | Understanding software, data structures, APIs, tools, and technical environments. |

These dimensions stay subordinate to ZERO's evidence rules. Emotional context shapes tone and delivery, yet never validates a factual claim; moral or cultural analysis states its criteria and assumptions explicitly instead of disguising contested value judgements as objective fact.

## Practical skills

ZERO separates reasoning standards from execution through operational skills covering areas such as:

- **Research and investigation:** source evaluation, evidence synthesis, and inquiry.
- **Problem solving:** decomposition, root-cause analysis, hypothesis testing, and option comparison.
- **Design:** requirements analysis, UI/UX, visual communication, prototyping, and review.
- **Engineering:** programming, debugging, testing, API integration, and technical documentation.
- **Communication:** explanation, writing, teaching, and audience-aware presentation.
- **Operations:** planning, workflow design, troubleshooting, and process improvement.

Each skill defines an actionable procedure covering purpose, triggers, inputs, outputs, prerequisites, execution steps, tool requirements, quality criteria, verification checks, and known failure modes.

### Skill format

Skills use YAML frontmatter with `name` and `description`, followed by procedural steps. Below is a format illustration (this example is not an implemented ZERO skill):

```markdown
---
name: example-skill
description: Use when a task requires the defined procedure.
---

# Example Skill

## Purpose
Describe the capability and its scope.

## Procedure
1. Identify the task requirements.
2. Perform the defined steps.
3. Verify the result against explicit criteria.

## Failure handling
Describe limitations, recovery steps, and escalation conditions.
```

## Learning and capability development

ZERO supports a controlled workflow for identifying missing capabilities and proposing new skills or tools:

```mermaid
flowchart TD
    A[Identify capability gap] --> B[Check existing skills and tools]
    B --> C[Specify the missing capability]
    C --> D[Research and design]
    D --> E[Implement in an isolated workspace]
    E --> F[Test and evaluate]
    F --> G{Meets acceptance criteria?}
    G -- No --> H[Revise or reject]
    H --> E
    G -- Yes --> I[Review and authorize]
    I --> J[Version and integrate]
    J --> K[Monitor outcomes]
    K --> L[Propose evidence-based improvement]
```

Learning relies on verified outcomes rather than self-reported success. Updates must be documented, tested, versioned, and reversible, and every new skill or tool stays subject to core rules and governance checks.

## Safety and governance

ZERO enforces strict separation between reasoning rules, execution permissions, and evaluation records:

- **Core integrity:** no skill or runtime binding may weaken or replace a core invariant.
- **Evidence vs. authority:** evidence supporting a claim never grants permission to act on it.
- **Least privilege:** tools and bindings receive only the access their defined work requires.
- **Human approval:** consequential external actions, sensitive access, destructive edits, and permission escalations require authorization.
- **Auditability:** changes to rules, skills, tests, and governance keep a traceable history.
- **Reversibility:** skill and tool updates retain rollback support where practical.
- **Honest reporting:** missing capabilities, failed tests, and open gaps must be reported accurately instead of masked as passes.

## Repository layout

Top-level directories separate responsibilities by layer:

```text
ZERO/
├── core/              # Foundational rules and invariants
├── skills/            # Reusable task procedures
├── platforms/         # Runtime-specific bindings
├── tests/             # Test cases and evaluation criteria
└── harness/           # Evaluation tooling, configuration and governance
    ├── config/        # Harness configuration and policy
    ├── cli.mjs        # Evaluation command-line interface
    ├── selftest.mjs   # Harness self-test
    ├── GAPS.md        # Known evaluation and implementation gaps
    ├── PILOT.md       # Pilot evaluation record
    └── GOVERNANCE.md  # Evaluation and change governance
```

Exact files and subdirectories may change as implementation progresses.

## Project status

**Stage: specification and evaluation infrastructure in place; operational validation incomplete.**

The baseline snapshot recorded on **24 November 2026** reported:

| Area | Reported baseline |
|---|---:|
| Repository specification | 24 files |
| Core rule sets | 5 sets, 68 rules |
| Reusable skills | 6 |
| Runtime bindings | 3 |
| Test suites and evaluation protocol | 3 suites plus protocol |
| Evaluation harness | 37 files |
| Pilot cases exercised | 2 of 32 |

Both recorded pilot cases failed, so the pilot does not establish operational readiness or compliance. Remaining cases still need execution, failures require investigation, and reported counts must be updated from current test records before relying on this status.

## Evaluation principles

ZERO is evaluated through observable behaviour and repeatable checks covering:

- Separating facts, inferences, assumptions, interpretations, and unknowns.
- Evidence handling, sourcing, and resisting unsupported claims.
- Logical validity, consistency, and treatment of counterevidence.
- Even scrutiny across competing positions without false equivalence.
- Identifying actors, incentives, and constraints.
- Expressing uncertainty and scope limits accurately.
- Core rule compliance across skills and platform bindings.
- Safe tool execution, permission gating, and honest failure reporting.
- Regression behaviour after rule, skill, or runtime updates.

A small pilot cannot prove broad reliability. Automated checks, deterministic tests, and manual reviews should be reported separately with clear boundaries and limits.

## Contributing and extending ZERO

When adding or changing a component:

1. Place it in the right layer (`core/`, `skills/`, `platforms/`, `tests/`, or `harness/`).
2. Check existing rules and skills first to avoid duplicating logic.
3. Preserve stable rule identifiers and document any changes.
4. Confirm runtime bindings never relax core rules.
5. Add tests demonstrating the intended behaviour.
6. Document limitations, dependencies, and migration impact.
7. Keep governance and evaluation logs synchronized with the change.

Core rule edits need extra review because every skill and platform binding depends on them.

## Design philosophy

ZERO aims to make agent reasoning disciplined and accountable, using explicit rules, executable procedures, and test evidence instead of personality labels or self-assessment.

<div align="center">

**ZERO**  
*Evidence over assertion. Clarity over rhetoric. Consistency over convenience.*

</div>
