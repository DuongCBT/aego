# Database Migration Strategy

# 1. Purpose

This document defines the database migration strategy for AEGO.

Migration ensures that database changes are:

- Repeatable
- Version-controlled
- Traceable
- Automated
- Backward compatible
- Safe for production deployment

AEGO uses different migration strategies for PostgreSQL and MongoDB.

---

# 2. Database Architecture

```
                AEGO

                   │

      ┌────────────┴────────────┐

      │                         │

 PostgreSQL                 MongoDB

 Flyway Migration      Schema Versioning
```

---

# 3. PostgreSQL Migration

PostgreSQL schema changes are managed using Flyway.

Responsibilities include:

- Create tables
- Modify tables
- Create indexes
- Add constraints
- Seed reference data
- Update database version

All relational schema changes must go through Flyway.

Manual schema modifications are prohibited.

---

# 4. Migration Naming Convention

Migration files follow the Flyway naming convention.

```
V1__initial_schema.sql

V2__create_policy_tables.sql

V3__add_compliance_tables.sql

V4__create_audit_tables.sql

V5__add_indexes.sql
```

Rules

- Prefix with `V`
- Sequential version numbers
- Use descriptive names
- One logical change per migration

---

# 5. Migration Structure

Each migration should contain only one logical change.

Examples

Good

```
Create Policy Table
```

Good

```
Add Audit Indexes
```

Avoid

```
Create Tables

Add Columns

Insert Data

Delete Columns

Create Indexes

All inside one migration
```

---

# 6. Migration Types

Typical migration categories

- Initial schema
- New tables
- Column changes
- Constraints
- Indexes
- Seed data
- Data correction

Each migration should have a single responsibility.

---

# 7. Backward Compatibility

Schema changes should remain backward compatible whenever possible.

Preferred sequence

```
Add Column

↓

Deploy Application

↓

Populate Data

↓

Remove Legacy Column
```

Avoid breaking existing application versions.

---

# 8. Rollback Strategy

Flyway does not automatically rollback migrations.

Rollback is achieved through:

- Restore database backup
- Forward migration
- Hotfix migration

Migration files should never be modified after execution.

---

# 9. Seed Data

Reference data may be inserted during migrations.

Examples

- Roles
- Permissions
- Compliance Frameworks
- Default Workspace
- System Settings

Business data must never be inserted through migrations.

---

# 10. Production Deployment

Deployment order

```
Backup

↓

Run Flyway

↓

Verify Schema

↓

Deploy Application

↓

Health Check
```

Application startup should fail if migrations are incomplete.

---

# 11. MongoDB Strategy

MongoDB collections do not use SQL migrations.

Instead,

documents evolve using schema versioning.

Example

```
Document

↓

schemaVersion = 1

↓

schemaVersion = 2

↓

schemaVersion = 3
```

The application upgrades documents when necessary.

---

# 12. Document Version

Every major document should include

```
schemaVersion
```

Example

```json
{
  "_id": "...",
  "schemaVersion": 3,
  "builder": {},
  "nodes": [],
  "edges": []
}
```

Schema version allows backward compatibility.

---

# 13. Schema Evolution

Document evolution should follow

```
Old Document

↓

Read

↓

Transform

↓

Save

↓

Latest Schema
```

Transformation should occur inside the application layer.

---

# 14. Data Migration

Large MongoDB migrations should execute through dedicated migration jobs.

Examples

- Rename fields
- Split documents
- Merge structures
- Add required properties

Avoid modifying every document during application startup.

---

# 15. Migration Logging

Every migration should record

- Migration version
- Execution time
- Status
- Duration
- Environment

Migration failures must be logged.

---

# 16. Validation

After each migration

Validate

- Tables
- Columns
- Constraints
- Indexes
- Foreign Keys

For MongoDB

Validate

- Schema Version
- Required Fields
- Document Integrity

---

# 17. Data Integrity

Migration must never leave the database in an inconsistent state.

Examples

Good

```
Create Table

↓

Insert Reference Data

↓

Create Foreign Keys
```

Avoid

```
Create Foreign Keys

↓

Insert Invalid Data
```

---

# 18. Migration Testing

Every migration should be tested against

- Empty database
- Existing production snapshot
- Previous application version

Migration testing should be automated.

---

# 19. Development Workflow

Typical workflow

```
Create Feature

↓

Update Entity

↓

Create Migration

↓

Run Migration

↓

Test

↓

Commit
```

Entity changes must always be accompanied by migrations.

---

# 20. Production Rules

Never

- Edit executed migrations
- Delete executed migrations
- Reorder migrations
- Rename executed migrations

Always create a new migration.

---

# 21. Migration Review Checklist

Before merging

Verify

- Naming convention
- Constraints
- Foreign keys
- Indexes
- Backward compatibility
- Rollback strategy
- Test execution

Database review is mandatory.

---

# 22. Recovery Strategy

If migration fails

```
Stop Deployment

↓

Investigate

↓

Restore Backup

↓

Apply Fix

↓

Redeploy
```

Never continue deployment after a failed migration.

---

# 23. Future Evolution

The migration strategy is designed to support

- Multi-tenant databases
- Database partitioning
- Online schema changes
- Zero-downtime deployment
- Automated data migration
- Multi-region deployment

Migration practices should evolve without compromising data integrity.