# MongoDB Schema Design

# 1. Purpose

This document defines the MongoDB document model used by AEGO.

AEGO adopts a **Polyglot Persistence Architecture**.

Responsibilities are divided as follows:

- PostgreSQL stores relational business metadata.
- MongoDB stores document-oriented business content.

MongoDB is optimized for:

- Large JSON documents
- Flexible schemas
- AI-generated content
- React Flow Builder
- Conversation history
- Version snapshots

---

# 2. Design Principles

MongoDB follows these principles:

- Document-oriented storage
- Snapshot-based versioning
- Immutable published documents
- Minimal document references
- High read performance
- Flexible schema evolution
- Application-managed relationships

---

# 3. Collection Overview

```
policy_documents

builder_documents

ai_conversations

ai_messages

ai_suggestions

policy_templates

prompt_templates

knowledge_cache
```

Collections are grouped by business domain rather than technical features.

---

# 4. policy_documents

## Purpose

Stores the complete policy definition for a specific Policy Version.

Each document represents one immutable snapshot.

---

Example

```json
{
  "_id": "ObjectId",

  "schemaVersion": 1,

  "policyVersionId": "UUID",

  "workspaceId": "UUID",

  "metadata": {
    "name": "Customer Data Protection",
    "severity": "HIGH"
  },

  "rules": [

  ],

  "actions": [

  ],

  "exceptions": [

  ],

  "createdAt": "...",

  "createdBy": "..."
}
```

---

Indexes

```
policyVersionId

workspaceId

createdAt
```

---

# 5. builder_documents

## Purpose

Stores the complete React Flow canvas.

Each document belongs to exactly one Policy Version.

---

Example

```json
{
  "_id": "...",

  "schemaVersion": 1,

  "policyVersionId": "...",

  "nodes": [],

  "edges": [],

  "viewport": {},

  "layout": {},

  "updatedAt": "..."
}
```

---

Indexes

```
policyVersionId
```

---

# 6. ai_conversations

## Purpose

Represents one AI conversation.

---

Example

```json
{
  "_id": "...",

  "workspaceId": "...",

  "userId": "...",

  "title": "Create PDPL Policy",

  "createdAt": "...",

  "updatedAt": "...",

  "status": "ACTIVE"
}
```

---

Indexes

```
workspaceId

userId

updatedAt
```

---

# 7. ai_messages

## Purpose

Stores conversation messages.

Each message belongs to one conversation.

---

Example

```json
{
  "_id": "...",

  "conversationId": "...",

  "role": "USER",

  "content": "...",

  "tokens": 412,

  "createdAt": "..."
}
```

---

Indexes

```
conversationId

createdAt
```

---

# 8. ai_suggestions

## Purpose

Stores structured AI outputs.

Examples

- Generated Rule
- Generated Policy
- Optimization
- Compliance Recommendation

---

Example

```json
{
  "_id": "...",

  "policyVersionId": "...",

  "type": "RULE",

  "confidence": 0.94,

  "content": {},

  "references": [],

  "createdAt": "..."
}
```

---

Indexes

```
policyVersionId

type

createdAt
```

---

# 9. policy_templates

Stores reusable templates.

Example

```json
{
  "_id": "...",

  "name": "PDPL Basic",

  "category": "Compliance",

  "builder": {},

  "policy": {}
}
```

---

Indexes

```
category

name
```

---

# 10. prompt_templates

Stores reusable AI prompt templates.

Example

```json
{
  "_id": "...",

  "name": "Generate DLP Policy",

  "systemPrompt": "...",

  "userPrompt": "...",

  "variables": []
}
```

---

Indexes

```
name
```

---

# 11. knowledge_cache

Stores temporary AI knowledge cache.

Examples

- Retrieved regulations
- Parsed documents
- Embedding metadata

This collection may use TTL indexes.

---

# 12. Schema Version

Every document contains

```
schemaVersion
```

Example

```json
{
  "schemaVersion": 3
}
```

This enables backward compatibility.

---

# 13. Immutable Documents

Published documents are immutable.

Workflow

```
Version 5

↓

Document A

↓

Publish

↓

Read Only
```

Updates create entirely new documents.

---

# 14. Document References

MongoDB documents reference PostgreSQL entities using UUIDs.

Example

```
policyVersionId

workspaceId

userId
```

MongoDB never stores relational business metadata.

---

# 15. Embedded Documents

Prefer embedding when child objects are always loaded together.

Examples

Policy

```
Rules

Conditions

Actions

Exceptions
```

Builder

```
Nodes

Edges

Viewport
```

Avoid splitting into multiple collections unless necessary.

---

# 16. Referencing Strategy

Reference documents only when

- Data is reused
- Documents become too large
- Independent lifecycle exists

Otherwise,

embed.

---

# 17. Document Size

Target document size

```
< 2 MB
```

Maximum

```
16 MB
```

Large policy documents should be split into multiple logical documents.

---

# 18. Validation

MongoDB schema validation should verify

- Required fields
- Schema version
- UUID format
- Enum values
- Array structure

Application-level validation remains authoritative.

---

# 19. Naming Convention

Collections

```
snake_case

plural
```

Examples

```
policy_documents

builder_documents

ai_messages
```

Document fields

```
camelCase
```

Example

```
policyVersionId

createdAt

workspaceId
```

---

# 20. Index Strategy

Create indexes only for frequently queried fields.

Examples

- policyVersionId
- workspaceId
- conversationId
- createdAt
- updatedAt

Avoid indexing large nested arrays.

---

# 21. Transactions

MongoDB multi-document transactions should be avoided unless absolutely necessary.

Preferred approach

```
One Aggregate

↓

One Document
```

Application services coordinate consistency across databases.

---

# 22. Backup Strategy

MongoDB backups should include

- Collections
- Indexes
- Validation rules

Backups must remain synchronized with PostgreSQL snapshots.

---

# 23. Future Collections

Future releases may introduce

- ai_memory
- embeddings
- workflow_documents
- policy_simulation
- generated_reports
- plugin_data
- collaboration_sessions

The document model should evolve without impacting existing collections.

---

# 24. Collection Summary

| Collection | Purpose |
|------------|---------|
| policy_documents | Complete policy snapshot |
| builder_documents | React Flow graph |
| ai_conversations | Chat sessions |
| ai_messages | Conversation history |
| ai_suggestions | Structured AI output |
| policy_templates | Reusable templates |
| prompt_templates | AI prompt library |
| knowledge_cache | Temporary AI cache |