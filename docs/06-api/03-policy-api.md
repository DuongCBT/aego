# Policy API Specification

# 1. Purpose

This document defines the REST API for Policy Management in AEGO.

The Policy API enables clients to:

- Create policies
- View policies
- Update policy metadata
- Manage versions
- Publish policies
- Archive policies
- Restore previous versions
- Compare versions

The API only manages business metadata and version lifecycle.

Builder content and AI-generated documents are managed by dedicated APIs.

---

# 2. Resource Overview

Base URL

```
/api/v1/policies
```

Related resources

```
/policy-versions

/compliance

/ai

/builder
```

---

# 3. Policy Model

A Policy represents the business identity.

A Policy contains multiple immutable versions.

```
Policy

↓

Version 1

↓

Version 2

↓

Version 3
```

---

# 4. Create Policy

## Endpoint

```
POST /api/v1/policies
```

Permission

```
policy:create
```

Request

```json
{
  "name": "PDPL Data Protection",
  "description": "Protect sensitive personal data",
  "severity": "HIGH"
}
```

Response

```json
{
  "id": "uuid",
  "name": "PDPL Data Protection",
  "status": "DRAFT",
  "currentVersion": 1
}
```

HTTP Status

```
201 Created
```

---

# 5. Get Policy List

## Endpoint

```
GET /api/v1/policies
```

Permission

```
policy:view
```

Supports

- Pagination
- Filtering
- Sorting
- Search

Example

```
GET /api/v1/policies?page=0&size=20

GET /api/v1/policies?status=PUBLISHED

GET /api/v1/policies?severity=HIGH

GET /api/v1/policies?search=pdpl

GET /api/v1/policies?sort=updatedAt,desc
```

---

# 6. Get Policy

## Endpoint

```
GET /api/v1/policies/{policyId}
```

Returns

- Metadata
- Current Version
- Owner
- Status

Builder data is not included.

---

# 7. Update Policy Metadata

## Endpoint

```
PATCH /api/v1/policies/{policyId}
```

Permission

```
policy:update
```

Only metadata can be updated.

Examples

- Name
- Description
- Severity

Policy content is updated through the Builder API.

---

# 8. Delete Policy

## Endpoint

```
DELETE /api/v1/policies/{policyId}
```

Permission

```
policy:delete
```

Default behavior

Soft Delete

Published policies may require administrative approval before deletion.

---

# 9. Archive Policy

## Endpoint

```
POST /api/v1/policies/{policyId}/archive
```

Permission

```
policy:archive
```

Archived policies become read-only.

---

# 10. Restore Policy

## Endpoint

```
POST /api/v1/policies/{policyId}/restore
```

Permission

```
policy:restore
```

Restores an archived policy.

Does not change version history.

---

# 11. Get Policy Versions

## Endpoint

```
GET /api/v1/policies/{policyId}/versions
```

Permission

```
policy:view
```

Returns

- Version Number
- Status
- Author
- Created Date
- Published Date

---

# 12. Get Version Details

## Endpoint

```
GET /api/v1/policies/{policyId}/versions/{versionId}
```

Returns

- Metadata
- Compliance Summary
- Linked Builder Document
- Linked AI Output

Document content is retrieved through dedicated services.

---

# 13. Publish Version

## Endpoint

```
POST /api/v1/policies/{policyId}/versions/{versionId}/publish
```

Permission

```
policy:publish
```

Workflow

```
Draft

↓

Validation

↓

Published
```

Only valid Draft versions can be published.

---

# 14. Archive Version

## Endpoint

```
POST /api/v1/policies/{policyId}/versions/{versionId}/archive
```

Permission

```
policy:archive
```

Archived versions remain available for auditing.

---

# 15. Restore Version

## Endpoint

```
POST /api/v1/policies/{policyId}/versions/{versionId}/restore
```

Permission

```
policy:restore
```

Restore creates a new Draft version using the selected version as its source.

Historical versions are never modified.

---

# 16. Compare Versions

## Endpoint

```
GET /api/v1/policies/{policyId}/versions/compare
```

Example

```
GET /versions/compare?left=5&right=8
```

Returns

- Metadata differences
- Rule changes
- Builder changes
- Compliance differences
- AI recommendation differences

---

# 17. Clone Policy

## Endpoint

```
POST /api/v1/policies/{policyId}/clone
```

Permission

```
policy:create
```

Creates a new Policy using the latest version as the initial Draft.

Version history is not copied.

---

# 18. Export Policy

## Endpoint

```
POST /api/v1/policies/{policyId}/export
```

Supported formats

- JSON
- YAML
- PDF

Future

- XML
- CSV

Export uses the currently selected Policy Version.

---

# 19. Import Policy

## Endpoint

```
POST /api/v1/policies/import
```

Content Type

```
multipart/form-data
```

Supported formats

- JSON
- YAML

Import creates a new Policy.

---

# 20. Search Policies

Example

```
GET /api/v1/policies?search=customer
```

Search fields

- Name
- Description

Future versions may support semantic search.

---

# 21. Filter Policies

Supported filters

```
status

severity

workspaceId

ownerId

createdAfter

createdBefore
```

Filters may be combined.

---

# 22. Sort Policies

Supported fields

```
name

severity

status

createdAt

updatedAt

publishedAt
```

Example

```
sort=updatedAt,desc
```

---

# 23. Pagination

Example

```
page=0

size=20
```

Response includes

- Total Elements
- Total Pages
- Current Page

---

# 24. Validation Rules

Policy Name

- Required
- Maximum 255 characters

Description

- Optional

Severity

- LOW
- MEDIUM
- HIGH
- CRITICAL

Duplicate names are not allowed within the same Workspace.

---

# 25. Business Rules

- Every Policy belongs to exactly one Workspace.
- A Policy must always have at least one Version.
- Only one Draft version may exist at a time.
- Published versions are immutable.
- Rollback creates a new version.
- Policy metadata and Policy content are managed independently.

---

# 26. Audit Events

The following operations create audit records:

- Policy Created
- Policy Updated
- Policy Deleted
- Policy Archived
- Version Created
- Version Published
- Version Restored
- Version Compared
- Policy Exported
- Policy Imported

---

# 27. Error Codes

| HTTP | Error Code | Description |
|------|------------|-------------|
| 400 | INVALID_REQUEST | Invalid request payload |
| 401 | UNAUTHORIZED | Authentication required |
| 403 | FORBIDDEN | Permission denied |
| 404 | POLICY_NOT_FOUND | Policy does not exist |
| 409 | DUPLICATE_POLICY_NAME | Duplicate policy name |
| 409 | INVALID_POLICY_STATE | Invalid lifecycle transition |
| 422 | VALIDATION_ERROR | Business validation failed |
| 500 | INTERNAL_ERROR | Unexpected server error |

---

# 28. Related APIs

The Policy API coordinates with other API domains.

| API | Responsibility |
|------|----------------|
| Builder API | Manage React Flow graph |
| AI API | Generate and improve policies |
| Compliance API | Evaluate regulatory compliance |
| Authentication API | Identity and access control |

The Policy API remains the authoritative entry point for policy lifecycle management.

---

# 29. Future Enhancements

Future versions may include:

- Bulk Policy Operations
- Scheduled Publishing
- Approval Workflow
- Digital Signatures
- Policy Tags
- Policy Categories
- Favorites
- Notifications
- Public Policy Templates
- Event Streaming

The API is designed to evolve while preserving backward compatibility.