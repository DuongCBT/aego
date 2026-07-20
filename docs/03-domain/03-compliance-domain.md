# 03. Compliance Domain

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the Compliance Domain within AEGO.

The Compliance Domain enables organizations to translate legal and regulatory requirements into executable Data Loss Prevention (DLP) policies.

It provides the business model, lifecycle, relationships, and governance required to ensure compliance with internal policies and external regulations.

This document is the primary reference for:

- Compliance Management
- AI-assisted Policy Generation
- Regulation Mapping
- Template Management
- Compliance Assessment
- Gap Analysis

---

# 2. Domain Overview

The Compliance Domain connects legal requirements with technical implementation.

```
Regulation
      │
      ▼
Regulation Requirement
      │
      ▼
Compliance Control
      │
      ▼
Compliance Template
      │
      ▼
Policy
      │
      ▼
Policy Version
      │
      ▼
Policy Rule
```

Every Policy should be traceable back to one or more regulatory requirements.

---

# 3. Objectives

The Compliance Domain shall enable organizations to:

- Understand regulations
- Build reusable compliance templates
- Generate DLP policies
- Track compliance coverage
- Detect missing controls
- Explain regulatory requirements
- Maintain audit evidence

---

# 4. Core Concepts

The Compliance Domain consists of the following entities:

| Entity | Description |
|---------|-------------|
| Regulation | Legal or industry standard |
| Requirement | Individual requirement within a regulation |
| Control | Security control implementing a requirement |
| Compliance Template | Reusable implementation blueprint |
| Compliance Mapping | Relationship between policies and regulations |
| Assessment | Compliance evaluation result |
| Gap | Missing compliance control |
| Evidence | Proof of compliance |

---

# 5. Regulation

A Regulation represents a legal document or security framework.

Examples include:

- Vietnam Personal Data Protection Law (PDPL)
- ISO 27001
- NIST Cybersecurity Framework
- CIS Controls
- Internal Security Standards

---

Attributes

```
id
code
name
version
effective_date
country
status
description
source_url
```

Business Rules

- Regulations are read-only.
- Regulations cannot be modified by end users.
- Regulations are versioned.
- Historical regulations remain accessible.

---

# 6. Regulation Requirement

A Regulation consists of multiple Requirements.

Example

PDPL

↓

Article 18

↓

Requirement

↓

Personal Data Classification

---

Attributes

```
id
regulation_id
reference
title
description
priority
category
```

Examples

- Consent Management
- Data Classification
- Cross-border Transfer
- Incident Notification
- Data Retention

---

Business Rules

Every Requirement belongs to one Regulation.

Requirements may map to multiple Controls.

---

# 7. Compliance Control

A Control is a technical or organizational measure used to satisfy a Requirement.

Examples

- Block USB Copy
- Encrypt Email Attachment
- Detect Sensitive Data
- Restrict Cloud Upload
- Log File Transfer

---

Attributes

```
id
requirement_id
name
category
severity
implementation_type
```

Control Categories

- Preventive
- Detective
- Corrective
- Compensating

---

Business Rules

A Control may satisfy multiple Requirements.

A Requirement may require multiple Controls.

---

# 8. Compliance Template

Templates are reusable implementations of Controls.

Example

PDPL Template

↓

Classification Rule

↓

USB Blocking Rule

↓

Email Encryption Rule

---

Attributes

```
id
name
version
status
industry
description
```

Relationships

```
Compliance Template

↓

Policy Rules

↓

Conditions

↓

Actions
```

Business Rules

Templates are immutable after publication.

Applying a Template creates a new Policy.

Templates are never executed directly.

---

# 9. Compliance Mapping

Compliance Mapping connects business policies with regulatory requirements.

```
Requirement

↓

Control

↓

Policy

↓

Rule
```

Example

PDPL Article 18

↓

Personal Data Classification

↓

Sensitive Data Policy

↓

Block External Sharing

---

