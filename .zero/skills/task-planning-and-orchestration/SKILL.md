---
name: task-planning-and-orchestration
description: "Operational planning skill. Activate when coordinating multi-stage work or selecting skill sequences."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# task-planning-and-orchestration

## 1. Name
`task-planning-and-orchestration` (v1, domain: `operational`)

## 2. Purpose
Plan multi-step workflows with resource checks, permission gates, and verification steps.

## 3. Description and Activation Conditions
Operational planning skill. Activate when coordinating multi-stage work or selecting skill sequences.

## 4. Required Knowledge
- Task sequencing
- Permission boundaries
- Verification gates

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- Objective is provided

## 7. Step-by-Step Execution Procedure
1. Identify target deliverables and permission sensitivity.
2. Map sequential skill chain and required tools.
3. Attach verification and rollback checkpoints per stage.

## 8. Available Tools and Integrations
- workspace_inspect
- environment_probe

## 9. Decision Rules
- Gate destructive or external stages behind explicit approval checkpoints

## 10. Quality Criteria
- Each step names inputs, outputs, and verification method

## 11. Verification Procedure
- Check plan steps cover execution and verification

## 12. Common Failure Cases
- Unordered flat checklist missing dependencies

## 13. Recovery Procedures
- Insert environment diagnostic step before execution

## 14. Learning and Improvement Mechanisms
- Update procedural memory stats based on plan completion rate

## 15. Example Tasks
- Plan implementation and testing of a new module

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
