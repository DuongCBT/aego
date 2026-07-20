# 02. Non-Functional Requirements

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Requirements Specification (SRS)

**Version:** 1.0

---

# 1. Purpose

This document defines the non-functional requirements of AEGO.

Unlike functional requirements, these requirements describe **how** the system must operate rather than **what** the system must do.

These requirements influence architecture, infrastructure, scalability, security, maintainability, and operational quality.

---

# 2. Quality Attributes

The platform shall satisfy the following quality attributes:

| Attribute | Priority |
|------------|----------|
| Security | Critical |
| Availability | Critical |
| Performance | High |
| Scalability | High |
| Reliability | High |
| Maintainability | High |
| Extensibility | High |
| Auditability | Critical |
| Usability | High |
| Observability | High |

---

# 3. Performance Requirements

## NFR-PERF-001

The system shall return standard API responses within:

- Read operations: ≤ 300 ms
- Write operations: ≤ 800 ms

under normal operating conditions.

---

## NFR-PERF-002

AI-related operations shall provide progress status if execution exceeds 3 seconds.

---

## NFR-PERF-003

The system shall support server-side pagination for all large datasets.

---

## NFR-PERF-004

Search operations shall return the first page of results within 2 seconds.

---

## NFR-PERF-005

Dashboard statistics shall be cached when appropriate.

---

## NFR-PERF-006

Expensive calculations shall execute asynchronously whenever possible.

---

# 4. Scalability

The architecture shall support horizontal scaling.

Examples include:

- Multiple API servers
- Multiple AI workers
- Multiple background workers

No business logic shall depend on server-local memory.

---

## Stateless API

Backend services shall remain stateless.

User sessions shall not be stored in application memory.

---

## Background Jobs

Long-running tasks shall execute outside HTTP request processing.

Examples:

- AI generation
- PDF export
- Report generation
- Email delivery

---

# 5. Availability

Target availability:

99.9%

Planned maintenance shall not require database modifications that cause data loss.

---

# 6. Reliability

The platform shall:

- Recover from transient failures.
- Retry recoverable operations.
- Prevent partial database updates.

Database transactions shall guarantee consistency.

---

# 7. Security

Security is the highest priority.

---

## Authentication

Support:

- JWT
- Refresh Token

Future:

- SSO
- OAuth2
- OpenID Connect

---

## Authorization

Role-Based Access Control (RBAC)

Every API shall verify permissions.

Authorization shall never rely solely on frontend validation.

---

## Password Policy

Passwords shall:

Minimum length:

12 characters

Contain:

Uppercase

Lowercase

Number

Special character

Passwords shall never be stored in plaintext.

---

## Encryption

Sensitive information shall be encrypted.

Transport:

HTTPS only

Passwords:

bcrypt

Secrets:

Environment Variables

---

## SQL Injection

All database queries shall use parameterized statements.

---

## Cross Site Scripting

All user-generated content shall be sanitized before rendering.

---

## Cross Site Request Forgery

Future browser authentication shall implement CSRF protection.

---

## Rate Limiting

Authentication endpoints shall be rate limited.

---

## Secrets

Secrets shall never exist inside source code.

Secrets shall be managed through environment configuration.

---

# 8. Data Integrity

Every business operation shall maintain database consistency.

Examples:

Policy Version

↓

Rules

↓

Conditions

↓

Actions

shall be created within one transaction whenever appropriate.

---

# 9. Data Consistency

The system shall prevent:

Duplicate active versions

Orphan records

Broken references

Invalid relationships

---

# 10. Auditability

Every business-critical action shall be recorded.

Examples:

Login

Logout

Policy Creation

Policy Activation

AI Generation

Approval

Permission Changes

---

Audit records shall be immutable.

---

# 11. Maintainability

The system shall follow:

Layered Architecture

Repository Pattern

Service Layer Pattern

Dependency Injection where appropriate

Business logic shall never exist inside controllers.

---

## Code Organization

Every business module shall contain:

Controller

Service

Repository

DTO

Validation

Routes

Tests

---

# 12. Extensibility

The platform shall support future integration with:

Microsoft Purview

Google Workspace

Symantec DLP

Forcepoint DLP

Microsoft Entra ID

LDAP

Additional AI providers

