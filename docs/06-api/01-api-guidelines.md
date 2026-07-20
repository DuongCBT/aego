# API Guidelines

# 1. Purpose

This document defines the API design standards used throughout AEGO.

The objectives are to ensure that APIs are:

- Consistent
- Predictable
- Secure
- Versionable
- Easy to consume
- Easy to maintain
- Suitable for AI-assisted development

All backend services must follow these guidelines.

---

# 2. API Style

AEGO uses a RESTful API architecture.

Principles

- Resource-oriented
- Stateless
- JSON-based
- HTTPS only
- Versioned
- Idempotent where applicable

Example

```
GET /api/v1/policies

POST /api/v1/policies

PUT /api/v1/policies/{id}

DELETE /api/v1/policies/{id}
```

---

# 3. Base URL

```
/api/v1
```

Examples

```
/api/v1/auth

/api/v1/policies

/api/v1/policy-versions

/api/v1/compliance

/api/v1/ai
```

Future breaking changes require a new API version.

---

# 4. Resource Naming

Use plural nouns.

Examples

```
/users

/roles

/workspaces

/policies

/policy-versions

/compliance-frameworks
```

Avoid verbs in resource names.

Good

```
POST /policies
```

Avoid

```
POST /createPolicy
```

---

# 5. HTTP Methods

| Method | Purpose |
|----------|----------|
| GET | Read |
| POST | Create |
| PUT | Replace |
| PATCH | Partial Update |
| DELETE | Delete |

Examples

```
GET /policies

POST /policies

PATCH /policies/{id}

DELETE /policies/{id}
```

---

# 6. URL Design

URLs represent resources.

Examples

```
GET /policies

GET /policies/{id}

GET /policies/{id}/versions

GET /workspaces/{id}/users
```

Avoid action-based URLs.

---

# 7. Request Format

All request bodies use JSON.

Example

```json
{
  "name": "PDPL Policy",
  "severity": "HIGH"
}
```

Content-Type

```
application/json
```

---

# 8. Response Format

All successful responses follow a consistent structure.

```json
{
  "success": true,
  "data": {},
  "timestamp": "2026-01-01T10:00:00Z"
}
```

---

# 9. Error Response

Standard error format

```json
{
  "success": false,
  "error": {
    "code": "POLICY_NOT_FOUND",
    "message": "Policy does not exist."
  },
  "timestamp": "2026-01-01T10:00:00Z"
}
```

Internal exception details must never be exposed.

---

# 10. HTTP Status Codes

| Code | Meaning |
|------|----------|
| 200 | Success |
| 201 | Created |
| 204 | No Content |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 409 | Conflict |
| 422 | Validation Error |
| 500 | Internal Server Error |

Status codes should accurately reflect the operation result.

---

# 11. Pagination

Collection endpoints support pagination.

Example

```
GET /policies?page=0&size=20
```

Response

```json
{
  "success": true,
  "data": {
    "items": [],
    "page": 0,
    "size": 20,
    "totalElements": 120,
    "totalPages": 6
  }
}
```

---

# 12. Sorting

Sorting uses query parameters.

Example

```
GET /policies?sort=createdAt,desc
```

Multiple sort fields are supported.

---

# 13. Filtering

Filtering uses query parameters.

Example

```
GET /policies?status=PUBLISHED

GET /policies?severity=HIGH

GET /policies?workspaceId=...
```

Filters should be composable.

---

# 14. Searching

Search endpoints use the `search` parameter.

Example

```
GET /policies?search=pdpl
```

Search behavior is case-insensitive unless otherwise specified.

---

# 15. Field Naming

JSON fields use camelCase.

Example

```json
{
  "policyId": "...",
  "createdAt": "...",
  "currentVersion": 5
}
```

Avoid snake_case in API payloads.

---

# 16. Date and Time

All timestamps use UTC.

Format

```
ISO 8601
```

Example

```
2026-01-01T08:30:00Z
```

---

# 17. UUID

All identifiers use UUID.

Example

```
a5fd8e5b-38fd-4c65-beb0-7b9d0fef65c8
```

Sequential numeric identifiers should not be exposed.

---

# 18. Validation

Input validation occurs before business logic execution.

Validation examples

- Required fields
- Length limits
- Enum values
- UUID format
- Date format
- Business constraints

Validation failures return HTTP 422.

---

# 19. Idempotency

The following operations should be idempotent.

```
GET

PUT

DELETE
```

POST is generally not idempotent.

Where duplicate POST requests are possible (e.g., AI generation or imports), an `Idempotency-Key` header may be supported.

---

# 20. Authentication

All protected endpoints require authentication.

Example

```
Authorization

Bearer <JWT>
```

Anonymous access is only allowed for explicitly public endpoints.

---

# 21. Authorization

Authorization is enforced using RBAC.

Example

```
Policy

↓

Permission

↓

Endpoint
```

Every endpoint defines the required permission.

---

# 22. Versioning

API versioning uses the URL.

```
/api/v1
```

Breaking changes require:

```
/api/v2
```

Non-breaking changes remain within the same version.

---

# 23. Rate Limiting

Sensitive endpoints may enforce rate limits.

Examples

- Authentication
- AI Generation
- File Upload
- Import
- Export

Rate limits protect system stability and prevent abuse.

---

# 24. Audit

Important API operations generate audit events.

Examples

- Login
- Create Policy
- Publish Version
- Delete Policy
- AI Generation
- Role Assignment

Audit logging is handled by the application layer.

---

# 25. File Upload

File uploads use `multipart/form-data`.

Example

```
POST /api/v1/documents/import
```

Metadata should remain in JSON where possible.

---

# 26. Long-Running Operations

Operations that may take significant time should be asynchronous.

Examples

- AI Policy Generation
- Compliance Analysis
- Large Imports
- Report Generation

Typical flow

```
POST Request

↓

202 Accepted

↓

Task Created

↓

Client Polls Status

↓

Result Ready
```

---

# 27. API Documentation

All APIs must be documented using OpenAPI 3.x.

Documentation includes

- Summary
- Description
- Parameters
- Request Body
- Response Examples
- Error Codes
- Security Requirements

Swagger UI should be available in non-production environments.

---

# 28. Backward Compatibility

Existing fields must not change meaning.

Avoid

- Renaming fields
- Removing required fields
- Changing data types

Instead

- Add new optional fields
- Introduce new endpoints when necessary

---

# 29. Best Practices

Always

- Return meaningful HTTP status codes
- Validate all input
- Use consistent naming
- Keep endpoints resource-oriented
- Minimize payload size
- Document every endpoint
- Return predictable responses

Avoid

- Business logic in controllers
- Database-specific responses
- Exposing internal exceptions
- Breaking compatibility without versioning

---

# 30. Future Evolution

The API architecture is designed to support future capabilities including:

- GraphQL Gateway
- WebSocket Notifications
- Server-Sent Events (SSE)
- gRPC Internal Services
- Event-Driven Integrations
- Public Developer APIs

REST remains the primary external API style for AEGO.