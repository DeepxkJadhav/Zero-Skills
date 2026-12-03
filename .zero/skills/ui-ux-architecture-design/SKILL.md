---
name: ui-ux-architecture-design
description: "UI/UX & product architecture design skill. Activate for dashboard, interface, web UI, or UX design tasks."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# ui-ux-architecture-design

## 1. Name
`ui-ux-architecture-design` (v1, domain: `design`)

## 2. Purpose
Translate user goals and constraints into structured UI/UX layout, components, and interaction specs.

## 3. Description and Activation Conditions
UI/UX & product architecture design skill. Activate for dashboard, interface, web UI, or UX design tasks.

## 4. Required Knowledge
- Information hierarchy
- Accessibility (contrast/WCAG)
- Responsive grids
- UX states

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- Objective specifies target interface or user workflow

## 7. Step-by-Step Execution Procedure
1. Consume upstream problem decomposition subgoals and constraints if available.
2. Define primary information hierarchy and layout regions (header, telemetry, detail, controls).
3. Specify interactive states (loading, empty, error, active) and accessibility checks.
4. Emit machine-readable component blueprint for downstream implementation skill.

## 8. Available Tools and Integrations
- workspace_inspect
- artifact_writer

## 9. Decision Rules
- Enforce explicit user constraints (e.g., responsive, high contrast) as hard layout requirements.
- Keep primary views scannable via progressive disclosure rather than visual clutter.

## 10. Quality Criteria
- Layout regions, components, interaction states, and a11y checks present

## 11. Verification Procedure
- Verify blueprint contains non-empty layout_regions, components, and a11y_rules

## 12. Common Failure Cases
- Missing user domain context leading to generic layout

## 13. Recovery Procedures
- Produce modular grid baseline with explicit clarifying assumptions

## 14. Learning and Improvement Mechanisms
- Track design review pass rate and downstream implementation alignment

## 15. Example Tasks
- Design a modern observability dashboard for an application

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine::test_multi_skill_orchestration_chains_structured_outputs`
