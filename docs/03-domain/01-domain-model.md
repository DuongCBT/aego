# 01. Domain Model

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the business domain model of AEGO.

The Domain Model represents the core business entities, relationships, ownership rules, aggregates, and lifecycle.

This document is the primary reference for:

- Database Design
- Backend Development
- REST API Design
- AI Integration
- Business Rule Enforcement

---

# 2. Domain Overview

AEGO is an enterprise platform for creating, managing and governing Data Loss Prevention (DLP) Policies.

The platform revolves around one central concept:

Policy

Every other entity exists to support the lifecycle of a Policy.

---

# 3. High-Level Domain

```

Organization
│
├── Users
├── Policies
├── Compliance Templates
├── Regulations
├── AI Conversations
└── Audit Logs

```

Every object belongs to exactly one Organization.

No cross-organization ownership is allowed.

---

# 4. Aggregate Overview

The platform consists of the following aggregates.

| Aggregate | Root Entity |
|------------|-------------|
| Organization | Organization |
| Identity | User |
| Policy | Policy |
| Compliance | ComplianceTemplate |
| AI | AIConversation |
| Audit | AuditLog |

Each Aggregate has exactly one Aggregate Root.

Only Aggregate Roots may be referenced by external aggregates.

---

# 5. Aggregate : Organization

Organization represents a customer or tenant.

## Responsibilities

- Own all business data
- Isolate tenants
- Manage users
- Manage policies
- Manage AI resources

---

Attributes

```
id
name
code
status
timezone
created_at
updated_at
```

Relationships

```
Organization

1

↓

Users

Policies

Templates

Audit Logs

AI History
```

---

Business Rules

- Organization cannot be deleted while active.
- Every object belongs to one Organization.
- Organization owns all child entities.

---

# 6. Aggregate : User

User represents a human operator.

Responsibilities

- Login
- Manage Policies
- Review AI Output
- Approve Policies

---

Attributes

```
id
email
full_name
status
last_login
```

Relationships

```
Organization

↓

User

↓

Roles
```

---

Business Rules

User belongs to one Organization.

User may have multiple Roles.

User cannot own Policies directly.

Ownership is organizational.

---

# 7. Aggregate : Policy

Policy is the most important Aggregate.

Everything revolves around Policy.

Aggregate Root

Policy

---

Responsibilities

- Manage metadata
- Own Versions
- Manage lifecycle
- Manage activation
- Maintain history

---

Attributes

```
id
name
description
category
severity
status
owner
created_at
updated_at
```

---

Relationships

```
Policy

1

↓

PolicyVersion

*

↓

PolicyRule

*

↓

Condition

Action

Exception
```

---

Business Rules

Every Policy

must have

at least one Version.

Exactly one Active Version.

Policy metadata changes create new Version when affecting execution.

---

Lifecycle

Draft

↓

Review

↓

Approved

↓

Active

↓

Archived

---

# 8. Aggregate : Policy Version

Represents immutable snapshots.

Responsibilities

- Store execution graph
- Preserve history
- Support rollback

---

Attributes

```
id
policy_id
version
status
created_by
created_at
```

---

Relationships

```
Policy

↓

Versions

↓

Rules
```

---

Business Rules

Immutable.

Restore creates new Version.

Cannot edit Active Version directly.

---

# 9. Aggregate : Rule

Represents executable business logic.

Responsibilities

- Define Conditions
- Define Actions
- Define Exceptions

---

Attributes

```
id
name
priority
enabled
```

---

Relationships

```
Rule

↓

Conditions

↓

Actions

↓

Exceptions
```

---

Business Rules

Rule belongs to one Version.

Rule cannot exist independently.

Rule requires:

≥1 Condition

≥1 Action

---

# 10. Entity : Condition

Represents WHEN.

Examples

```
File Type

Device

Department

Country

Label

User Group

Destination

Application

Sensitivity
```

---

Attributes

```
field

operator

value

datatype
```

---

Condition Types

String

