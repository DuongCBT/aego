# 06. Compliance API

**Project:** AEGO (AI Enterprise Governance Optimizer)

**Document Type:** Software Design Specification (SDS)

**Version:** 1.0

---

# 1. Purpose

This document defines the REST APIs used for Compliance Management.

The Compliance API provides capabilities to:

- Manage Regulations
- Browse Regulatory Requirements
- Manage Compliance Templates
- Perform Compliance Assessments
- Track Compliance Coverage
- Perform Gap Analysis
- Manage Compliance Evidence

The API is designed to be independent from any specific regulation.

---

# 2. Design Principles

The Compliance API follows:

- RESTful
- Stateless
- Versioned
- Organization-aware
- Readable
- Auditable

Every operation shall generate Audit Logs where appropriate.

---

# 3. Compliance Domain

```

Regulation

↓

Requirement

↓

Control

↓

Template

↓

Policy

↓

Assessment

↓

Evidence

↓

Compliance Score

```

---

# 4. List Regulations

GET

```
/api/v1/compliance/regulations
```

Description

Returns all supported regulations.

Query Parameters

```
page

size

country

status

keyword
```

Response

```json
{
  "items":[
    {
      "id":"...",
      "code":"PDPL",
      "name":"Vietnam Personal Data Protection Law",
      "version":"2025"
    }
  ]
}
```

---

# 5. Get Regulation

GET

```
/api/v1/compliance/regulations/{regulationId}
```

Returns regulation metadata.

---

# 6. List Requirements

GET

```
/api/v1/compliance/regulations/{regulationId}/requirements
```

Returns all requirements belonging to a regulation.

---

# 7. Get Requirement

GET

```
/api/v1/compliance/requirements/{requirementId}
```

Response includes

- Reference
- Description
- Priority
- Recommended Controls

---

# 8. List Compliance Controls

GET

```
/api/v1/compliance/controls
```

Query

```
category

severity

regulation

keyword
```

---

# 9. Get Control

GET

```
/api/v1/compliance/controls/{controlId}
```

Returns

- Description
- Related Requirements
- Templates
- Policies

---

# 10. List Compliance Templates

GET

```
/api/v1/compliance/templates
```

Query

```
industry

regulation

status

keyword
```

---

# 11. Get Template

GET

```
/api/v1/compliance/templates/{templateId}
```

Returns

- Metadata
- Rules
- Conditions
- Actions
- Covered Requirements

---

# 12. Apply Template

POST

```
/api/v1/compliance/templates/{templateId}/apply
```

Purpose

Create a Draft Policy from a Compliance Template.

Request

```json
{
  "policyName":"PDPL Protection Policy"
}
```

Response

```json
{
  "policyId":"...",
  "versionId":"..."
}
```

---

# 13. Compliance Mapping

GET

```
/api/v1/compliance/policies/{policyId}/mapping
```

Returns

```
Policy

↓

Requirement

↓

Control

↓

Regulation
```

Used for traceability.

---

# 14. Compliance Assessment

POST

```
/api/v1/compliance/assessments
```

Purpose

Create a new assessment.

Request

```json
{
  "organizationId":"..."
}
```

---

# 15. Assessment Result

GET

```
/api/v1/compliance/assessments/{assessmentId}
```

Returns

```json
{
    "score":91,
    "status":"PARTIALLY_COMPLIANT",
    "gaps":[]
}
```

---

# 16. Compliance Score

GET

```
/api/v1/compliance/score
```

Returns

```json
{
    "overall":91,
    "coveredRequirements":52,
    "missingRequirements":5
}
```

---

# 17. Compliance Coverage

GET

```
/api/v1/compliance/coverage
```

Returns

Coverage by

- Regulation
- Requirement
- Control
- Policy

---

# 18. Gap Analysis

POST

```
/api/v1/compliance/gap-analysis
```

Purpose

Compare

Current Policies

vs

Selected Regulation

Returns

- Missing Controls
- Missing Policies
- Recommendations

---

# 19. Evidence

GET

```
/api/v1/compliance/evidence
```

Returns

Available Evidence

Examples

Audit Logs

Policy

Approval

Configuration

Assessment Reports

---

# 20. Upload Evidence

POST

```
/api/v1/compliance/evidence
```

Supported

PDF

DOCX

PNG

JPEG

ZIP

---

# 21. Regulation Versions

GET

```
/api/v1/compliance/regulations/{id}/versions
```

Returns historical versions.

---

# 22. Compare Regulations

GET

```
/api/v1/compliance/regulations/compare
```

Query

```
fromVersion

toVersion
```

Returns

Added Requirements

Removed Requirements

Modified Requirements

---

# 23. Policy Traceability

GET

```
/api/v1/compliance/policies/{policyId}/traceability
```

Returns

```
Policy

↓

Version

↓

Rule

↓

Control

↓

Requirement

↓

Regulation
```

---

# 24. Dashboard Summary

GET

```
/api/v1/compliance/dashboard
```

Returns

```json
{
    "overallScore":92,
    "activePolicies":18,
    "templates":34,
    "highRiskGaps":2
}
```

---

# 25. Search Compliance

GET

```
/api/v1/compliance/search
```

Searches across

Regulations

Requirements

Controls

Templates

Policies

Evidence

---

# 26. Validation Rules

The backend validates

✓ Existing Regulation

✓ Existing Requirement

✓ Existing Control

✓ Existing Template

✓ Existing Policy

✓ Organization Ownership

✓ Permission

---

# 27. Error Codes

| Code | Description |
|------|-------------|
| COMP_001 | Regulation Not Found |
| COMP_002 | Requirement Not Found |
| COMP_003 | Template Not Found |
| COMP_004 | Assessment Not Found |
| COMP_005 | Evidence Missing |
| COMP_006 | Invalid Mapping |
| COMP_007 | Compliance Calculation Failed |
| COMP_008 | Permission Denied |
| COMP_009 | Organization Mismatch |

---

# 28. Permissions

| API | Permission |
|------|------------|
| View Regulations | compliance.read |
| View Requirements | compliance.read |
| Apply Template | policy.create |
| Perform Assessment | compliance.assess |
| View Assessment | compliance.read |
| Upload Evidence | compliance.write |
| Gap Analysis | compliance.assess |
| Dashboard | compliance.read |

---

# 29. Audit Events

The following actions generate Audit Logs.

- Regulation Viewed
- Template Applied
- Assessment Started
- Assessment Completed
- Gap Analysis Executed
- Evidence Uploaded
- Evidence Deleted
- Compliance Score Calculated

---

# 30. Business Constraints

The Compliance API shall never:

- Modify Regulations directly
- Delete Historical Assessments
- Change Compliance Scores manually
- Modify Evidence after submission
- Bypass Organization isolation
- Skip Audit Logging

---

# 31. Security Requirements

All endpoints require authentication.

Authorization shall be enforced by the backend.

Evidence uploads shall be scanned and validated.

Organizations shall only access their own compliance data.

---

# 32. Future APIs

Future releases may include:

- Automated Regulation Import
- Regulatory Change Notifications
- Continuous Compliance Monitoring
- Compliance Workflow
- External GRC Integration
- Executive Compliance Reporting
- AI-powered Regulatory Interpretation
- Multi-country Compliance Packs
