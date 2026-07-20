# Entity Relationship Diagram (ERD)

# 1. Purpose

This document describes the **relational data model** of AEGO.

AEGO adopts a **Polyglot Persistence Architecture**, where different types of data are stored in different databases based on their characteristics.

The ERD focuses only on relational entities stored in **PostgreSQL**.

Document-oriented data stored in **MongoDB** is documented separately in:

```
06-mongodb-schema.md
```

---

# 2. Database Architecture

```
                    AEGO

                       │

        ┌──────────────┴──────────────┐

        │                             │

    PostgreSQL                    MongoDB

(Relational Model)          (Document Model)

```

## PostgreSQL Responsibilities

Stores structured business data requiring:

- ACID transactions
- Foreign key constraints
- Relational queries
- Reporting
- Version metadata
- User management
- Compliance
- Audit

---

## MongoDB Responsibilities

Stores flexible document data such as:

- Builder Graph
- Policy JSON
- AI Conversations
- AI Suggestions
- Prompt History
- Draft Documents
- Generated Policy Structure

MongoDB documents are referenced by relational entities but are not represented in this ERD.

---

# 3. Relational Domains

The PostgreSQL database consists of the following domains.

```
Identity

↓

Workspace

↓

Policy

↓

Version

↓

Compliance

↓

Audit
```

Each domain owns its own entities.

---

# 4. High-Level ERD

```
Workspace
    │
    │ 1:N
    ▼
Policy
    │
    │ 1:N
    ▼
PolicyVersion
    │
    │
    ├───────────────► MongoDB Document
    │                     (Builder Graph)
    │
    ├───────────────► MongoDB Document
    │                     (Policy JSON)
    │
    └───────────────► MongoDB Document
                          (AI Output)

PolicyVersion
      │
      │ N:M
      ▼
ComplianceArticle

ComplianceFramework
      │
      │ 1:N
      ▼
ComplianceArticle

User
   │
   │ N:M
   ▼
Role

Role
   │
   │ N:M
   ▼
Permission

User
   │
   │ 1:N
   ▼
AuditLog
```

---

# 5. Identity Domain

## User

Represents a system user.

Responsibilities

- Authentication
- Ownership
- Audit reference

Relationships

- Many Roles
- Many Policies
- Many Audit Logs

---

## Role

Defines business roles.

Examples

- Administrator
- Compliance Officer
- Security Engineer
- Viewer

---

## Permission

Represents atomic permissions.

Examples

- policy:create
- policy:update
- policy:publish
- ai:generate

---

# 6. Workspace Domain

## Workspace

Represents an isolated organization.

Contains

- Users
- Policies
- Templates
- Compliance Configuration

Relationship

Workspace

1

↓

N

Policy

---

# 7. Policy Domain

## Policy

Represents policy metadata.

Contains

- Name
- Description
- Severity
- Status
- Owner
- Workspace

Policy does not store rule definitions.

Business content is stored in MongoDB.

---

## PolicyVersion

Represents one immutable version.

Contains

- Version Number
- Status
- Created By
- Created Date
- Published Date

Each version references one or more MongoDB documents.

Example

```
PolicyVersion

↓

builderDocumentId

↓

policyDocumentId

↓

aiSuggestionDocumentId
```

The version itself contains only metadata.

---

# 8. Compliance Domain

## ComplianceFramework

Examples

- PDPL
- GDPR
- ISO 27001
- NIST

---

## ComplianceArticle

Represents one regulation article.

Contains

- Article Number
- Title
- Description
- Keywords

---

## PolicyCompliance

Maps

Policy Version

↓

Compliance Article

Stores

- Status
- Recommendation
- Confidence

---

# 9. Audit Domain

## AuditLog

Represents immutable audit events.

Examples

- Policy Created
- Version Published
- AI Accepted
- User Login
- Permission Updated

Audit records are append-only.

---

# 10. Relationships

## Workspace

Workspace

1

↓

N

Policy

---

## Policy

Policy

1

↓

N

PolicyVersion

---

## PolicyVersion

PolicyVersion

N

↓

M

ComplianceArticle

---

## Framework

ComplianceFramework

1

↓

N

ComplianceArticle

---

## User

User

N

↓

M

Role

---

## Role

Role

N

↓

M

Permission

---

## Audit

User

1

↓

N

AuditLog

---

# 11. MongoDB References

Although MongoDB collections are not part of the relational ERD, several entities reference document identifiers.

Typical references include:

| PostgreSQL Entity | MongoDB Document |
|-------------------|------------------|
| PolicyVersion | Builder Graph |
| PolicyVersion | Policy JSON |
| PolicyVersion | AI Output |
| User | AI Conversation |
| Workspace | Templates |

These references allow the application layer to load document data when necessary.

---

# 12. Aggregate Boundaries

## Policy Aggregate

Root

Policy

Children

- PolicyVersion

Builder data belongs to MongoDB.

---

## Compliance Aggregate

Root

ComplianceFramework

Children

- ComplianceArticle

---

## Identity Aggregate

Root

User

Children

- Roles

---

## Workspace Aggregate

Root

Workspace

Children

- Policies

---

# 13. Cardinality Summary

| Relationship | Cardinality |
|--------------|-------------|
| Workspace → Policy | 1:N |
| Policy → PolicyVersion | 1:N |
| PolicyVersion ↔ ComplianceArticle | N:M |
| ComplianceFramework → ComplianceArticle | 1:N |
| User ↔ Role | N:M |
| Role ↔ Permission | N:M |
| User → AuditLog | 1:N |

---

# 14. Design Principles

The relational database follows these principles.

## Metadata in PostgreSQL

Only structured metadata is stored.

Examples

- Status
- Version
- Owner
- Workspace
- Audit
- Compliance

---

## Documents in MongoDB

Large and evolving JSON structures are stored separately.

Examples

- Builder Graph
- AI Output
- Policy Definition
- Canvas Layout

---

## Immutable Versioning

Published versions are immutable.

Every modification creates a new PolicyVersion.

---

## Referential Integrity

All relational entities enforce foreign keys.

Document references are validated by the application layer.

---

## Clear Ownership

Each entity belongs to exactly one domain.

Cross-domain communication occurs through services rather than shared ownership.

---

# 15. Future Evolution

The relational model is designed to support future extensions, including:

- Multi-tenancy
- Approval Workflow
- Risk Management
- Incident Response
- Notification Center
- External Integrations
- Plugin Metadata
- Scheduled Reviews

Document-oriented capabilities can evolve independently within MongoDB without impacting the relational schema.