# Prompt Strategy

# 1. Purpose

This document defines the prompt engineering strategy used by AEGO.

The objective is to ensure AI responses are:

- Accurate
- Consistent
- Explainable
- Secure
- Compliance-aware
- Provider-independent

Prompt engineering is considered part of the application architecture rather than application logic.

---

# 2. Design Principles

Every prompt should follow these principles:

- Be role-oriented
- Provide sufficient context
- Define clear objectives
- Specify expected output
- Minimize ambiguity
- Prevent hallucinations
- Encourage grounded reasoning

Prompt templates should be reusable and versioned.

---

# 3. Prompt Architecture

Every AI request is constructed from multiple layers.

```
System Prompt

↓

Workspace Context

↓

Business Context

↓

Compliance Context

↓

Knowledge Context (RAG)

↓

User Prompt

↓

Output Instructions
```

Each layer has a distinct responsibility.

---

# 4. System Prompt

The System Prompt defines the permanent behavior of the AI.

Responsibilities include

- Role definition
- Tone
- Safety rules
- Response style
- Output constraints

Example

```
You are an enterprise compliance assistant specialized in DLP policy management.
```

The System Prompt should not contain user-specific information.

---

# 5. Workspace Context

Workspace Context provides organization-specific information.

Examples

- Organization name
- Business domain
- Supported compliance frameworks
- Internal standards
- Security policies

Workspace context is isolated per tenant.

---

# 6. Business Context

Business Context describes the current task.

Examples

- Create Policy
- Update Policy
- Explain Rule
- Compare Versions
- Analyze Compliance

Business context guides AI behavior for the current workflow.

---

# 7. Compliance Context

Compliance Context provides regulatory references relevant to the task.

Examples

- PDPL
- GDPR
- ISO 27001
- NIST
- HIPAA

Only applicable frameworks should be included.

---

# 8. Knowledge Context (RAG)

Relevant documents are retrieved before prompt generation.

Possible sources

- Regulations
- Internal policies
- Templates
- Previous policy versions
- Corporate guidelines

Only relevant content should be injected.

---

# 9. User Prompt

The User Prompt represents the user's natural language request.

Examples

```
Generate a DLP policy for HR documents.

Explain why this rule exists.

Improve this policy.

Compare Version 3 and Version 5.
```

User prompts should not be modified semantically.

---

# 10. Output Instructions

Output Instructions define the required response format.

Examples

- JSON
- Markdown
- Bullet list
- Builder Graph
- Structured Policy

The format should be deterministic whenever possible.

---

# 11. Prompt Templates

Prompts should be template-based.

Examples

- Policy Generation
- Rule Generation
- Compliance Analysis
- Policy Explanation
- Gap Detection
- Version Comparison

Templates should be reusable across providers.

---

# 12. Prompt Variables

Templates may include variables.

Examples

```
{{workspace}}

{{policy}}

{{framework}}

{{builderGraph}}

{{selectedVersion}}

{{userRequest}}
```

Variables should be validated before prompt construction.

---

# 13. Prompt Composition

Prompt composition should follow a consistent order.

```
System

↓

Workspace

↓

Business

↓

Compliance

↓

Knowledge

↓

User Request

↓

Expected Output
```

Avoid mixing unrelated contexts.

---

# 14. Context Window Management

LLMs have limited context windows.

Strategies include

- Summarization
- Chunking
- Context prioritization
- Token budgeting
- Retrieval filtering

Only necessary information should be included.

---

# 15. Token Optimization

To reduce cost and latency

- Remove duplicate context
- Exclude irrelevant documents
- Compress long histories
- Summarize previous conversations
- Limit retrieved documents

Prompt size should be monitored continuously.

---

# 16. Prompt Versioning

Every prompt template should include a version.

Example

```
PolicyGenerationPrompt

v1

v2

v3
```

Changes should be traceable.

Older versions should remain available for auditing when required.

---

# 17. Prompt Storage

Prompt templates should not be hardcoded.

Recommended storage

- Version-controlled files
- Database
- Configuration service

Prompt changes should follow the normal development lifecycle.

---

# 18. Prompt Testing

Prompt templates should be tested.

Examples

- Expected JSON output
- Stable formatting
- Compliance references
- Business rule adherence
- Error handling

Regression tests should be maintained for critical prompts.

---

# 19. Structured Output

Whenever possible,

AI should produce structured outputs.

Examples

```json
{
  "policy": {},
  "rules": [],
  "recommendations": []
}
```

Avoid free-form output when downstream systems require structured data.

---

# 20. Hallucination Prevention

Prompts should encourage grounded responses.

Strategies

- Use retrieved evidence
- Cite supporting regulations
- Admit uncertainty
- Avoid unsupported claims
- Restrict responses to available knowledge

If sufficient information is unavailable, the AI should state that explicitly.

---

# 21. Explainability

AI should explain

- Why a recommendation was made
- Which regulation influenced the response
- Which policy section was analyzed
- What assumptions were used

Explainability improves user trust.

---

# 22. Multi-Step Prompting

Complex workflows should be divided into multiple stages.

Example

```
Retrieve

↓

Analyze

↓

Generate

↓

Validate

↓

Summarize
```

Avoid solving unrelated tasks in a single prompt.

---

# 23. AI Roles

Different prompts may assign different AI roles.

Examples

- Compliance Expert
- Security Engineer
- Policy Reviewer
- Risk Analyst
- Technical Writer

Role selection should match the task.

---

# 24. Prompt Security

Never include

- Passwords
- Secrets
- API keys
- Access tokens
- Confidential credentials

Sensitive data should be removed or masked before prompt construction.

---

# 25. Prompt Injection Protection

User input should never override system instructions.

Mitigation strategies

- Separate system and user context
- Validate retrieved documents
- Ignore malicious prompt instructions inside uploaded content
- Restrict privileged operations

Prompt injection defenses should be continuously improved.

---

# 26. Response Validation

AI responses should be validated before use.

Examples

- JSON schema validation
- Required fields
- Business rule validation
- Policy structure validation
- Builder graph validation

Invalid responses should not be accepted automatically.

---

# 27. Provider Independence

Prompt templates should avoid provider-specific syntax whenever possible.

The same prompt should function with

- OpenAI
- Claude
- Gemini
- Azure OpenAI
- Local LLMs

Provider-specific optimizations should be isolated in adapter layers.

---

# 28. Continuous Improvement

Prompt quality should be monitored using

- User feedback
- Acceptance rate
- Regeneration frequency
- Error analysis
- Cost
- Latency

Templates should evolve based on measurable outcomes.

---

# 29. Governance

Prompt templates are application assets.

Changes should

- Be reviewed
- Be version-controlled
- Be tested
- Be documented

Unauthorized prompt modifications are not permitted.

---

# 30. Success Criteria

A prompt strategy is considered successful when it

- Produces consistent outputs
- Reduces hallucinations
- Supports multiple AI providers
- Generates structured responses
- Improves compliance accuracy
- Reduces manual editing
- Maintains explainability and auditability

The prompt strategy should remain modular, testable, and adaptable as AI models and business requirements evolve.