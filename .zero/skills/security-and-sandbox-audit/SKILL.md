---
name: security-and-sandbox-audit
description: "Security and sandbox audit skill. Activate strictly when auditing Python snippets or extensions for vulnerabilities."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# security-and-sandbox-audit

## 1. Name
`security-and-sandbox-audit` (v1, domain: `technical`)

## 2. Purpose
Audit Python code or staged extensions for sandbox escapes, dunder/frame traversal, and hardcoded secrets.

## 3. Description and Activation Conditions
Security and sandbox audit skill. Activate strictly when auditing Python snippets or extensions for vulnerabilities.

## 4. Required Knowledge
- AST security inspection
- Python sandbox boundaries
- Secret pattern detection

## 5. Required Inputs
- objective
- code

## 6. Preconditions and Dependencies
- Python code string provided in context['code']

## 7. Step-by-Step Execution Procedure
1. Run audit_tool_code_security on provided Python source.
2. Inspect structural AST via code_static_analyzer when syntactically valid.
3. Report exact findings separately from verified safe status.

## 8. Available Tools and Integrations
- code_static_analyzer

## 9. Decision Rules
- Never declare code safe if any security or syntax finding exists.

## 10. Quality Criteria
- All sandbox escape and secret findings surfaced explicitly.

## 11. Verification Procedure
- Confirm static audit ran over full parsed AST cleanly.

## 12. Common Failure Cases
- Missing 'code' payload or malformed Python syntax

## 13. Recovery Procedures
- Surface exact SyntaxError line details or request code input

## 14. Learning and Improvement Mechanisms
- Track detected escape signatures for regression coverage

## 15. Example Tasks
- Security audit a Python plugin for credential exposure or sandbox escapes

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
