---
name: context-aware-communication
description: "Communication adaptation skill. Activate for replies, conflict resolution, explanations, or stakeholder comms."
---
<!-- Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved. See LICENSE. -->

# context-aware-communication

## 1. Name
`context-aware-communication` (v1, domain: `communication`)

## 2. Purpose
Adapt message framing to emotional, social, and cultural context while preserving epistemic accuracy.

## 3. Description and Activation Conditions
Communication adaptation skill. Activate for replies, conflict resolution, explanations, or stakeholder comms.

## 4. Required Knowledge
- Register adaptation
- Stakeholder empathy
- Anti-stereotype principles
- Epistemic clarity

## 5. Required Inputs
- objective

## 6. Preconditions and Dependencies
- Objective or context clarifies audience or message intent

## 7. Step-by-Step Execution Procedure
1. Read EQ/SQ/Cultural-CQ guidance from context when supplied.
2. Separate verified facts from unresolved assumptions or open questions.
3. Structure message: direct acknowledgment -> verified facts/options -> explicit next step.
4. Never send external messages automatically; output draft for user review.

## 8. Available Tools and Integrations
- workspace_inspect

## 9. Decision Rules
- External communication requires approval; always output draft rather than sending

## 10. Quality Criteria
- Factual accuracy maintained
- Audience-appropriate tone
- No stereotypes

## 11. Verification Procedure
- Verify draft avoids fabricated promises and includes clarification questions if needed

## 12. Common Failure Cases
- Over-apologizing while omitting actionable technical steps

## 13. Recovery Procedures
- Rewrite lead paragraph with actionable facts first

## 14. Learning and Improvement Mechanisms
- Capture user feedback on clarity and tone

## 15. Example Tasks
- Draft a calm response to resolve a teammate API schema disagreement

## 16. Automated / Reproducible Tests
- `tests/test_skills.py::TestPracticalSkillEngine`
