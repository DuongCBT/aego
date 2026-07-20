# 03. Business Rules

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the business rules governing the AEGO platform.

Business rules represent the constraints, policies, and domain logic that every component of the system must enforce.

These rules are independent of the implementation technology and must remain consistent across:

- Frontend
- Backend
- Database
- AI Services
- APIs

Business rules take precedence over implementation details.

---

# 2. Business Principles

The platform follows five core principles:

1. AI assists humans but never replaces decision making.
2. Every policy must be traceable.
3. Every modification must be auditable.
4. Regulations are translated into reusable policy templates.
5. Business logic belongs to the backend.

---

# 3. Organization Rules

BR-ORG-001

Every Policy belongs to exactly one Organization.

---

BR-ORG-002

Organizations are completely isolated.

No data may be shared between organizations unless explicitly configured.

---

BR-ORG-003

Users only access data belonging to their organization.

---

BR-ORG-004

Audit Logs are organization specific.

---

# 4. User Rules

BR-USER-001

Every User must belong to one Organization.

---

BR-USER-002

A User may have multiple Roles.

---

BR-USER-003

Permissions are assigned through Roles.

Direct permission assignment is prohibited.

---

BR-USER-004

Disabled users cannot authenticate.

---

BR-USER-005

Deleted users remain referenced in historical records.

---

# 5. Policy Rules

BR-POLICY-001

Every Policy must have:

- Name
- Description
- Category
- Severity
- Status

---

BR-POLICY-002

Policy names must be unique within the same organization.

---

BR-POLICY-003

Policies cannot exist without at least one Version.

---

BR-POLICY-004

Every Policy has exactly one current working version.

---

BR-POLICY-005

Published Policies cannot be edited directly.

---

BR-POLICY-006

Archived Policies are read-only.

---

BR-POLICY-007

Only one Version of a Policy may be Active.

---

BR-POLICY-008

Only Approved Policies may become Active.

---

BR-POLICY-009

Deleting a Policy performs a Soft Delete.

Historical information must remain available.

---

# 6. Policy Version Rules

BR-VERSION-001

Every structural modification creates a new Version.

Examples:

- Rule added
- Rule removed
- Condition changed
- Action changed
- Exception changed

---

BR-VERSION-002

Versions are immutable after publication.

---

BR-VERSION-003

Version numbers increase sequentially.

Example

1.0

1.1

1.2

2.0

---

BR-VERSION-004

Previous versions may never be overwritten.

---

BR-VERSION-005

Restoring a Version creates a new Version.

The original Version remains unchanged.

---

BR-VERSION-006

Version comparison must be supported.

---

# 7. Rule Rules

BR-RULE-001

Every Rule belongs to one Policy Version.

---

BR-RULE-002

Rules cannot exist independently.

---

BR-RULE-003

Every Rule must contain at least:

One Condition

One Action

---

BR-RULE-004

Rules may contain zero or more Exceptions.

---

BR-RULE-005

Rules must execute deterministically.

Execution order shall not depend on UI position.

---

BR-RULE-006

Circular references are prohibited.

---

# 8. Condition Rules

Conditions define WHEN a rule applies.

Examples

File Type

Classification

Department

Country

Device

Application

Destination

User Group

---

Every Condition shall define:

Operator

Value

Data Type

---

Nested conditions are allowed.

---

# 9. Action Rules

Actions define WHAT happens.

Supported actions include:

Allow

Block

Notify

Encrypt

Quarantine

Require Approval

Log

---

Every Rule must include at least one Action.

---

# 10. Exception Rules

Exceptions override Conditions.

Exceptions only affect the Rule they belong to.

Exceptions cannot reference other Rules.

---

# 11. Policy Builder Rules

The Builder represents a Policy graph.

The graph must always remain valid.

---

The Builder shall reject:

Disconnected nodes

Invalid links

Circular graphs

Missing Actions

Missing Conditions

---

