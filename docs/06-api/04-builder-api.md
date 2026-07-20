# 04. Builder API

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the REST APIs used by the Visual Policy Builder.

The Builder is responsible for:

- Loading Policy graphs
- Editing Policy Rules
- Managing Nodes
- Managing Connections
- Validating Policy graphs
- Saving Draft Versions

The Builder API is independent of any frontend framework.

---

# 2. Design Principles

The Builder API follows these principles:

- RESTful API
- Stateless
- JSON payload
- UUID identifiers
- Optimistic locking
- Version-aware editing
- Auto-save support

---

# 3. Builder Architecture

```

Frontend (React Flow)

↓

Builder API

↓

Policy Service

↓

Policy Version

↓

Rules

↓

Conditions

↓

Actions

↓

PostgreSQL

```

---

# 4. Builder Data Model

A Builder Graph consists of:

```

PolicyVersion

↓

Nodes

↓

Edges

```

Node Types

- Condition
- Action
- Exception
- Group
- AND
- OR

Edge Types

- Default
- True
- False
- Exception

---

# 5. Load Builder

GET

```
/api/v1/policies/{policyId}/builder
```

Description

Load the current editable Builder graph.

Response

```json
{
  "policyId": "...",
  "versionId": "...",
  "nodes": [],
  "edges": []
}
```

---

# 6. Load Specific Version

GET

```
/api/v1/policies/{policyId}/versions/{versionId}/builder
```

Returns Builder graph for a specific version.

Archived versions are read-only.

---

# 7. Create Draft Builder

POST

```
/api/v1/policies/{policyId}/builder
```

Creates a new editable Builder draft.

Response

```json
{
  "versionId":"..."
}
```

---

# 8. Save Builder

PUT

```
/api/v1/policies/{policyId}/builder
```

Request

```json
{
  "versionId":"...",
  "nodes":[...],
  "edges":[...]
}
```

Behavior

- Validate graph
- Update draft version
- Store audit log

Returns

```json
{
  "saved":true
}
```

---

# 9. Auto Save

POST

```
/api/v1/policies/{policyId}/builder/autosave
```

Purpose

Save draft automatically.

Called every few seconds while editing.

Returns

```json
{
  "saved":true,
  "timestamp":"..."
}
```

---

# 10. Validate Builder

POST

```
/api/v1/policies/{policyId}/builder/validate
```

Request

```json
{
  "nodes":[...],
  "edges":[...]
}
```

Response

```json
{
  "valid":false,
  "errors":[]
}
```

Validation checks

- Missing Action
- Missing Condition
- Circular graph
- Duplicate node
- Invalid connection
- Unreachable node

---

# 11. Publish Draft

POST

```
/api/v1/policies/{policyId}/builder/publish
```

Behavior

- Validate graph
- Freeze version
- Submit for Review

---

# 12. Clone Builder

POST

```
/api/v1/policies/{policyId}/builder/clone
```

Creates a new Draft Version from the current version.

---

# 13. Compare Builder Versions

GET

```
/api/v1/policies/{policyId}/builder/compare
```

Parameters

```
fromVersion

toVersion
```

Response

```json
{
  "addedNodes":[],
  "removedNodes":[],
  "changedNodes":[]
}
```

---

# 14. Restore Builder

POST

```
/api/v1/policies/{policyId}/builder/restore
```

Behavior

Restore selected version.

Creates a new Draft Version.

---

# 15. AI Generate Builder

POST

```
/api/v1/ai/builder/generate
```

Request

```json
{
  "prompt":"Block USB copy for HR"
}
```

Response

```json
{
  "nodes":[...],
  "edges":[...]
}
```

Generated graph is never stored automatically.

---

# 16. AI Explain Builder

POST

```
/api/v1/ai/builder/explain
```

Returns

- Rule explanation
- Execution flow
- Risk analysis

---

# 17. AI Improve Builder

POST

```
/api/v1/ai/builder/improve
```

Returns

Suggested:

- Rules
- Conditions
- Actions
- Optimizations

---

# 18. Import Builder

POST

```
/api/v1/policies/import
```

Supported

JSON

Future

YAML

XML

---

# 19. Export Builder

GET

```
/api/v1/policies/{policyId}/export
```

Supported

JSON

PDF

CSV

---

# 20. Builder Validation Rules

The backend validates:

✓ Every Rule has Action

✓ Every Rule has Condition

✓ Connected graph

✓ No cycles

✓ No duplicate IDs

✓ Valid operators

✓ Valid actions

✓ Valid references

---

# 21. Node Schema

Example

```json
{
  "id":"node-1",
  "type":"condition",
  "position":{
      "x":100,
      "y":200
  },
  "data":{
      "field":"classification",
      "operator":"equals",
      "value":"Sensitive"
  }
}
```

---

# 22. Edge Schema

```json
{
  "id":"edge-1",
  "source":"node-1",
  "target":"node-2",
  "type":"default"
}
```

---

# 23. Error Codes

| Code | Description |
|------|-------------|
| BUILDER_001 | Invalid Node |
| BUILDER_002 | Invalid Edge |
| BUILDER_003 | Missing Action |
| BUILDER_004 | Missing Condition |
| BUILDER_005 | Circular Graph |
| BUILDER_006 | Duplicate Node |
| BUILDER_007 | Version Locked |
| BUILDER_008 | Policy Archived |
| BUILDER_009 | Permission Denied |

---

# 24. Permissions

| Action | Required Permission |
|---------|---------------------|
| View Builder | policy.read |
| Edit Builder | policy.update |
| Validate Builder | policy.update |
| Publish Builder | policy.review |
| Restore Builder | policy.restore |
| Export Builder | policy.export |

---

# 25. Audit Events

Every Builder operation generates an Audit Log.

Examples

Builder Opened

Builder Saved

Builder Published

Builder Restored

AI Generated Graph

AI Recommendation Accepted

---

# 26. Business Constraints

The Builder API shall never:

- Modify Published Versions
- Modify Archived Versions
- Create multiple Active Versions
- Skip validation
- Skip audit logging
- Persist AI-generated content without user confirmation

---

# 27. Future APIs

Future releases may include:

- Real-time collaborative editing
- WebSocket synchronization
- Builder comments
- Rule annotations
- AI pair-programming mode
- Conflict resolution
- Live execution simulator
- Policy impact analysis
