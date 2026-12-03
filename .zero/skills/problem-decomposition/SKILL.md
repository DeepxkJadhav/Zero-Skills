---
name: problem-decomposition
description: "Analytical decomposition skill. Activate when tasks have multiple stages, constraints, or dependencies."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# problem-decomposition

## 1. Name
`problem-decomposition` (v1, domain: `analytical`)

## 2. Purpose
Decompose complex objectives into ordered subgoals, dependencies, and risk checkpoints.

## 3. Description and Activation Conditions
Analytical decomposition skill. Activate when tasks have multiple stages, constraints, or dependencies.

## 4. Required Knowledge
- Dependency ordering
- Scope isolation
- Failure mode identification

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- Objective text is non-empty

## 7. Step-by-Step Execution Procedure
1. Extract discrete goal clauses and explicit constraints from objective.
2. Map sequential and prerequisite dependencies between subgoals.
3. Identify missing specifications or high-risk bottlenecks.
4. Emit ordered execution stages for downstream skills.

## 8. Available Tools and Integrations
- structured_data

## 9. Decision Rules
- Prefer smallest independently verifiable subgoals.
- Surface missing constraints before committing downstream implementation.

## 10. Quality Criteria
- At least one concrete subgoal produced
- No cyclic dependencies

## 11. Verification Procedure
- Verify subgoals list is non-empty and dependency edges reference valid IDs

## 12. Common Failure Cases
- Single vague sentence with no explicit action clauses

## 13. Recovery Procedures
- Fallback to standard Discover -> Design -> Implement -> Verify decomposition

## 14. Learning and Improvement Mechanisms
- Track whether downstream skills required unplanned extra steps

## 15. Example Tasks
- Design a modern observability dashboard for an application

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