Deleting a node automatically removes its relationships.

---

# 12. AI Rules

BR-AI-001

AI generates recommendations.

Users make decisions.

---

BR-AI-002

AI cannot:

Activate Policies

Delete Policies

Approve Policies

Modify Audit Logs

Assign Permissions

---

BR-AI-003

Every AI recommendation must include:

Reason

Confidence Score

Referenced Regulation

Suggested Change

---

BR-AI-004

AI output is considered Draft until accepted.

---

BR-AI-005

Accepting AI output creates a new Policy Version.

---

# 13. Compliance Rules

Compliance Templates are reusable.

Using a Template creates a copy.

The original Template remains unchanged.

---

Regulations are never edited by end users.

---

One Regulation may map to many Templates.

---

One Template may satisfy multiple Regulations.

---

# 14. Approval Rules

Every Policy follows:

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

Only authorized reviewers may approve.

---

Rejected Policies return to Draft.

---

Every approval requires:

Reviewer

Timestamp

Decision

Comment

---

# 15. Audit Rules

Every critical business action shall be audited.

Examples:

Policy Created

Policy Updated

Version Restored

Policy Activated

AI Recommendation Accepted

User Login

Permission Changed

---

Audit records are immutable.

Audit records cannot be deleted.

---

# 16. Search Rules

Users search only data they have permission to access.

Archived data remains searchable.

Deleted data is excluded.

---

# 17. Notification Rules

Notifications are generated when:

Approval Requested

Approval Completed

Policy Activated

AI Generation Completed

Version Restored

---

Notifications do not change business state.

---

# 18. Security Rules

Authorization is always enforced on the backend.

Frontend permissions are advisory only.

---

Sensitive information shall never appear in logs.

---

Only authenticated users may access APIs.

---

# 19. Version Control Rules

Every change records:

User

Timestamp

Previous Value

New Value

Reason

---

Rollback never removes history.

Rollback creates a new Version.

---

# 20. Data Integrity Rules

The following relationships are mandatory:

Organization

↓

Policy

↓

Policy Version

↓

Rule

↓

Condition

↓

Action

↓

Exception

---

Deleting a parent entity shall never leave orphan records.

---

Database transactions shall maintain consistency.

---

# 21. AI Explainability Rules

Every AI-generated output must be explainable.

The explanation shall include:

Business reasoning

Referenced regulation

Confidence score

Expected impact

---

# 22. Import / Export Rules

Imported Policies must be validated.

Invalid Policies cannot be imported.

Exported Policies are read-only snapshots.

---

# 23. Business Constraints

The following actions are prohibited:

Multiple Active Versions

Editing Published Versions

Deleting Audit Logs

AI Approving Policies

AI Activating Policies

Users bypassing Approval Workflow

Policies without Rules

Rules without Actions

Rules without Conditions

---

# 24. Domain Invariants

The following conditions must always be true.

Exactly one Active Version per Policy.

Every Rule belongs to one Policy Version.

Every Policy belongs to one Organization.

Every Audit Record is immutable.

Every AI Recommendation is reviewable.

Every Approval is auditable.

Every Version is immutable after publication.

Violating any invariant is considered a system defect.

---

# 25. Backend Implementation Notes

The backend must enforce all Business Rules.

Frontend validation is optional and intended only to improve user experience.

No Business Rule may rely solely on frontend validation.

Business Rules shall be implemented within the Service Layer.

Controllers must never implement Business Rules.

Repositories must never implement Business Rules.

---

# 26. Impact on Database Design

These rules require the database to support:

- Versioned Policy storage
- Immutable audit records
- Soft delete
- Foreign key constraints
- Transaction support
- Optimistic locking (future)
- Historical data preservation

---

# 27. Impact on AI Services

AI services must:

Generate recommendations only.

Never mutate production data directly.

Always require explicit user confirmation.

Every accepted AI recommendation shall create a new Policy Version.

---