without major architecture changes.

---

# 13. Configurability

The following shall be configurable:

AI Provider

Authentication

SMTP

Notification

Organization Settings

Branding

Feature Flags

Timeouts

---

# 14. Logging

The platform shall maintain:

Application Log

Security Log

Audit Log

AI Log

Error Log

Logs shall contain:

Timestamp

Request ID

User ID

Organization ID

Severity

Module

---

Sensitive data shall never be written into logs.

---

# 15. Monitoring

The platform shall expose operational metrics.

Examples:

API latency

Database latency

AI latency

CPU

Memory

Disk

Background Jobs

Queue Size

---

# 16. Error Handling

Every error shall return a structured response.

Example:

{
    "code": "POLICY_NOT_FOUND",
    "message": "Policy does not exist.",
    "details": [],
    "traceId": "..."
}

Internal exceptions shall never be exposed.

---

# 17. API Quality

REST API shall support:

Pagination

Sorting

Filtering

Versioning

Validation

Meaningful HTTP Status Codes

Consistent naming

---

# 18. Database Requirements

Database:

PostgreSQL

---

Primary Keys

UUID

---

Every table shall include:

id

created_at

updated_at

created_by

updated_by

---

Optional

deleted_at

deleted_by

---

Foreign Keys

Required

---

Indexes

Required on:

Foreign Keys

Frequently searched columns

Status

Created Date

---

# 19. Backup

The platform shall support:

Daily backup

Point-in-time recovery

Disaster recovery procedures

---

# 20. AI Requirements

AI shall:

Generate policies

Explain regulations

Recommend improvements

Detect missing controls

Generate rule suggestions

---

AI shall NOT:

Activate policy

Delete policy

Approve workflow

Modify audit logs

---

Every AI recommendation shall include:

Confidence Score

Explanation

Supporting Regulation

Suggested Action

---

# 21. Compliance

The platform shall support:

Vietnam PDPL

ISO 27001

NIST Cybersecurity Framework

Future regulations shall be extensible through configuration.

---

# 22. Internationalization

Architecture shall support:

Multiple languages

Multiple time zones

Localized date formatting

Unicode

---

# 23. Browser Support

Latest versions of:

Chrome

Microsoft Edge

Firefox

Safari

---

# 24. Accessibility

The UI should follow WCAG 2.1 AA guidelines where practical.

Examples:

Keyboard navigation

Screen reader support

Color contrast

Visible focus indicators

---

# 25. Testing Requirements

Every business module shall include:

Unit Tests

Integration Tests

API Tests

Critical workflows shall include End-to-End tests.

---

Target coverage:

Business Logic

≥ 80%

---

# 26. Documentation Requirements

Every new feature shall update:

API Documentation

Database Documentation

Architecture Documentation

Business Rules (if changed)

---

Documentation is considered part of the deliverable.

---

# 27. Coding Standards

The project shall use:

TypeScript Strict Mode

ESLint

Prettier

Consistent naming conventions

Reusable components

Small functions

Strong typing

---

# 28. Deployment

Target deployment architecture:

Browser

↓

Frontend (React)

↓

API Gateway / Reverse Proxy

↓

Backend API

↓

Background Worker

↓

PostgreSQL

↓

LLM Provider

↓

Object Storage

---

Deployment shall support:

Docker

Docker Compose

Future Kubernetes deployment

---

# 29. Disaster Recovery

The platform shall support:

Database restoration

Configuration restoration

Audit preservation

Policy version restoration

---

# 30. Definition of Quality

A feature shall not be considered complete unless:

✓ Functional requirements implemented

✓ Business rules validated

✓ Permission verified

✓ Audit logging enabled

✓ API documented

✓ Unit tests passing

✓ Integration tests passing

✓ Security requirements satisfied

✓ Performance targets achieved

✓ Documentation updated

---

# 31. Architecture Constraints

The following rules are mandatory:

- Controllers shall contain no business logic.
- Services may communicate with multiple repositories.
- Repositories shall not communicate with other repositories.
- Frontend shall never access the database directly.
- AI outputs shall never be persisted without explicit user confirmation.
- Every policy modification shall create a new version.
- Audit records shall never be modified or deleted.

Violation of these constraints is considered an architectural defect.