Number

Boolean

Date

Classification

Location

Regex

---

# 11. Entity : Action

Represents WHAT.

Supported

```
Allow

Block

Notify

Encrypt

Quarantine

Require Approval

Log
```

---

Attributes

```
action_type

configuration
```

---

# 12. Entity : Exception

Represents exclusion logic.

Exceptions override Conditions.

Exceptions only affect the owning Rule.

---

# 13. Aggregate : Compliance Template

Represents reusable Policies.

---

Responsibilities

Provide starting point.

Never modified directly.

---

Attributes

```
id

name

regulation

version
```

---

Relationships

```
Template

↓

Rules
```

---

Business Rules

Applying Template

↓

Creates

↓

New Policy

---

# 14. Aggregate : Regulation

Represents legal documents.

Examples

PDPL

ISO27001

NIST

---

Responsibilities

Store

Articles

Requirements

Controls

References

---

Relationships

```
Regulation

↓

Requirement

↓

Template

↓

Policy
```

---

Business Rules

Users cannot edit Regulations.

---

# 15. Aggregate : AI Conversation

Stores AI interaction.

---

Responsibilities

History

Prompt

Response

Recommendation

---

Relationships

```
User

↓

Conversation

↓

Messages
```

---

Business Rules

AI never changes database directly.

Only Recommendations.

---

# 16. Aggregate : AI Recommendation

Represents AI output.

Types

```
Policy

Rule

Condition

Compliance

Explanation
```

---

Status

Generated

↓

Reviewed

↓

Accepted

Rejected

---

Accepted

↓

Creates

↓

New Version

---

# 17. Aggregate : Audit Log

Stores immutable history.

---

Attributes

```
id

user

action

entity

entity_id

timestamp

ip

metadata
```

---

Business Rules

Immutable.

Never deleted.

Never modified.

---

# 18. Value Objects

The following should be implemented as Value Objects.

Email

VersionNumber

PolicyStatus

Severity

RoleName

PermissionName

AIConfidence

RegulationReference

---

# 19. Enumerations

PolicyStatus

```
Draft

Review

Approved

Active

Archived
```

---

Severity

```
Low

Medium

High

Critical
```

---

RecommendationStatus

```
Generated

Reviewed

Accepted

Rejected
```

---

# 20. Ownership Rules

Organization

owns

↓

Policies

↓

Versions

↓

Rules

↓

Conditions

↓

Actions

↓

Exceptions

Deleting Organization is prohibited while child data exists.

---

# 21. Aggregate Boundaries

External modules may reference only Aggregate Roots.

Allowed

```
Policy

User

Organization

Template

Conversation
```

Forbidden

```
Condition

Action

Exception

PolicyVersion
```

These entities are internal implementation details.

---

# 22. Transaction Boundaries

One transaction should include

Policy

↓

Version

↓

Rules

↓

Conditions

↓

Actions

↓

Exceptions

Either everything succeeds

or

everything rolls back.

---

# 23. Future Domain Extensions

Future aggregates may include

Approval

Notification

Risk Assessment

Policy Deployment

Data Discovery

Sensitive Data Scanner

External Connector

Workflow

Analytics

---

# 24. Domain Invariants

The following conditions must always remain true.

- Every Policy belongs to one Organization.
- Every Version belongs to one Policy.
- Every Rule belongs to one Version.
- Every Rule has at least one Action.
- Every Rule has at least one Condition.
- AI cannot modify production data.
- Only one Active Version exists.
- Audit Logs are immutable.
- Regulations are read-only.
- Templates are reusable.
- Rollback creates a new Version.

Violation of these invariants is considered a system defect.

---

# 25. Backend Mapping

Each Aggregate Root shall map to:

- Controller
- Service
- Repository
- DTO
- Validation
- REST API

Example

Policy

↓

PolicyController

PolicyService

PolicyRepository

PolicyDTO

PolicyValidator

PolicyAPI

This mapping is mandatory for all Aggregate Roots.
