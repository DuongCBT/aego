# Testing Strategy

# 1. Purpose

This document defines the testing strategy for the AEGO project.

The objectives are to:

- Ensure software quality
- Detect defects early
- Prevent regressions
- Support continuous delivery
- Increase confidence during refactoring

Testing is a mandatory part of the development lifecycle.

---

# 2. Testing Principles

AEGO follows the following principles:

- Test business behavior, not implementation details.
- Write automated tests whenever possible.
- Keep tests deterministic.
- Ensure tests are isolated.
- Prefer fast-running tests.
- Every bug fix should include a regression test.

---

# 3. Testing Pyramid

AEGO follows the Testing Pyramid.

```
                E2E Tests
            ----------------

         Integration Tests
      ------------------------

           Unit Tests
------------------------------------
```

Recommended distribution

| Test Type | Target Percentage |
|------------|------------------:|
| Unit Tests | 70% |
| Integration Tests | 20% |
| End-to-End Tests | 10% |

---

# 4. Test Types

## Unit Tests

Purpose

Verify individual units of business logic.

Examples

- Domain Services
- Value Objects
- Application Services
- Utility Functions

Characteristics

- Fast
- Independent
- Mock external dependencies

---

## Integration Tests

Purpose

Verify interactions between multiple components.

Examples

- Repository + PostgreSQL
- Repository + MongoDB
- API + Database
- AI Provider Integration
- Authentication Flow

Integration tests validate real infrastructure behavior where appropriate.

---

## End-to-End (E2E) Tests

Purpose

Validate complete user workflows.

Examples

- Login
- Create Policy
- Build Policy
- Publish Policy
- AI Generate Policy
- Compliance Analysis

E2E tests simulate real user behavior.

---

# 5. Backend Testing

Backend uses:

- Pytest
- pytest-asyncio
- httpx (TestClient)
- pytest-mock

Test categories

```
tests/

unit/

integration/

e2e/

fixtures/

mocks/
```

---

# 6. Frontend Testing

Frontend uses:

- Vitest
- React Testing Library
- Playwright (E2E)

Test categories

```
src/

components/

Component.test.tsx
```

or

```
tests/

e2e/
```

---

# 7. Test Naming

Tests should clearly describe expected behavior.

Good

```python
test_create_policy_success()
```

```python
test_publish_policy_requires_permission()
```

Avoid

```python
test1()

test_policy()
```

---

# 8. Unit Test Guidelines

Every business use case should test

- Success
- Validation failure
- Permission failure
- Exception handling
- Boundary conditions

Avoid testing framework internals.

---

# 9. API Testing

Every endpoint should verify

- Success response
- Validation error
- Authentication failure
- Authorization failure
- Resource not found
- Business rule violation
- Internal error handling

---

# 10. Database Testing

Verify

- CRUD operations
- Transactions
- Rollback behavior
- Constraints
- Index usage (when applicable)
- Repository implementation

Use isolated test databases.

Never test against production databases.

---

# 11. AI Testing

AI output should not be tested using exact text matching.

Instead validate

- Response structure
- Required fields
- JSON schema
- Confidence score (if applicable)
- Business rules
- Error handling
- Prompt execution flow

Mock AI providers during unit tests.

Use sandbox environments for integration tests.

---

# 12. React Flow Testing

Verify

- Node creation
- Edge creation
- Drag and drop
- Delete operations
- Save graph
- Load graph
- Validation rules

Focus on business behavior rather than UI rendering details.

---

# 13. Authentication Testing

Verify

- Login
- Logout
- JWT validation
- Refresh token flow
- Expired token
- Invalid token
- Missing token

---

# 14. Authorization Testing

Every protected operation should verify

- Correct permission
- Missing permission
- Workspace isolation
- Role inheritance (if applicable)

Never assume frontend authorization is sufficient.

---

# 15. Versioning Tests

Verify

- Version creation
- Publish workflow
- Restore workflow
- Archive workflow
- Immutable versions
- Compare versions

Historical versions must never change.

---

# 16. Compliance Testing

Verify

- Framework loading
- Rule evaluation
- Compliance scoring
- Gap detection
- AI recommendations

---

# 17. Performance Testing

Measure

- API response time
- Database query performance
- Builder loading
- AI response latency

Identify bottlenecks before optimization.

---

# 18. Load Testing

Important scenarios

- Concurrent logins
- Multiple Builder sessions
- Large policy imports
- AI generation requests
- Compliance analysis

Document acceptable performance thresholds.

---

# 19. Security Testing

Verify

- Authentication
- Authorization
- SQL Injection protection
- NoSQL Injection protection
- XSS prevention
- CSRF protection (if applicable)
- Rate limiting
- Sensitive data exposure

Security testing should be part of every release.

---

# 20. Regression Testing

Every resolved defect should include

- A failing test reproducing the issue
- A passing test verifying the fix

Regression tests prevent future reoccurrence.

---

# 21. Test Data

Use

- Fixtures
- Factories
- Seed data

Avoid hardcoded production data.

Test data should be repeatable.

---

# 22. Mocking

Mock

- AI providers
- Email services
- Object storage
- External APIs

Do not mock the component being tested.

Use real databases in integration tests whenever practical.

---

# 23. Code Coverage

Recommended minimum coverage

| Layer | Coverage |
|--------|---------:|
| Domain | ≥ 95% |
| Application | ≥ 90% |
| API | ≥ 80% |
| Infrastructure | ≥ 70% |
| Frontend Components | ≥ 80% |

Coverage is an indicator, not the ultimate quality metric.

Meaningful tests are preferred over high coverage alone.

---

# 24. Continuous Integration

Every Pull Request should execute

- Unit Tests
- Integration Tests
- Static Analysis
- Linting
- Type Checking
- Security Scanning

The build must fail if mandatory checks do not pass.

---

# 25. Test Environments

Maintain separate environments for

- Local Development
- Continuous Integration
- Staging
- Production

Production should never be used for automated testing.

---

# 26. Bug Reporting

Every reported defect should include

- Description
- Steps to reproduce
- Expected result
- Actual result
- Environment
- Related logs (if available)

Critical defects should receive regression tests before closure.

---

# 27. Definition of Done

A feature is considered tested only when

- Unit tests pass
- Integration tests pass
- E2E tests pass (where applicable)
- Code coverage requirements are met
- Regression tests are added for resolved defects
- CI pipeline completes successfully

---

# 28. Testing Best Practices

Always

- Keep tests readable
- Keep tests independent
- Use descriptive names
- Minimize setup complexity
- Test observable behavior

Avoid

- Testing private implementation details
- Shared mutable state between tests
- Arbitrary sleep statements
- Network dependencies in unit tests
- Flaky tests

---

# 29. AI-Assisted Test Generation

AI may assist in generating test cases, but generated tests must

- Follow project conventions
- Validate business requirements
- Avoid duplicate coverage
- Be reviewed before merging

AI-generated tests are subject to the same quality standards as manually written tests.

---

# 30. Continuous Improvement

Testing strategy should evolve with the project.

New features, architectural changes, and production incidents should be used to improve test coverage, tooling, and processes over time.