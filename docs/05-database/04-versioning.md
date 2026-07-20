# Versioning Strategy

# 1. Purpose

This document defines the versioning strategy used throughout AEGO.

Versioning ensures that every policy change is traceable, auditable, recoverable, and reproducible.

The system adopts an **Immutable Versioning Model**, meaning published versions are never modified.

Every change creates a new version.

---

# 2. Design Principles

AEGO versioning follows these principles:

- Immutable versions
- Snapshot-based storage
- Complete auditability
- Full rollback support
- Human-readable version numbers
- Version comparison
- AI-safe editing
- Compliance traceability

---

# 3. Version Lifecycle

```
Draft

↓

Review

↓

Approved

↓

Published

↓

Archived
```

Only Draft versions may be edited.

Published versions become read-only.

---

# 4. Version Model

A Policy is a logical entity.

Business content exists inside Policy Versions.

```
Policy

↓

Version 1

↓

Version 2

↓

Version 3

↓

Version 4
```

The Policy always points to its current version.

---

# 5. Metadata vs Content

AEGO separates version metadata from version content.

## PostgreSQL

Stores

- Version number
- Status
- Author
- Created date
- Published date
- Document references

---

## MongoDB

Stores

- Builder Graph
- Policy Definition
- AI-generated content
- Layout information
- Additional metadata

Each version references one or more MongoDB documents.

---

# 6. Snapshot Strategy

Each Policy Version represents a complete snapshot.

```
Version 1

↓

Complete Builder

↓

Complete Policy

↓

Complete AI Output
```

No delta storage is used.

Every version is self-contained.

---

# 7. Version Numbering

Human-readable numbering.

Examples

```
1

2

3

4
```

Future support may include

```
1.1

1.2

2.0
```

Current implementation uses sequential integers.

---

# 8. Creating a New Version

Whenever a user modifies a policy,

the system creates a completely new version.

Flow

```
Load Current Version

↓

Copy Snapshot

↓

Apply Changes

↓

Save Mongo Documents

↓

Create PolicyVersion

↓

Update Current Version
```

Existing versions remain unchanged.

---

# 9. Publishing

Publishing changes only the version status.

```
Draft

↓

Published
```

No business content changes during publishing.

---

# 10. Rollback

Rollback never modifies old versions.

Instead,

rollback creates a new version.

Example

```
Version 1

↓

Version 2

↓

Version 3

↓

Rollback to Version 1

↓

Version 4
```

Version 4 contains the same content as Version 1.

History remains intact.

---

# 11. Version Comparison

Users can compare any two versions.

Comparison includes

- Metadata
- Builder Graph
- Rules
- Conditions
- AI Suggestions
- Compliance Results

The system highlights:

- Added
- Removed
- Modified

---

# 12. AI Versioning

AI never edits published versions.

Workflow

```
Published Version

↓

AI Generates Draft

↓

User Reviews

↓

New Version Created
```

AI output always produces a Draft.

---

# 13. Builder Versioning

Builder Graph is versioned together with the policy.

Each version references one Builder document.

```
Policy Version

↓

builderDocumentId

↓

MongoDB
```

Builder documents are immutable after publication.

---

# 14. Compliance Versioning

Compliance analysis belongs to a specific Policy Version.

```
Policy Version

↓

Compliance Result

↓

Recommendation
```

Changing regulations does not alter historical compliance results.

A new analysis produces a new result.

---

# 15. AI Document Versioning

AI-generated artifacts are linked to the version that produced them.

Examples

- Generated Policy
- Rule Suggestions
- Optimization
- Explanations

These artifacts remain available for audit purposes.

---

# 16. Current Version

The Policy entity stores a pointer to the latest active version.

```
Policy

↓

current_version = 12
```

The latest version is retrieved without scanning all versions.

---

# 17. Draft Version

A Policy may have only one editable Draft version.

Example

```
Published

↓

Draft
```

Creating another Draft is not allowed.

Users must:

- Publish
- Discard
- Archive

before creating a new Draft.

---

# 18. Concurrent Editing

Concurrency is managed using optimistic locking.

Workflow

```
User A

↓

Version 12

↓

Edit

User B

↓

Version 12

↓

Edit

↓

Conflict

↓

Reload Required
```

Conflicting updates never overwrite existing work silently.

---

# 19. Version References

Each Policy Version references external documents.

Example

```
PolicyVersion

↓

Builder Document

↓

Policy Document

↓

AI Output

↓

Compliance Snapshot
```

Document identifiers are stored in PostgreSQL.

Documents are stored in MongoDB.

---

# 20. Storage Strategy

## PostgreSQL

Stores

- PolicyVersion metadata
- Version status
- Author
- Dates
- References

---

## MongoDB

Stores

- Builder JSON
- Policy JSON
- AI Results
- Layout
- Additional metadata

---

# 21. Audit Integration

Every version operation creates an audit event.

Examples

- Version Created
- Published
- Archived
- Restored
- Compared

Audit records are immutable.

---

# 22. Retention Policy

Versions are retained indefinitely by default.

Historical versions should never be deleted.

If organizational policies require deletion,

only archived versions may be removed following administrative approval.

---

# 23. Version Status

Supported statuses

| Status | Description |
|----------|-------------|
| Draft | Editable |
| Review | Awaiting approval |
| Approved | Approved for publishing |
| Published | Active version |
| Archived | Historical version |

Status transitions follow business rules.

---

# 24. Version Integrity

Every version must satisfy:

- Valid metadata
- Existing Policy
- Existing MongoDB documents
- Valid author
- Consistent timestamps

Incomplete versions are rejected.

---

# 25. Recovery

If MongoDB documents become unavailable,

the Policy Version remains visible,

but editing is disabled until document recovery.

If PostgreSQL metadata is unavailable,

the version cannot be reconstructed.

Regular backups of both databases are mandatory.

---

# 26. Future Enhancements

Future improvements may include:

- Branching versions
- Collaborative editing
- Merge requests
- Semantic version numbers
- Approval workflows
- Scheduled publishing
- Automatic version cleanup
- AI-assisted change summaries

The immutable versioning model remains the foundation of all future enhancements.