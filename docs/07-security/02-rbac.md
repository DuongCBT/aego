# 02. Role-Based Access Control (RBAC)

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the Role-Based Access Control (RBAC) model for AEGO.

RBAC ensures that users can only access the resources and perform the actions explicitly permitted by their assigned roles.

Authorization is enforced by the Backend API.

Frontend permissions are used only to improve user experience and shall never be considered a security boundary.

---

# 2. Objectives

The RBAC model shall:

- Protect organizational data
- Enforce least privilege
- Support enterprise governance
- Simplify permission management
- Support future custom roles

---

# 3. Authorization Model

AEGO uses **Role-Based Access Control (RBAC)**.

```
User
    │
    ▼
Role
    │
    ▼
Permission
    │
    ▼
Protected Resource
```

Rules:

- Users receive permissions through Roles.
- Permissions are never assigned directly to Users.
- Authorization is evaluated on every API request.

---

# 4. Core Concepts

## User

Represents an authenticated person.

Examples:

- Compliance Officer
- Security Engineer
- Reviewer
- Administrator

---

## Role

A collection of permissions.

Examples:

- System Administrator
- Organization Administrator
- Compliance Officer
- Security Engineer
- Reviewer
- Auditor
- Viewer

---

## Permission

Represents one executable action.

Examples:

```
policy.read
policy.create
policy.update
policy.delete
```

---

## Resource

Protected business object.

Examples:

- Policy
- Policy Version
- Builder
- Regulation
- Template
- Assessment
- AI Chat
- Audit Log

---

# 5. Built-in Roles

## System Administrator

Responsibilities

- Manage platform
- Manage organizations
- Manage system settings
- View all organizations

---

## Organization Administrator

Responsibilities

- Manage organization settings
- Manage users
- Assign roles
- Configure integrations

---

## Compliance Officer

Responsibilities

- Create policies
- Manage compliance templates
- Submit policies for review
- Review AI recommendations

---

## Security Engineer

Responsibilities

- Design DLP rules
- Use Policy Builder
- Test policies
- Improve technical implementation

---

## Reviewer

Responsibilities

- Review policies
- Approve or reject policies
- Comment on policy versions

---

## Auditor

Responsibilities

- View audit logs
- View policy history
- Export compliance reports

Cannot modify production data.

---

## Viewer

Responsibilities

Read-only access.

---

# 6. Permission Categories

Permissions are grouped by domain.

```
policy.*

builder.*

version.*

approval.*

compliance.*

ai.*

audit.*

user.*

organization.*

system.*
```

---

# 7. Policy Permissions

| Permission | Description |
|------------|-------------|
| policy.read | View policies |
| policy.create | Create policies |
| policy.update | Edit draft policies |
| policy.delete | Soft delete draft policies |
| policy.activate | Activate approved policies |
| policy.archive | Archive policies |
| policy.export | Export policies |

---

# 8. Policy Version Permissions

| Permission | Description |
|------------|-------------|
| version.read | View versions |
| version.compare | Compare versions |
| version.restore | Restore historical version |
| version.publish | Publish draft version |

---

# 9. Builder Permissions

| Permission | Description |
|------------|-------------|
| builder.read | View Builder |
| builder.edit | Edit Builder |
| builder.validate | Validate graph |
| builder.publish | Submit Builder changes |
| builder.import | Import Builder |
| builder.export | Export Builder |

---

# 10. Approval Permissions

| Permission | Description |
|------------|-------------|
| approval.read | View approval requests |
| approval.submit | Submit for review |
| approval.approve | Approve policy |
| approval.reject | Reject policy |

---

# 11. Compliance Permissions

| Permission | Description |
|------------|-------------|
| compliance.read | View compliance information |
| compliance.template.apply | Apply templates |
| compliance.assessment.create | Create assessments |
| compliance.assessment.read | View assessments |
| compliance.gap.analyze | Perform gap analysis |

---

# 12. AI Permissions

