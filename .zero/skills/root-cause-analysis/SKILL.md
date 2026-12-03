---
name: root-cause-analysis
description: "Root-cause diagnostic skill. Activate when errors, regressions, or anomalies need diagnosis."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# root-cause-analysis

## 1. Name
`root-cause-analysis` (v1, domain: `analytical`)

## 2. Purpose
Diagnose root causes from observed errors, attempts, and quantitative metrics.

## 3. Description and Activation Conditions
Root-cause diagnostic skill. Activate when errors, regressions, or anomalies need diagnosis.

## 4. Required Knowledge
- Causal vs correlational reasoning
- Fault classification
- Hypothesis falsification

## 5. Required Inputs
- objective
- error_message or values

## 6. Preconditions and Dependencies
- At least one error observation or metric series

## 7. Step-by-Step Execution Procedure
1. Collect observed error messages, attempt history, and quantitative series.
2. Run structured_data statistics when numeric observations are provided.
3. Separate proximate symptoms from underlying root cause candidates.
4. Rank candidate causes with falsifiable verification tests.

## 8. Available Tools and Integrations
- structured_data
- code_static_analyzer

## 9. Decision Rules
- Do not claim root cause without supporting observation; mark unverified causes as hypotheses

## 10. Quality Criteria
- At least one falsifiable verification step per hypothesis

## 11. Verification Procedure
- Check hypotheses include evidence status and verification test

## 12. Common Failure Cases
- Missing error trace or numeric data

## 13. Recovery Procedures
- Request minimal reproduction logs and probe runtime environment

## 14. Learning and Improvement Mechanisms
- Record confirmed root-cause patterns to ExperienceMemory

## 15. Example Tasks
- Diagnose why unit tests fail with pytest missing

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
