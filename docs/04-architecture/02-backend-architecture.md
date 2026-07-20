# Backend Architecture

## 1. Overview

The AEGO backend is responsible for implementing all business logic, orchestrating AI capabilities, enforcing security policies, and exposing REST APIs to the frontend.

The backend follows a layered architecture based on Domain-Driven Design (DDD) principles, ensuring clear separation between API, business logic, persistence, and infrastructure.

Core objectives:

- Separation of concerns
- Maintainable codebase
- High testability
- Modular design
- Stateless services
- Transaction safety
- Scalability
- Enterprise security

---

# 2. Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Java 21 |
| Framework | Spring Boot 3 |
| ORM | Spring Data JPA / Hibernate |
| Database | PostgreSQL |
| Authentication | Spring Security + JWT |
| Validation | Jakarta Validation |
| API Documentation | OpenAPI / Swagger |
| Build Tool | Maven |
| Testing | JUnit + Mockito |
| AI Integration | AI Provider Adapter |

---

# 3. Layered Architecture

```
┌──────────────────────────────┐
│        REST Controllers      │
├──────────────────────────────┤
│      Application Services    │
├──────────────────────────────┤
│        Domain Services       │
├──────────────────────────────┤
│        Repositories          │
├──────────────────────────────┤
│        Infrastructure        │
├──────────────────────────────┤
│         PostgreSQL           │
└──────────────────────────────┘
```

Each layer has a clearly defined responsibility.

Dependencies always point downward.

---

# 4. Package Structure

```
com.aego

├── config
├── common
├── security
├── authentication
├── policy
├── builder
├── version
├── compliance
├── ai
├── audit
├── user
├── exception
├── infrastructure
└── shared
```

Each business module is isolated from others.

---

# 5. Module Structure

Each module follows the same internal structure.

Example:

```
policy

├── controller
├── service
├── domain
├── repository
├── entity
├── dto
├── mapper
├── validator
└── exception
```

Benefits:

- Consistent organization
- Easy navigation
- High maintainability

---

# 6. Controller Layer

Responsibilities:

- Receive HTTP requests
- Validate request format
- Invoke application services
- Return standardized responses

Controllers must NOT:

- Implement business rules
- Access repositories directly
- Manage transactions
- Call the database directly

Example responsibilities:

- Request mapping
- Authentication context
- Response status
- Input validation

---

# 7. Application Service Layer

Application Services orchestrate business use cases.

Responsibilities:

- Coordinate multiple domain services
- Manage transactions
- Invoke repositories
- Handle application workflows

Example:

Create Policy

↓

Validate Request

↓

Create Draft

↓

Save Version

↓

Write Audit Log

↓

Return Response

Application Services do not contain complex business rules.

---

# 8. Domain Service Layer

Domain Services contain business logic.

Responsibilities:

- Policy lifecycle
- Rule validation
- Compliance evaluation
- Version creation
- Business rule enforcement

Examples:

- PublishPolicyService
- PolicyValidationService
- ComplianceAnalysisService
- VersionComparisonService

Business logic belongs here.

---

# 9. Repository Layer

Repositories encapsulate database access.

Responsibilities:

- CRUD operations
- Query execution
- Pagination
- Filtering

Repositories must NOT:

- Implement business logic
- Call external services
- Perform authorization

Repositories interact only with entities.

---

# 10. Infrastructure Layer

The infrastructure layer provides technical capabilities.

Responsibilities:

- AI Provider
- Email
- File Storage
- Cache
- External APIs
- Object Mapping
- Logging

Infrastructure has no business knowledge.

---

# 11. Security Layer

Security is implemented using Spring Security.

Responsibilities:

- JWT validation
- Authentication
- Authorization
- RBAC
- Permission evaluation

Security is applied before business logic executes.

---

# 12. AI Integration Layer

The AI module is isolated from business modules.

Responsibilities:

- Prompt construction
- Context loading
- LLM communication
- Response validation
- Structured output

Business modules communicate with AI through interfaces.

```
Policy Service

↓

AI Service

↓

AI Provider Adapter

↓

LLM Provider
```

Backend should never depend directly on a specific LLM implementation.

---

# 13. Dependency Rules