| Permission | Description |
|------------|-------------|
| ai.chat | Chat with AI |
| ai.generate | Generate policies |
| ai.improve | Improve policy |
| ai.explain | Explain regulations |
| ai.gap | AI gap analysis |

---

# 13. Audit Permissions

| Permission | Description |
|------------|-------------|
| audit.read | View audit logs |
| audit.export | Export audit logs |

---

# 14. User Permissions

| Permission | Description |
|------------|-------------|
| user.read | View users |
| user.create | Create users |
| user.update | Update users |
| user.disable | Disable users |
| user.delete | Delete users |

---

# 15. Organization Permissions

| Permission | Description |
|------------|-------------|
| organization.read | View organization |
| organization.update | Update organization |
| organization.settings | Manage settings |

---

# 16. System Permissions

Reserved for System Administrator.

Examples

```
system.settings

system.logs

system.metrics

system.organization.manage

system.role.manage
```

---

# 17. Role Permission Matrix

| Permission | Sys Admin | Org Admin | Compliance | Security | Reviewer | Auditor | Viewer |
|------------|-----------|-----------|------------|----------|----------|----------|--------|
| policy.read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| policy.create | ✓ | ✓ | ✓ | ✓ | | | |
| policy.update | ✓ | ✓ | ✓ | ✓ | | | |
| policy.activate | ✓ | ✓ | | | ✓ | | |
| builder.edit | ✓ | | | ✓ | | | |
| approval.approve | ✓ | | | | ✓ | | |
| audit.read | ✓ | ✓ | | | | ✓ | |
| ai.chat | ✓ | ✓ | ✓ | ✓ | ✓ | | |
| compliance.read | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

---

# 18. Authorization Flow

```
Client Request
        │
        ▼
Authentication (JWT)
        │
        ▼
Load User
        │
        ▼
Load Roles
        │
        ▼
Load Permissions
        │
        ▼
Policy Enforcement
        │
        ▼
Business Logic
```

---

# 19. Resource Ownership

Users may only access resources belonging to their organization.

```
Organization A
    ├── Users
    ├── Policies
    └── Audit Logs

Organization B
    ├── Users
    ├── Policies
    └── Audit Logs
```

Cross-organization access is prohibited unless explicitly supported for platform administrators.

---

# 20. API Authorization

Every protected endpoint shall declare required permissions.

Example

```
GET /api/v1/policies

Permission

policy.read
```

```
POST /api/v1/policies

Permission

policy.create
```

Authorization shall be validated before business logic executes.

---

# 21. Business Rules

- A user must belong to exactly one Organization.
- A user may have multiple Roles.
- A Role may contain multiple Permissions.
- Permissions are immutable system identifiers.
- Built-in roles cannot be deleted.
- Role changes take effect immediately after token refresh.
- Authorization decisions shall be logged.

---

# 22. Audit Requirements

The following events generate Audit Logs:

- User login
- User logout
- Role assignment
- Role removal
- Permission denied
- Permission granted
- Organization switch
- Privileged operations

Audit records shall include:

- User ID
- Organization ID
- Roles
- Permission evaluated
- Resource
- Timestamp
- Result (Allowed / Denied)

---

# 23. Security Constraints

The system shall never:

- Trust frontend permissions
- Allow privilege escalation
- Allow access without authentication
- Expose another organization's data
- Cache authorization decisions across users
- Modify roles without authorization

---

# 24. Future Enhancements

Future releases may support:

- Custom Roles
- Attribute-Based Access Control (ABAC)
- Time-based permissions
- Delegated administration
- Temporary permissions
- Approval-based privilege elevation
- External Identity Providers (Azure AD, Okta, Keycloak)
- SCIM user provisioning

---

# 25. Implementation Guidelines

Backend implementation shall include:

- JWT Authentication Middleware
- Permission Middleware / Dependency
- Role Service
- Permission Service
- Authorization Policy Engine
- Audit Logging

Authorization shall be enforced in the Service Layer and verified before executing business logic.
