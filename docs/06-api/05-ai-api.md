# 05. AI API

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines all AI-related REST APIs used by AEGO.

The AI API exposes business capabilities rather than generic Large Language Model interactions.

All AI endpoints return recommendations only.

The AI service shall never directly modify production data.

---

# 2. Design Principles

The AI API follows these principles:

- Capability-based
- Stateless
- Versioned
- Explainable
- Traceable
- Auditable
- Human-in-the-loop

Every AI response shall include:

- Explanation
- Confidence Score
- References
- Suggested Actions

---

# 3. AI Architecture

```

Frontend

↓

AI Gateway

↓

Prompt Builder

↓

Context Provider

↓

RAG Engine

↓

LLM Provider

↓

Response Validator

↓

Recommendation

```

---

# 4. AI Response Format

Every endpoint returns

```json
{
  "requestId":"...",
  "success":true,
  "confidence":0.94,
  "explanation":"...",
  "references":[ ],
  "recommendations":[ ],
  "warnings":[ ]
}
```

---

# 5. Generate Policy

POST

```
/api/v1/ai/policies/generate
```

Purpose

Generate a Policy from natural language.

Request

```json
{
  "prompt":"Create a DLP policy to prevent HR documents from being uploaded to public cloud storage."
}
```

Response

```json
{
  "policy":{
      "name":"...",
      "description":"...",
      "rules":[ ]
  }
}
```

Generated policies are Draft only.

---

# 6. Generate Rules

POST

```
/api/v1/ai/rules/generate
```

Purpose

Generate Rules for an existing Policy.

Request

```json
{
  "policyId":"...",
  "prompt":"Block confidential files sent to Gmail."
}
```

---

# 7. Improve Policy

POST

```
/api/v1/ai/policies/improve
```

Returns

- Missing Rules
- Better Conditions
- Better Actions
- Optimization Suggestions

---

# 8. Explain Policy

POST

```
/api/v1/ai/policies/explain
```

Purpose

Explain Policy in business language.

Returns

- Summary
- Business Impact
- Execution Flow
- Risk

---

# 9. Explain Regulation

POST

```
/api/v1/ai/regulations/explain
```

Purpose

Explain legal requirements.

Request

```json
{
    "regulation":"PDPL",
    "article":"18"
}
```

Returns

- Plain-language explanation
- Business interpretation
- Technical implications
- Recommended controls

---

# 10. Generate Compliance Template

POST

```
/api/v1/ai/templates/generate
```

Creates a reusable Compliance Template.

---

# 11. Detect Compliance Gap

POST

```
/api/v1/ai/compliance/gap-analysis
```

Purpose

Compare:

Current Policy

vs

Regulation

Returns

Missing Controls

Severity

Recommendations

---

# 12. Compliance Score

POST

```
/api/v1/ai/compliance/score
```

Returns

```json
{
  "score":92,
  "coveredRequirements":51,
  "missingRequirements":4
}
```

---

# 13. Risk Assessment

POST

```
/api/v1/ai/risk/analyze
```

Returns

Risk

Likelihood

Impact

Recommended Mitigation

---

# 14. Builder Recommendation

POST

```
/api/v1/ai/builder/recommend
```

Returns

Suggested

Nodes

Conditions

Actions

Connections

---

# 15. Builder Explanation

POST

```
/api/v1/ai/builder/explain
```

Returns

Execution Flow

Business Explanation

Risk

---

# 16. Generate Test Cases

POST

```
/api/v1/ai/testing/generate
```

Returns

Positive Test Cases

Negative Test Cases

Edge Cases

---

# 17. Chat

POST

```
/api/v1/ai/chat
```

Purpose

General AI conversation.

Conversation history is preserved.

Request

```json
{
    "conversationId":"...",
    "message":"..."
}
```

---

# 18. Conversation History

GET

```
/api/v1/ai/chat/{conversationId}
```

---

# 19. Feedback

POST

```
/api/v1/ai/feedback
```

Purpose

Collect user feedback.

Feedback Types

Like

Dislike

Accepted

Rejected

---

# 20. AI Validation

POST

```
/api/v1/ai/validate
```

Checks

Policy completeness

Rule conflicts

Missing actions

Unused nodes

Compliance coverage

---

# 21. AI Explainability

Every response shall include

Business Reasoning

Confidence

References

Suggested Changes

Limitations

---

# 22. AI References

References may include

Regulation

Article

Requirement

Control

Policy Version

Template

Internal Knowledge Base

---

# 23. Error Codes

| Code | Description |
|------|-------------|
| AI_001 | Invalid Prompt |
| AI_002 | Context Missing |
| AI_003 | Regulation Not Found |
| AI_004 | Policy Not Found |
| AI_005 | Confidence Too Low |
| AI_006 | Unsupported Capability |
| AI_007 | Provider Timeout |
| AI_008 | AI Service Unavailable |
| AI_009 | Validation Failed |

---

# 24. Permissions

| API | Permission |
|------|------------|
| Chat | ai.chat |
| Generate Policy | ai.generate |
| Explain Regulation | ai.read |
| Improve Policy | ai.generate |
| Gap Analysis | compliance.read |
| Compliance Score | compliance.read |
| Generate Template | compliance.write |

---

# 25. Audit Events

Every AI operation shall generate an Audit Record.

Examples

AI Prompt Submitted

AI Policy Generated

AI Recommendation Accepted

AI Recommendation Rejected

AI Explanation Requested

Gap Analysis Executed

---

# 26. Business Constraints

The AI API shall never:

- Activate Policies
- Approve Policies
- Delete Policies
- Delete Versions
- Modify Audit Logs
- Change User Permissions
- Persist AI output without user confirmation

---

# 27. Future APIs

Future AI capabilities may include:

- AI Policy Optimizer
- AI Compliance Assistant
- AI Risk Forecasting
- AI Regulation Monitoring
- AI Policy Translator
- AI Workflow Generator
- AI Incident Investigation
- AI Root Cause Analysis
- AI Executive Reporting
