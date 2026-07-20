# 02. Policy Lifecycle

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the lifecycle of a Policy within AEGO.

A Policy represents a governed business object.

Every Policy moves through a predefined set of lifecycle states.

These states determine:

- User permissions
- API behavior
- Version creation
- Approval workflow
- Audit logging
- AI capabilities

No component may bypass this lifecycle.

---

# 2. Lifecycle Overview

```

Draft

↓

In Review

↓

Approved

↓

Active

↓

Suspended

↓

Archived

```

A Policy may move backward only through controlled transitions.

---

# 3. Lifecycle States

## 3.1 Draft

Purpose

A new policy is being created.

Characteristics

- Editable
- AI may modify
- Rules may change
- Metadata may change

Allowed Actions

- Edit
- Delete
- Generate AI Rules
- Import Rules
- Save Draft
- Submit for Review

Forbidden

- Activate
- Deploy

---

## 3.2 In Review

Purpose

Policy is under business review.

Characteristics

- Read-only for normal users
- Reviewer comments allowed

Allowed Actions

- Review
- Approve
- Reject
- Request Changes

Forbidden

- Edit Rules
- Activate

---

## 3.3 Approved

Purpose

Policy passed business review.

Characteristics

Business approved

Not yet active

Allowed

- Activate
- Schedule Activation

Forbidden

- Edit

Editing creates a new Draft Version.

---

## 3.4 Active

Purpose

Production policy.

Characteristics

Enforced by DLP platform.

Allowed

- View
- Compare
- Clone
- Deactivate

Forbidden

- Edit
- Delete

---

## 3.5 Suspended

Purpose

Temporarily disabled.

Examples

Incident

Maintenance

False Positive Investigation

Allowed

- Resume
- Archive

Forbidden

- Edit

---

## 3.6 Archived

Purpose

Historical storage.

Characteristics

Read Only

Never executed.

Allowed

- Restore

Forbidden

- Edit
- Activate directly

Restoring always creates a new Draft Version.

---

# 4. State Transition Diagram

```

Draft

↓

Submit

↓

In Review

↓

Approve

↓

Approved

↓

Activate

↓

Active

↓

Suspend

↓

Suspended

↓

Archive

↓

Archived

```

Alternative

```

Review

↓

Reject

↓

Draft

```

Restore

```

Archived

↓

Restore

↓

Draft

(New Version)

```

---

# 5. State Transition Matrix

| Current | Action | Next |
|----------|---------|------|
| Draft | Submit | In Review |
| Draft | Delete | Deleted |
| Draft | Save | Draft |
| In Review | Approve | Approved |
| In Review | Reject | Draft |
| Approved | Activate | Active |
| Active | Suspend | Suspended |
| Active | Archive | Archived |
| Suspended | Resume | Active |
| Suspended | Archive | Archived |
| Archived | Restore | Draft |

---

# 6. Policy Version Lifecycle

Every Policy owns multiple Versions.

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

Only one Version may be Active.

---

# 7. Version Rules

Every structural change creates a new Version.

Structural changes include

- Rule Added
- Rule Deleted
- Condition Changed
- Action Changed
- Exception Changed
- Metadata affecting execution

Simple UI preferences do not create versions.

---

# 8. Version Status

Each Version has its own lifecycle.

Draft

↓

Approved

↓

Active

↓

Archived

Old versions never disappear.

---

# 9. Activation Rules

Only one Version may be Active.

Activating Version 5 automatically deactivates Version 4.

No manual cleanup required.

---

# 10. Restore Rules

Restoring Version 2 does NOT reactivate Version 2.

Instead

```

Version 2

↓

Clone

↓

Version 6

↓

Draft

```

History remains intact.

---

# 11. Editing Rules

| Status | Editable |
|----------|----------|
| Draft | Yes |
| In Review | No |
| Approved | No |
| Active | No |
| Suspended | No |
| Archived | No |

Editing non-Draft versions automatically creates:

New Draft Version

---

# 12. Approval Workflow

Draft

↓

Submit

↓

Reviewer Assigned

↓

Review

↓

Approve

↓

Activate

Approval requires

Reviewer

Timestamp

Decision

Comment

---

# 13. AI Behavior

AI is allowed

✓ Generate Rules

✓ Improve Rules

✓ Explain Policies

✓ Recommend Changes

✓ Detect Gaps

AI is NOT allowed

✗ Activate

✗ Approve

✗ Delete

✗ Archive

✗ Restore

Accepting AI suggestions always creates a new Draft Version.

---

# 14. Audit Requirements

Every transition generates an Audit Record.

Example

Draft

↓

Review

↓

Audit

Review Submitted

---

Approved

↓

Active

↓

Audit

Policy Activated

---

Archive

↓

Audit

Policy Archived

Audit records are immutable.

---

# 15. Notification Events

Notifications are generated for

Submit Review

Review Assigned

Approved

Rejected

Activated

Suspended

Archived

Restored

AI Recommendation Ready

---

# 16. Database Impact

Policy

stores

Business metadata

PolicyVersion

stores

Execution graph

Rule

stores

Logic

Condition

stores

WHEN

Action

stores

WHAT

Exception

stores

EXCEPT

---

# 17. API Impact

Typical APIs

POST /policies

POST /policies/{id}/submit

POST /policies/{id}/approve

POST /policies/{id}/activate

POST /policies/{id}/suspend

POST /policies/{id}/archive

POST /policies/{id}/restore

GET /policies/{id}/versions

GET /policies/{id}/history

---

# 18. Business Constraints

The following actions are prohibited

Activate Draft

Activate In Review

Edit Active

Edit Archived

Delete Approved

Delete Active

Delete Archived

Multiple Active Versions

AI Activating Policy

AI Approving Policy

---

# 19. Domain Invariants

These conditions must always remain true.

Exactly one Active Version.

Every Active Version belongs to one Active Policy.

Archived Policies are immutable.

Audit records are immutable.

Version numbers never decrease.

Restore creates a new Version.

Approval precedes Activation.

Violation of these invariants is considered a critical business defect.

---

# 20. Future Enhancements

Future lifecycle extensions may include

Scheduled Activation

Scheduled Expiration

Automatic Review Reminder

Approval Levels

Emergency Activation

Rollback Approval

Policy Expiration

Policy Deployment Tracking
