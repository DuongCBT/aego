# AI Domain

## 1. Purpose

The AI Domain defines how Artificial Intelligence operates inside AEGO to assist users in creating, understanding, validating, improving, and maintaining Data Loss Prevention (DLP) policies.

Unlike a standalone chatbot, AI in AEGO is a domain service that collaborates with the Policy, Compliance, Builder, and Versioning domains.

AI never directly modifies business data. Every AI-generated output must be reviewed, approved, and committed through the standard Policy lifecycle.

---

# 2. Design Principles

## AI assists, never replaces

AI is an assistant.

It provides recommendations, explanations, and generated artifacts, but does not make business decisions on behalf of users.

Human approval is required before:

- Creating a Policy
- Updating a Policy
- Publishing a Policy
- Restoring a Version
- Applying Compliance recommendations

---

## Explainable AI

Every AI response should include reasoning whenever possible.

Examples:

- Why this rule exists
- Which regulation it maps to
- Why this condition is recommended
- Why a policy violates compliance

Users must be able to inspect the reasoning.

---

## Context-aware

AI should understand:

- Current Workspace
- Current Policy
- Current Builder Canvas
- Existing Rules
- Selected Compliance Framework
- Current User Intent

Responses should never ignore existing project context.

---

## Non-destructive

AI never edits persistent data directly.

Instead it produces:

- Suggestions
- Drafts
- Proposed changes
- Candidate Rules

Users explicitly accept or reject changes.

---

# 3. AI Responsibilities

The AI domain is responsible for:

- Policy generation
- Rule generation
- Policy explanation
- Regulation explanation
- Compliance analysis
- Gap analysis
- Policy optimization
- Rule recommendations
- Policy migration
- Builder assistance
- Natural language understanding

The AI domain is NOT responsible for:

- Authentication
- Authorization
- Database persistence
- Policy publishing
- Version control

These belong to other domains.

---

# 4. AI Capabilities

## 4.1 Policy Generation

Generate complete DLP policies from natural language.

Example

User:

> Create a policy to prevent employees from sending customer personal data outside the company.

AI generates

- Policy metadata
- Rule hierarchy
- Conditions
- Actions
- Exceptions
- Severity
- Suggested description

---

## 4.2 Rule Generation

Generate individual rules.

Example

User:

> Block credit card numbers in Gmail.

AI creates:

Rule

↓

Condition

↓

Regex

↓

Action

↓

Exception

---

## 4.3 Policy Explanation

AI explains

- entire policy
- individual rule
- condition
- action
- exception

Explanation should be understandable by non-technical users.

---

## 4.4 Compliance Mapping

AI identifies

Policy

↓

Related Regulations

↓

Relevant Articles

↓

Compliance Status

↓

Recommendations

Example

Policy

↓

PDPL

↓

Article 18

↓

Partially Compliant

---

## 4.5 Gap Analysis

AI compares

Current Policy

vs

Compliance Requirements

Output

- Missing controls
- Weak rules
- Redundant rules
- Conflicting rules

---

## 4.6 Policy Optimization

AI may recommend

- Merge duplicate rules
- Remove unused conditions
- Improve regex
- Simplify logic
- Reduce performance cost

---

## 4.7 Builder Assistant

Inside Builder AI can

Generate node

Generate branch

Generate exception

Fix invalid flow

Explain node

Optimize canvas

---

## 4.8 Regulation Q&A

Users may ask

"What is Sensitive Personal Data?"

"Explain PDPL Article 24."

"What is cross-border transfer?"

AI answers using supported knowledge sources.

---

# 5. AI Objects

## AI Conversation

Represents a conversation session.

Contains

- Messages
- Context
- Selected Policy
- Workspace
- AI Responses

---

## AI Request

Represents one interaction.

Properties

- Prompt
- Context
- User
- Timestamp
- Related Policy
- Related Compliance Framework

---

## AI Response

Represents AI output.

Contains

- Response text
- Generated Rules
- Generated Policy
- Explanations
- Confidence
- Citations

---

## AI Suggestion

A structured recommendation.

Example

Suggestion

Type

Severity

Description

Reason

Affected Object

Confidence

---

## AI Citation

Links AI output to regulations.

Contains

- Regulation
- Article
- Clause
- Paragraph
- Source

---

# 6. AI Context Model

AI collects context from multiple domains.

User

↓

Workspace

↓

Policy

↓

Builder

↓

Compliance

↓

Version

↓

Conversation

↓

Prompt

The richer the context, the better the response.

---

# 7. AI States

AI Request lifecycle

Created

↓

Context Loaded

↓

Knowledge Retrieved

↓

Prompt Generated

↓

LLM Processing

↓

Structured Output

↓

Validation

↓

Returned

↓

Accepted / Rejected

---

# 8. AI Confidence

Every structured recommendation should include confidence.

Levels

Low

Medium

High

Confidence helps users evaluate recommendations.

Low confidence recommendations should include warnings.

---

# 9. AI Validation

Before returning results, AEGO validates

- JSON schema
- Rule structure
- Policy integrity
- Compliance references
- Missing fields
- Invalid nodes

Invalid AI outputs are rejected.

---

# 10. AI and Policy Domain

AI does not own Policy.

Relationship

AI

↓

Generate Draft

↓

Policy Domain

↓

Validate

↓

Version Domain

↓

Persist

Ownership remains inside Policy Domain.

---

# 11. AI and Compliance Domain

AI uses compliance knowledge but does not own regulations.

Compliance Domain

↓

Knowledge

↓

AI

↓

Analysis

↓

Recommendation

↓

User

---

# 12. AI and Builder Domain

Builder is the visualization layer.

AI generates Builder objects.

Example

Natural Language

↓

AI

↓

Rule Tree

↓

Builder Nodes

↓

Canvas

Users may edit generated nodes before saving.

---

# 13. AI Business Rules

## BR-AI-001

AI cannot publish policies.

---

## BR-AI-002

Every AI-generated policy starts as Draft.

---

## BR-AI-003

Users must review generated content.

---

## BR-AI-004

AI suggestions are immutable once returned.

If regenerated, a new suggestion is created.

---

## BR-AI-005

AI never overwrites an existing Policy Version.

---

## BR-AI-006

AI responses should reference regulations whenever applicable.

---

## BR-AI-007

AI must preserve user edits.

Regeneration should not discard manual modifications without confirmation.

---

## BR-AI-008

Every AI interaction should be auditable.

---

# 14. Future Capabilities

Planned AI features include

- Risk scoring
- Automatic policy refactoring
- Compliance monitoring
- Continuous policy optimization
- Incident recommendation
- AI Agent collaboration
- Multi-agent policy review
- Auto remediation
- Organization-specific fine tuning

---

# 15. Domain Boundaries

AI Domain owns

- Conversations
- Prompts
- Responses
- Suggestions
- Explanations
- AI Context
- AI Confidence

AI Domain depends on

- Policy Domain
- Compliance Domain
- Builder Domain
- Version Domain
- User Domain

AI Domain does NOT own

- Policy persistence
- Authentication
- Authorization
- Version history
- Audit log
- Database

These responsibilities belong to their respective domains.