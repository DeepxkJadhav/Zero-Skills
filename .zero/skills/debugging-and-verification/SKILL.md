---
name: debugging-and-verification
description: "Debugging and QA verification skill. Activate to inspect code defects or run unit test verification."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# debugging-and-verification

## 1. Name
`debugging-and-verification` (v1, domain: `technical`)

## 2. Purpose
Inspect source code and run automated tests to verify behavior or isolate defects.

## 3. Description and Activation Conditions
Debugging and QA verification skill. Activate to inspect code defects or run unit test verification.

## 4. Required Knowledge
- AST fault isolation
- Python unittest execution

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- code_static_analyzer or test_runner available

## 7. Step-by-Step Execution Procedure
1. Inspect target code via code_static_analyzer if source code is provided.
2. Execute unittest suite via test_runner when test_dir is provided.
3. Report exact observed results without guessing.

## 8. Available Tools and Integrations
- code_static_analyzer
- test_runner
- workspace_inspect

## 9. Decision Rules
- Never report tests passing unless test_runner executed and returned exit code 0

## 10. Quality Criteria
- Exact AST or test_runner evidence included in artifacts

## 11. Verification Procedure
- Verify tool outputs carry verified=True

## 12. Common Failure Cases
- Missing test directory or syntax errors in source

## 13. Recovery Procedures
- Probe workspace structure first to locate valid test directories

## 14. Learning and Improvement Mechanisms
- Log defect signatures to ExperienceMemory

## 15. Example Tasks
- Verify synthesized code and run tests

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
