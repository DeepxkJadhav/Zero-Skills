---
name: environment-diagnostics
description: "Digital environment diagnostic skill. Activate before running tests, builds, or troubleshooting setup."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# environment-diagnostics

## 1. Name
`environment-diagnostics` (v1, domain: `operational`)

## 2. Purpose
Inspect real digital workspace and installed runtime capabilities before acting.

## 3. Description and Activation Conditions
Digital environment diagnostic skill. Activate before running tests, builds, or troubleshooting setup.

## 4. Required Knowledge
- OS paths
- Python stdlib tooling
- Capability probing

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- environment_probe and workspace_inspect tools registered

## 7. Step-by-Step Execution Procedure
1. Run environment_probe to detect available tools (python, git, node, pytest).
2. Run workspace_inspect to list files inside workspace.
3. Return verified environment inventory.

## 8. Available Tools and Integrations
- environment_probe
- workspace_inspect

## 9. Decision Rules
- Never assume a tool like pytest is installed without probing

## 10. Quality Criteria
- Observed binaries and file list attached

## 11. Verification Procedure
- Both probe outputs report verified=True

## 12. Common Failure Cases
- Missing binaries or unreadable workspace path

## 13. Recovery Procedures
- Fallback to Python stdlib tools when external binaries are absent

## 14. Learning and Improvement Mechanisms
- Cache verified environment facts into SemanticMemory

## 15. Example Tasks
- Check why pytest failed and find working test runner

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
