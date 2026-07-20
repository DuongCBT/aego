# Folder Structure

# 1. Purpose

This document defines the recommended folder structure for the AEGO project.

The objectives are to:

- Maintain consistency across the codebase
- Improve discoverability
- Support modular development
- Follow Clean Architecture principles
- Simplify long-term maintenance

All contributors should follow this structure unless an approved Architecture Decision Record (ADR) specifies otherwise.

---

# 2. Project Structure

```
AEGO/

├── backend/
├── frontend/
├── docs/
├── prompts/
├── infrastructure/
├── scripts/
├── tests/
├── .github/
├── docker/
├── README.md
└── CLAUDE.md
```

---

# 3. Backend Structure

The backend follows Clean Architecture.

```
backend/

├── app/
│
├── api/
│   ├── dependencies/
│   ├── middleware/
│   ├── routers/
│   └── schemas/
│
├── application/
│   ├── commands/
│   ├── queries/
│   ├── dto/
│   ├── services/
│   └── use_cases/
│
├── domain/
│   ├── entities/
│   ├── repositories/
│   ├── services/
│   ├── value_objects/
│   ├── events/
│   ├── exceptions/
│   └── policies/
│
├── infrastructure/
│   ├── database/
│   │   ├── postgres/
│   │   ├── mongodb/
│   │   └── migrations/
│   │
│   ├── repositories/
│   ├── ai/
│   ├── storage/
│   ├── cache/
│   └── security/
│
├── config/
├── shared/
├── main.py
└── pyproject.toml
```

---

# 4. Backend Folder Responsibilities

## api

Responsible for:

- HTTP endpoints
- Request validation
- Response serialization
- Authentication middleware

Contains no business logic.

---

## application

Responsible for:

- Use cases
- Commands
- Queries
- Application services
- Transaction coordination

Coordinates business workflows.

---

## domain

Responsible for:

- Business entities
- Domain services
- Business rules
- Repository interfaces
- Value objects

Has no framework dependencies.

---

## infrastructure

Responsible for:

- PostgreSQL
- MongoDB
- AI providers
- External APIs
- File storage
- Repository implementations

Implements infrastructure concerns only.

---

## shared

Contains reusable utilities.

Examples:

- Constants
- Exceptions
- Helpers
- Common utilities

Avoid placing business logic here.

---

# 5. Frontend Structure

The frontend follows a Feature-Sliced Design (FSD)-inspired architecture.

```
frontend/

├── public/
├── src/
│
├── app/
│
├── pages/
│
├── widgets/
│
├── features/
│
├── entities/
│
├── shared/
│   ├── api/
│   ├── ui/
│   ├── hooks/
│   ├── utils/
│   ├── constants/
│   ├── types/
│   ├── icons/
│   └── assets/
│
├── layouts/
├── routes/
├── providers/
├── styles/
└── main.tsx
```

---

# 6. Frontend Layer Responsibilities

## app

Application bootstrap.

Contains:

- Providers
- Theme
- Global configuration

---

## pages

Represents route-level pages.

Examples:

- Policy List
- Policy Details
- Builder
- Compliance Dashboard

Pages compose features and widgets.

---

## widgets

Large reusable UI blocks.

Examples:

- Policy Table
- AI Chat Panel
- Builder Canvas
- Compliance Summary

Widgets combine multiple features.

---

## features

Business capabilities.

Examples:

- Create Policy
- Publish Policy
- Generate with AI
- Compare Versions
- Import Policy

Each feature should be independently reusable.

---

## entities

Business entity representations.

Examples:

- Policy
- Policy Version
- User
- Workspace
- Compliance Framework

Contains entity-specific UI, hooks, and types.

---

## shared

Contains reusable code.

Examples:

- Buttons
- Dialogs
- API client
- Utility functions
- Common hooks
- Theme

Must remain business-agnostic.

---

# 7. API Client Structure

```
shared/

    api/

        client.ts

        auth.ts

        policyApi.ts

        builderApi.ts

        aiApi.ts

        complianceApi.ts
```

Components should never call `fetch()` directly.

---

# 8. Feature Structure

Example:

```
features/

    create-policy/

        api/

        components/

        hooks/

        types/

        utils/

        index.ts
```

Each feature should expose a minimal public API through `index.ts`.

---

# 9. Entity Structure

Example:

```
entities/

    policy/

        api/

        components/

        model/

        types/

        index.ts
```

Entities should represent business concepts, not pages.

---

# 10. Documentation Structure

```
docs/

01-product/

02-requirements/

03-domain/

04-architecture/

05-database/

06-api/

07-security/

08-ai/

09-engineering/

10-adr/

11-roadmap/

glossary.md
```

Documentation is considered part of the source of truth and must be updated alongside implementation changes.

---

# 11. Infrastructure Structure

```
infrastructure/

docker/

kubernetes/

terraform/

nginx/

monitoring/
```

Infrastructure-as-Code should be version-controlled.

---

# 12. Test Structure

```
tests/

unit/

integration/

e2e/

fixtures/

mocks/
```

Tests should mirror the production folder structure where practical.

---

# 13. Naming Conventions

Folders

```
snake_case
```

Examples:

```
policy_management

ai_provider

compliance_engine
```

Files

Python

```
policy_service.py
```

TypeScript

```
PolicyCard.tsx
```

React Hooks

```
usePolicy.ts
```

Constants

```
UPPER_SNAKE_CASE
```

---

# 14. Import Rules

Prefer absolute imports within each application.

Avoid deeply nested relative imports.

Good

```python
from application.services.policy_service import PolicyService
```

Good

```ts
import { PolicyCard } from "@/entities/policy";
```

Avoid

```ts
../../../components/PolicyCard
```

---

# 15. Module Boundaries

Each module should expose only its public API.

Internal implementation details must remain private.

Dependencies should flow in one direction.

Avoid circular dependencies.

---

# 16. Shared Code

Only place code in `shared` if it is:

- Generic
- Reusable
- Independent of any business domain

Business-specific code belongs in its respective module.

---

# 17. Asset Organization

```
shared/

assets/

images/

fonts/

icons/
```

Feature-specific assets should remain inside the feature directory.

---

# 18. Configuration Files

Examples:

```
.env

.env.development

.env.production

.env.test
```

Environment-specific configuration should never be committed with secrets.

---

# 19. Generated Files

Generated artifacts should not be manually edited.

Examples:

- OpenAPI clients
- Build output
- Coverage reports

Generated files should be regenerated when the source changes.

---

# 20. Evolution Guidelines

As the project grows:

- Create new features instead of expanding unrelated modules.
- Keep module responsibilities focused.
- Refactor oversized folders before they become difficult to maintain.
- Avoid creating generic "misc" or "helpers" directories without clear ownership.

The folder structure should evolve deliberately while preserving modularity, readability, and architectural consistency.