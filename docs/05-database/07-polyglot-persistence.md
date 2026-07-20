# Polyglot Persistence Strategy

# 1. Purpose

This document defines the data persistence strategy used in AEGO.

AEGO adopts a **Polyglot Persistence Architecture**, where different database technologies are selected according to the characteristics of the data they manage.

The goal is to:

- Use the right database for the right workload
- Improve scalability
- Simplify application design
- Optimize performance
- Support AI-first capabilities
- Support future expansion

---

# 2. Why Polyglot Persistence?

AEGO manages several completely different types of data.

Examples include:

- Business metadata
- Compliance regulations
- Visual Builder graphs
- AI conversations
- AI-generated policies
- Audit records

These data types have very different storage and query requirements.

Using a single database technology would require unnecessary compromises.

---

# 3. Database Architecture

```
                        AEGO

                          │

            Application Service Layer

                          │

      ┌───────────────────┴───────────────────┐

      │                                       │

 PostgreSQL                             MongoDB

 Relational Data                   Document Data

      │                                       │

 ACID                               Flexible Schema

 Foreign Keys                       Large JSON

 Reporting                          AI Content

 RBAC                               Builder Graph

 Audit                              Conversations

 Compliance                         Templates
```

---

# 4. Responsibility Matrix

| Data Type | PostgreSQL | MongoDB |
|------------|------------|----------|
| Users | ✓ | |
| Roles | ✓ | |
| Permissions | ✓ | |
| Workspace | ✓ | |
| Policy Metadata | ✓ | |
| Policy Version Metadata | ✓ | |
| Audit Logs | ✓ | |
| Compliance Framework | ✓ | |
| Compliance Articles | ✓ | |
| Policy JSON | | ✓ |
| Builder Graph | | ✓ |
| AI Conversations | | ✓ |
| AI Messages | | ✓ |
| AI Suggestions | | ✓ |
| Prompt Templates | | ✓ |
| Knowledge Cache | | ✓ |

---

# 5. PostgreSQL Responsibilities

PostgreSQL stores structured business data.

Typical characteristics

- Strong relationships
- ACID transactions
- Referential integrity
- Reporting
- Analytics
- Filtering
- Aggregation

Typical entities

```
Workspace

User

Role

Permission

Policy

PolicyVersion

ComplianceFramework

ComplianceArticle

AuditLog
```

---

# 6. MongoDB Responsibilities

MongoDB stores document-oriented data.

Typical characteristics

- Flexible schema
- Nested objects
- Large JSON
- Rapid evolution
- AI-generated structures

Typical collections

```
policy_documents

ai_conversations

ai_messages

policy_templates

prompt_templates

knowledge_cache
```

---

# 7. Data Ownership

Every piece of data has exactly one authoritative source.

| Domain | Source of Truth |
|---------|-----------------|
| Identity | PostgreSQL |
| RBAC | PostgreSQL |
| Compliance | PostgreSQL |
| Policy Metadata | PostgreSQL |
| Version Metadata | PostgreSQL |
| Builder Graph | MongoDB |
| Policy Definition | MongoDB |
| AI Output | MongoDB |
| Conversations | MongoDB |

Ownership must never overlap.

---

# 8. Data Access Pattern

Application services determine which database to access.

Example

```
Frontend

↓

Application Service

↓

PostgreSQL

↓

MongoDB

↓

Response
```

The frontend never communicates directly with databases.

---

# 9. Policy Storage Model

Policy storage is divided into metadata and content.

Metadata

```
PostgreSQL

↓

Policy

↓

PolicyVersion
```

Business Content

```
MongoDB

↓

Policy Document
```

This separation reduces relational complexity while supporting rich document structures.

---

# 10. Policy Creation Flow

```
Create Policy

↓

Insert Policy

(PostgreSQL)

↓

Create PolicyVersion

(PostgreSQL)

↓

Store Policy Document

(MongoDB)

↓

Return Response
```

---

# 11. Policy Read Flow

```
Policy List

↓

PostgreSQL

↓

Metadata
```

When opening the Builder

```
Policy Version

↓

Find Document ID

↓

MongoDB

↓

Load Builder
```

