---
name: code-synthesis-and-qa
description: "Software synthesis & QA skill. Activate when building modules, dashboards, prototypes, or utilities."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# code-synthesis-and-qa

## 1. Name
`code-synthesis-and-qa` (v1, domain: `technical`)

## 2. Purpose
Synthesize modular code artifacts from specs and validate syntax/structure with AST QA.

## 3. Description and Activation Conditions
Software synthesis & QA skill. Activate when building modules, dashboards, prototypes, or utilities.

## 4. Required Knowledge
- Modular Python design
- AST syntax validation
- Separation of concerns

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- code_static_analyzer tool registered

## 7. Step-by-Step Execution Procedure
1. Read upstream design/decomposition artifacts if present.
2. Synthesize clean, documented Python module implementing the specified data model/render logic.
3. Validate generated source with code_static_analyzer tool.
4. Optionally persist artifact inside workspace via artifact_writer when output_path is specified.

## 8. Available Tools and Integrations
- code_static_analyzer
- artifact_writer
- test_runner

## 9. Decision Rules
- Never emit code without passing AST validation

## 10. Quality Criteria
- Zero syntax errors
- Functions/classes verified via AST inspection

## 11. Verification Procedure
- Confirm code_static_analyzer returns success=True and expected symbols

## 12. Common Failure Cases
- Generated code contains syntax errors or escapes workspace write bounds

## 13. Recovery Procedures
- Fix syntax issue and re-run AST verification before persisting

## 14. Learning and Improvement Mechanisms
- Track AST pass rate and downstream test execution pass rate

## 15. Example Tasks
- Implement a dashboard data model and renderer module

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine::test_multi_skill_orchestration_chains_structured_outputs`
