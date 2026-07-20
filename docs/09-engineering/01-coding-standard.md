# Coding Standards

# 1. Purpose

This document defines the coding standards for the AEGO project.

The objectives are to ensure that all source code is:

- Consistent
- Readable
- Maintainable
- Testable
- Scalable
- Production-ready

All contributors, including AI-assisted tools, must follow these standards.

---

# 2. General Principles

Code should prioritize:

- Simplicity
- Readability
- Consistency
- Explicitness
- Maintainability

Follow these principles:

- SOLID
- DRY (Don't Repeat Yourself)
- KISS (Keep It Simple)
- YAGNI (You Aren't Gonna Need It)
- Composition over Inheritance

---

# 3. Clean Architecture

AEGO follows Clean Architecture.

```
Presentation

↓

Application

↓

Domain

↓

Infrastructure
```

Dependencies always point inward.

Business rules must not depend on frameworks.

---

# 4. Single Responsibility

Every module, class, and function should have one clear responsibility.

Good

```
PolicyService
```

Avoid

```
PolicyServiceManagerHelper
```

---

# 5. Naming Conventions

Names should clearly express intent.

Examples

Classes

```
PolicyService

PolicyRepository

ComplianceAnalyzer
```

Functions

```
createPolicy()

publishVersion()

validateRule()
```

Variables

```
currentPolicy

workspaceId

publishedVersion
```

Avoid abbreviations unless widely recognized.

---

# 6. Python Standards

Follow

- PEP 8
- PEP 257
- Type Hints

Example

```python
def create_policy(
    request: CreatePolicyRequest,
) -> Policy:
    ...
```

Always use explicit typing.

---

# 7. TypeScript Standards

Enable strict mode.

Use explicit types whenever practical.

Prefer

```ts
interface Policy {
    id: string;
    name: string;
}
```

Avoid unnecessary `any`.

---

# 8. File Organization

One responsibility per file.

Avoid excessively large files.

Recommended limits

- Python file < 500 lines
- TypeScript file < 400 lines
- React component < 300 lines

Split files when responsibilities grow.

---

# 9. Function Design

Functions should:

- Perform one task
- Be easy to test
- Have descriptive names
- Minimize side effects

Recommended length

20–50 lines

Avoid deeply nested logic.

---

# 10. Class Design

Classes should:

- Follow Single Responsibility
- Hide implementation details
- Expose clear interfaces

Prefer composition over inheritance.

---

# 11. Comments

Code should be self-explanatory.

Use comments to explain:

- Business decisions
- Non-obvious logic
- Architectural intent

Avoid comments that repeat the code.

Bad

```python
# Increment i
i += 1
```

Good

```python
# Version numbers must remain sequential to preserve audit history.
```

---

# 12. Documentation

Public classes and functions should include docstrings.

Include:

- Purpose
- Parameters
- Return value
- Exceptions (when applicable)

---

# 13. Error Handling

Raise meaningful exceptions.

Avoid generic exceptions.

Good

```python
raise PolicyNotFoundException(...)
```

Avoid

```python
raise Exception(...)
```

Errors should be handled at the appropriate layer.

---

# 14. Logging

Use structured logging.

Log

- Errors
- Important business events
- External service failures

Never log

- Passwords
- Access Tokens
- Secrets
- Sensitive personal data

---

# 15. Validation

Validate all external input.

Validation includes:

- Required fields
- UUID format
- Enum values
- Business rules

Do not rely solely on frontend validation.

---

# 16. Dependency Injection

Use dependency injection for services and repositories.

Avoid global state and singleton patterns unless justified.

Dependencies should be easy to mock during testing.

---

# 17. Asynchronous Programming

Use asynchronous operations where appropriate.

Typical examples:

- API requests
- Database access
- AI provider calls
- File storage

Avoid blocking operations inside async workflows.

---

# 18. Database Access

All database operations go through repositories.

Never access the database directly from:

- Controllers
- React Components
- Domain Entities

Repositories encapsulate persistence logic.

---

# 19. Business Logic

Business logic belongs in the Domain or Application layer.

Never place business rules inside:

- Controllers
- Repositories
- UI Components

---

# 20. API Standards

Follow the API Guidelines document.

Controllers should only:

- Validate requests
- Authenticate users
- Invoke application services
- Return responses

Controllers must not contain business logic.

---

# 21. Testing Standards

Every business feature should include:

- Unit tests
- Integration tests
- Error scenarios
- Permission scenarios

Tests should be deterministic and isolated.

---

# 22. Code Duplication

Avoid duplicate code.

Extract shared functionality into:

- Utilities
- Shared services
- Reusable components

Copy-and-paste programming is prohibited.

---

# 23. Configuration

Configuration values should come from environment variables.

Examples

- Database URLs
- API Keys
- JWT Secrets
- AI Provider Configuration

Never hardcode environment-specific values.

---

# 24. Security

Always:

- Validate input
- Sanitize output
- Use parameterized queries
- Hash passwords
- Verify permissions

Never expose internal implementation details to clients.

---

# 25. Git Practices

Each commit should:

- Address a single concern
- Be reviewable
- Pass tests
- Follow the project's commit message convention

Avoid committing generated files unless required.

---

# 26. AI-Assisted Development

When AI generates code, it must:

- Follow existing project architecture
- Reuse existing abstractions
- Avoid introducing duplicate patterns
- Respect documented business rules
- Produce production-ready code

Generated code should always be reviewed before merging.

---

# 27. Code Review Checklist

Reviewers should verify:

- Correctness
- Readability
- Test coverage
- Security
- Performance
- Error handling
- Documentation
- Consistency with architecture

Review comments should focus on improving the code, not personal style.

---

# 28. Performance

Prefer:

- Efficient algorithms
- Pagination
- Lazy loading
- Batch operations
- Appropriate indexing

Avoid:

- N+1 queries
- Unnecessary allocations
- Premature optimization

Optimize only after identifying measurable bottlenecks.

---

# 29. Maintainability

Code should be easy to:

- Read
- Test
- Extend
- Refactor

Design for long-term evolution rather than short-term convenience.

---

# 30. Definition of Done

Code is considered complete only when:

- Requirements are satisfied
- Tests pass
- Documentation is updated
- Coding standards are followed
- Security checks pass
- Code review is approved

Meeting these standards is mandatory for all contributions to the AEGO codebase.