---

# 12. Policy Update Flow

```
Load Current Version

↓

Clone Document

↓

Apply Changes

↓

Store New Document

↓

Create New PolicyVersion

↓

Update Current Version
```

No existing version is modified.

---

# 13. AI Workflow

```
User Prompt

↓

LLM

↓

Generate Policy

↓

Store AI Output

(MongoDB)

↓

Create Draft Version

(PostgreSQL)
```

AI-generated content remains editable until published.

---

# 14. Compliance Workflow

```
Policy Version

↓

Compliance Engine

↓

Evaluation

↓

Compliance Result

↓

Metadata

(PostgreSQL)

↓

Detailed Analysis

(MongoDB if required)
```

Compliance metadata is always retained in PostgreSQL.

---

# 15. Query Strategy

Use PostgreSQL for:

- Filtering
- Pagination
- Sorting
- Aggregation
- Reporting

Use MongoDB for:

- Loading Builder
- Reading Policy JSON
- AI history
- Prompt history

---

# 16. Transactions

Distributed transactions across PostgreSQL and MongoDB are avoided.

Instead, AEGO follows the Saga pattern.

```
Application Service

↓

Step 1

PostgreSQL

↓

Step 2

MongoDB

↓

Completed
```

If a later step fails, the application performs compensation rather than relying on two-phase commit (2PC).

---

# 17. Compensation Strategy

Example

```
Create Policy

↓

Insert Metadata

↓

Store Document

↓

Failure

↓

Delete Metadata

↓

Rollback Complete
```

All compensation logic resides in the application layer.

---

# 18. Consistency Model

AEGO applies different consistency models based on business requirements.

| Data | Consistency |
|------|-------------|
| Users | Strong |
| Roles | Strong |
| Policy Metadata | Strong |
| Compliance | Strong |
| Builder Documents | Eventual |
| AI Conversations | Eventual |
| Prompt Cache | Eventual |

Business-critical operations always prioritize consistency.

---

# 19. Repository Pattern

Each repository manages a single persistence technology.

Example

```
PolicyRepository

↓

PostgreSQL
```

```
PolicyDocumentRepository

↓

MongoDB
```

Application services coordinate repositories.

Repositories never call each other directly.

---

# 20. Performance Strategy

PostgreSQL optimizes:

- Joins
- Aggregation
- Constraints
- Reporting

MongoDB optimizes:

- Large document retrieval
- Nested JSON
- AI-generated content
- Builder loading

Each database is optimized independently.

---

# 21. Backup Strategy

Backups include both databases.

```
PostgreSQL Backup

+

MongoDB Backup

↓

Recovery Point
```

Recovery should restore matching versions from both systems.

---

# 22. Monitoring

Monitor independently:

PostgreSQL

- Slow queries
- Index usage
- Lock contention
- Connection pool

MongoDB

- Document size
- Collection growth
- Index usage
- Read latency
- Write latency

---

# 23. Benefits

Advantages of Polyglot Persistence include:

- Better performance
- Better scalability
- Cleaner domain separation
- Flexible schema evolution
- Simpler AI integration
- Easier Builder storage
- Reduced relational complexity

---

# 24. Challenges

Potential challenges include:

- Cross-database consistency
- Backup coordination
- Monitoring multiple technologies
- Additional operational complexity

These challenges are mitigated through application-level orchestration and clear ownership boundaries.

---

# 25. Best Practices

The following principles should always be followed:

- One source of truth for every business entity
- Never duplicate metadata unnecessarily
- Keep business transactions within a single aggregate where possible
- Avoid distributed transactions
- Prefer immutable versioning
- Validate cross-database references in the application layer
- Design services around business capabilities rather than database technologies

---

# 26. Future Evolution

The persistence architecture is designed to support additional storage technologies without changing the business domain.

Potential future additions include:

- Redis for caching
- Elasticsearch / OpenSearch for full-text search
- Vector Database for RAG and semantic search
- Object Storage (S3/MinIO/Azure Blob) for attachments and exported policies
- Data Warehouse for analytics

The application layer remains responsible for orchestrating all persistence technologies while maintaining clear ownership and consistency.