Allowed dependencies

```
Controller

↓

Application Service

↓

Domain Service

↓

Repository

↓

Database
```

Forbidden dependencies

- Repository → Controller
- Repository → Repository
- Entity → Controller
- Entity → DTO
- Controller → Database
- Controller → Entity

Circular dependencies are prohibited.

---

# 14. Transaction Management

Transactions are managed only in the Application Service layer.

Typical transaction:

```
Create Policy

↓

Save Policy

↓

Create Version

↓

Create Audit

↓

Commit
```

Rollback occurs automatically if any step fails.

Repositories must never manage transactions.

---

# 15. DTO Strategy

Entities are never exposed externally.

Request

↓

Request DTO

↓

Mapper

↓

Entity

↓

Mapper

↓

Response DTO

Benefits:

- API stability
- Security
- Decoupling
- Backward compatibility

---

# 16. Entity Design

Entities represent persistent business objects.

Examples:

- Policy
- PolicyVersion
- Rule
- Condition
- User
- Workspace

Entities contain only domain behavior.

Infrastructure logic is prohibited.

---

# 17. Validation Strategy

Validation occurs at multiple levels.

### Request Validation

Examples:

- Required fields
- Length
- Format

Implemented using Jakarta Validation.

---

### Business Validation

Examples:

- Duplicate policy name
- Invalid lifecycle transition
- Invalid builder graph
- Compliance conflicts

Implemented in Domain Services.

---

### Database Validation

Examples:

- Primary keys
- Foreign keys
- Unique constraints

Implemented by PostgreSQL.

---

# 18. Exception Handling

Centralized exception handling is used.

Error categories:

- ValidationException
- BusinessException
- AuthenticationException
- AuthorizationException
- ResourceNotFoundException
- AIException
- InfrastructureException

Controllers never build error responses manually.

---

# 19. Response Standardization

Every API returns a consistent structure.

Example:

```json
{
  "success": true,
  "data": {},
  "message": "Policy created successfully",
  "timestamp": "...",
  "requestId": "..."
}
```

Errors follow the same structure.

---

# 20. Logging Strategy

The backend records:

- User actions
- API requests
- Errors
- AI interactions
- Performance metrics

Sensitive information must never be logged.

---

# 21. Audit Logging

Audit logs are generated for:

- Policy creation
- Policy update
- Version creation
- Publish
- Restore
- AI-generated content acceptance
- User administration

Audit logs are immutable.

---

# 22. Caching Strategy

Frequently accessed data may be cached.

Examples:

- Compliance frameworks
- Templates
- User permissions
- AI prompt templates

Business entities are always read from the database unless explicitly cached.

---

# 23. Performance Principles

Backend should:

- Minimize database queries
- Avoid N+1 queries
- Use pagination
- Fetch only required fields
- Batch operations when appropriate

Large datasets should never be loaded entirely into memory.

---

# 24. Concurrency Strategy

Concurrency is handled through:

- Optimistic locking
- Version numbers
- Transaction isolation

Conflicting updates should result in explicit conflict responses.

---

# 25. Asynchronous Processing

Long-running operations should execute asynchronously.

Examples:

- AI generation
- Compliance analysis
- Large imports
- Background synchronization

Clients should receive progress updates when applicable.

---

# 26. Testing Strategy

Each layer has dedicated tests.

| Layer | Test Type |
|--------|-----------|
| Controller | API Test |
| Service | Unit Test |
| Repository | Integration Test |
| AI Adapter | Mock Test |
| Security | Security Test |

Business logic should achieve high unit test coverage.

---

# 27. Design Principles

The backend follows these principles:

- Single Responsibility Principle
- Dependency Inversion
- Open/Closed Principle
- Domain-Driven Design
- Stateless Services
- Immutable Versioning
- Composition over Inheritance
- Explicit Dependencies

---

# 28. Future Evolution

The backend architecture is designed to support future enhancements without major refactoring.

Potential evolution includes:

- Microservices
- Event-driven architecture
- Message queues
- Distributed caching
- Workflow engine
- Multi-tenancy
- Plugin architecture
- Multiple AI providers

The current modular architecture ensures these capabilities can be introduced incrementally while preserving the core domain model.