Business Rules

One Policy may satisfy multiple Requirements.

One Requirement may be implemented by multiple Policies.

---

# 10. Compliance Assessment

Compliance Assessment evaluates whether an organization satisfies regulatory requirements.

Assessment Types

- Automatic
- Manual
- Hybrid

Assessment Result

- Compliant
- Partially Compliant
- Non-Compliant
- Not Applicable

---

Attributes

```
id
organization_id
assessment_date
score
status
```

---

# 11. Compliance Gap

A Gap represents a missing Control or Policy.

Examples

- Missing encryption
- Missing approval workflow
- Missing audit logging
- Missing DLP rule

---

Gap Severity

- Low
- Medium
- High
- Critical

---

Business Rules

Every Gap shall reference at least one Requirement.

AI may recommend remediation.

---

# 12. Compliance Evidence

Evidence demonstrates compliance.

Examples

- Active Policy
- Audit Log
- Report
- Configuration
- Approval Record

Evidence Types

- Automatic
- Manual

---

Business Rules

Evidence is immutable.

Evidence may be attached to Assessments.

---

# 13. Compliance Score

Compliance Score represents organizational compliance maturity.

Calculation

```
Satisfied Controls
-------------------------
Total Required Controls
```

Displayed as a percentage.

---

Business Rules

Score updates automatically after:

- Policy Activation
- Assessment Completion
- Regulation Update

---

# 14. AI Responsibilities

The AI Assistant may:

- Explain regulations
- Generate policy drafts
- Generate compliance templates
- Detect compliance gaps
- Recommend controls
- Recommend policy improvements

The AI Assistant shall not:

- Declare an organization compliant
- Activate policies
- Approve assessments
- Modify regulations

---

# 15. Regulation-to-Policy Mapping

```
Regulation

↓

Requirement

↓

Control

↓

Template

↓

Policy

↓

Version

↓

Rule

↓

Condition

↓

Action
```

This mapping ensures traceability from legal requirement to technical implementation.

---

# 16. Compliance Workflow

```
Regulation Published

↓

Requirement Imported

↓

Controls Defined

↓

Template Created

↓

Policy Generated

↓

Policy Reviewed

↓

Policy Activated

↓

Assessment Performed

↓

Compliance Score Updated

```

---

# 17. AI Compliance Workflow

```
User asks AI

↓

AI identifies regulation

↓

Extract requirements

↓

Identify controls

↓

Generate template

↓

Generate policy

↓

Recommend rules

↓

User reviews

↓

Draft created

```

AI outputs are recommendations only.

---

# 18. Domain Invariants

The following conditions shall always remain true.

- Every Requirement belongs to one Regulation.
- Every Control belongs to at least one Requirement.
- Every Template is based on one or more Controls.
- Every Policy is traceable to its originating Template.
- Every Assessment references one Organization.
- Every Gap references one Requirement.
- Regulations are immutable.
- Compliance Scores are derived values and cannot be edited manually.

Violation of these invariants is considered a domain defect.

---

# 19. Database Impact

The Compliance Domain requires the following entities:

- regulations
- regulation_requirements
- compliance_controls
- compliance_templates
- template_rules
- compliance_mappings
- compliance_assessments
- compliance_gaps
- compliance_evidence

Relationships shall enforce referential integrity.

---

# 20. Backend Responsibilities

The backend shall:

- Import regulations
- Maintain regulation versions
- Generate compliance templates
- Map policies to regulations
- Calculate compliance scores
- Perform gap analysis
- Store assessment history
- Manage evidence

All compliance logic shall reside in the Service Layer.

---

# 21. Future Extensions

Future versions of AEGO may support:

- Automated regulation updates
- AI-powered legal interpretation
- Multi-country regulation packs
- Risk-based compliance scoring
- Continuous compliance monitoring
- Third-party compliance integrations
- Compliance dashboards
- Executive reporting
- Regulatory change notifications
