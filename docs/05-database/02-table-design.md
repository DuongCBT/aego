# Table Design

# 1. Overview

This document defines the relational table design for AEGO.

AEGO adopts a Polyglot Persistence architecture:

- PostgreSQL stores relational business data.
- MongoDB stores document-oriented data.

This document only covers PostgreSQL tables.

---

# 2. Design Principles

The relational database follows these principles:

- Third Normal Form (3NF)
- Immutable versioning
- Foreign key integrity
- Optimistic locking
- Soft delete (where applicable)
- UUID primary keys
- UTC timestamps

---

# 3. Naming Convention

## Tables

Use singular nouns.

Examples

```
user

role

policy

policy_version

audit_log
```

---

## Columns

Use snake_case.

Examples

```
created_at

updated_at

version_number

workspace_id
```

---

## Primary Keys

Every table uses UUID.

Example

```
id UUID PRIMARY KEY
```

---

## Foreign Keys

Use

```
<entity>_id
```

Examples

```
policy_id

workspace_id

created_by

role_id
```

---

# 4. Common Columns

Most tables include the following fields.

| Column | Description |
|----------|-------------|
| id | Primary Key |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |
| created_by | User ID |
| updated_by | User ID |
| version | Optimistic Lock Version |

---

# 5. Workspace Table

## workspace

Purpose

Represents an organization or isolated working environment.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| name | VARCHAR |
| description | TEXT |
| status | VARCHAR |
| created_at | TIMESTAMP |
| updated_at | TIMESTAMP |

Relationships

Workspace

↓

Many Policies

↓

Many Users

---

# 6. User Table

## user

Purpose

Stores authenticated users.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| workspace_id | UUID |
| username | VARCHAR |
| email | VARCHAR |
| full_name | VARCHAR |
| status | VARCHAR |
| last_login | TIMESTAMP |
| created_at | TIMESTAMP |

---

# 7. Role Table

## role

Stores RBAC roles.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| name | VARCHAR |
| description | TEXT |

---

# 8. Permission Table

## permission

Stores atomic permissions.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| code | VARCHAR |
| description | TEXT |

---

# 9. User Role Table

## user_role

Many-to-many relationship.

Columns

| Column | Type |
|----------|------|
| user_id | UUID |
| role_id | UUID |

Composite Primary Key

```
(user_id, role_id)
```

---

# 10. Role Permission Table

## role_permission

Many-to-many relationship.

Columns

| Column | Type |
|----------|------|
| role_id | UUID |
| permission_id | UUID |

Composite Primary Key

```
(role_id, permission_id)
```

---

# 11. Policy Table

## policy

Stores policy metadata.

Business content is NOT stored here.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| workspace_id | UUID |
| name | VARCHAR |
| description | TEXT |
| severity | VARCHAR |
| status | VARCHAR |
| current_version | INTEGER |
| owner_id | UUID |
| created_at | TIMESTAMP |
| updated_at | TIMESTAMP |

---

# 12. Policy Version Table

## policy_version

Stores immutable version metadata.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| policy_id | UUID |
| version_number | INTEGER |
| status | VARCHAR |
| builder_document_id | VARCHAR |
| policy_document_id | VARCHAR |
| ai_document_id | VARCHAR |
| published_at | TIMESTAMP |
| created_by | UUID |
| created_at | TIMESTAMP |

MongoDB document identifiers are stored here.

---

# 13. Compliance Framework Table

## compliance_framework

Stores supported regulations.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| code | VARCHAR |
| name | VARCHAR |
| country | VARCHAR |
| version | VARCHAR |
| effective_date | DATE |

---

# 14. Compliance Article Table

## compliance_article

Stores regulation articles.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| framework_id | UUID |
| article_number | VARCHAR |
| title | VARCHAR |
| description | TEXT |

---

# 15. Policy Compliance Table

## policy_compliance

Maps policy versions to regulations.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| policy_version_id | UUID |
| compliance_article_id | UUID |
| status | VARCHAR |
| confidence | DECIMAL |
| recommendation | TEXT |

---

# 16. Audit Log Table

## audit_log

Stores immutable audit events.

Columns

| Column | Type |
|----------|------|
| id | UUID |
| user_id | UUID |
| entity_type | VARCHAR |
| entity_id | UUID |
| action | VARCHAR |
| detail | JSONB |
| created_at | TIMESTAMP |

Audit records are append-only.

---

# 17. Relationships

```
Workspace

↓

Policy

↓

PolicyVersion

↓

PolicyCompliance

↓

ComplianceArticle

↓

ComplianceFramework
```

Identity

```
User

↓

UserRole

↓

Role

↓

RolePermission

↓

Permission
```

Audit

```
User

↓

AuditLog
```

---

# 18. JSONB Usage

Small structured objects may use JSONB.

Examples

```
audit_log.detail

user.preferences

workspace.settings
```

Large business documents belong in MongoDB.

---

# 19. Soft Delete Strategy

The following tables support soft delete if required.

- policy
- workspace
- user

Implementation

```
deleted_at

deleted_by
```

PolicyVersion and AuditLog are never deleted.

---

# 20. Versioning Strategy

Policy versions are immutable.

```
Policy

↓

Version 1

↓

Version 2

↓

Version 3
```

Every version references its corresponding MongoDB documents.

---

# 21. Constraints

Examples

Workspace Name

Unique

User Email

Unique

Policy Name

Unique within Workspace

Role Name

Unique

Permission Code

Unique

Framework Code

Unique

---

# 22. Referential Integrity

Foreign keys are enforced for all relational tables.

Examples

Policy

↓

Workspace

PolicyVersion

↓

Policy

UserRole

↓

User

Role

AuditLog

↓

User

MongoDB document references are validated at the application layer.

---

# 23. Tables Not Included

The following data is intentionally excluded from PostgreSQL.

- Builder Graph
- React Flow Nodes
- React Flow Edges
- Policy JSON
- AI Conversations
- AI Suggestions
- Prompt History
- Generated Policy Documents

These are stored in MongoDB.

---

# 24. Future Tables

Future releases may introduce additional relational tables.

Examples

- notification
- approval_request
- workflow
- scheduled_review
- integration
- api_key
- risk_assessment
- incident

The current schema is designed to support these additions without major restructuring.