# System Architecture

## 1. Overview

AEGO is an AI-powered Data Loss Prevention (DLP) Policy Management Platform that enables organizations to design, manage, validate, and optimize security policies through a visual Policy Builder and an AI Assistant.

The system follows a layered architecture with clear separation of responsibilities between presentation, application, domain, infrastructure, and AI services.

Core design goals:

- Modular architecture
- Clear domain boundaries
- High maintainability
- Extensible AI capabilities
- Version-controlled policies
- Explainable AI
- Enterprise-grade security

---

# 2. High-Level Architecture

```
                        +----------------------+
                        |      Web Client      |
                        |  React + React Flow  |
                        +----------+-----------+
                                   |
                          HTTPS / REST API
                                   |
+---------------------------------------------------------------+
|                       Backend API                             |
|---------------------------------------------------------------|
| Authentication | Policy | Builder | AI | Compliance | Version |
+-------------------------+-----------------------------+--------+
                                   |
             +---------------------+----------------------+
             |                                            |
             |                                            |
     PostgreSQL                                 AI Services
             |                                            |
             |                                  LLM Provider
             |                                  Prompt Engine
             |                                  RAG Engine
             |                                  Knowledge Base
             |
      Audit Logs
```

---

# 3. Architecture Principles

## Separation of Concerns

Each module has a single responsibility.

Example:

- Authentication manages identity.
- Policy manages policies.
- Builder manages visual structures.
- AI generates recommendations.
- Compliance interprets regulations.

Modules communicate through well-defined service interfaces.

---

## Domain-Centric Design

Business logic belongs to domain services.

Controllers are responsible only for:

- Request validation
- Authentication
- Authorization
- Response formatting

Business rules must never be implemented inside controllers.

---

## Layered Architecture

The application is divided into independent layers.

```
Presentation

↓

Application

↓

Domain

↓

Infrastructure

↓

Database / External Services
```

Each layer depends only on lower layers.

---

## Stateless Backend

Backend APIs are stateless.

Each request contains sufficient context to be processed independently.

State is persisted in PostgreSQL.

---

## API First

All frontend interactions occur through REST APIs.

Frontend never accesses the database directly.

---

## Immutable Versioning

Policies are immutable after publication.

Every modification creates a new version instead of updating existing records.

---

## Explainable AI

AI-generated content must provide:

- Reasoning
- Confidence
- Compliance references
- Generated artifacts

---

# 4. System Components

## 4.1 Frontend

Responsibilities

- User Interface
- Policy Builder
- AI Chat
- Policy Dashboard
- Compliance Viewer
- Version History
- Administration

Technology

- React
- TypeScript
- React Flow
- Tailwind CSS
- React Query

Frontend contains no business logic.

---

## 4.2 Backend

Responsibilities

- REST APIs
- Authentication
- Authorization
- Policy management
- AI orchestration
- Compliance analysis
- Version management
- Audit logging

Technology

- Spring Boot
- Java
- JPA/Hibernate

Backend acts as the orchestration layer.

---

## 4.3 Database

Responsibilities

- Persistent storage
- Version history
- User data
- Policies
- Rules
- Compliance metadata
- Audit records

Technology

- PostgreSQL

Database stores only validated business data.

---

## 4.4 AI Layer

Responsibilities

- Prompt construction
- Context loading
- Knowledge retrieval
- LLM communication
- Response validation
- Structured output generation

The AI layer never writes directly into the database.

---

## 4.5 Knowledge Base

Stores structured regulatory knowledge.

Examples

- PDPL
- GDPR
- ISO 27001
- Internal standards
- Company policies

Knowledge is consumed by the AI through RAG.

---

# 5. Core Modules

## Authentication Module

Responsibilities

- Login
- Logout
- Token validation
- Session management

Provides authenticated identity.

---

## Authorization Module

Responsibilities

- RBAC
- Permission evaluation
- Resource access validation

Determines what users can perform.

---

## Policy Module

Responsibilities

- Policy lifecycle
- CRUD operations
- Draft management
- Publishing
- Archiving

Owns all Policy entities.

---

## Builder Module

Responsibilities

- Visual policy representation
- Rule graph
- Canvas validation
- Graph serialization

Builder owns visual structures only.

---

## Version Module

Responsibilities

- Version creation
- Version comparison
- Rollback
- History

Every Policy update creates a Version.

---

## Compliance Module

Responsibilities

- Regulation management
- Compliance mapping
- Gap analysis
- Recommendations

Owns regulatory knowledge.

---

## AI Module

Responsibilities

- Policy generation
- Rule generation
- Explanations
- Recommendations
- Compliance assistance

AI never modifies business entities directly.

---

## Audit Module

Responsibilities

- User activity logging
- Policy changes
- AI interactions
- Security events

Audit data is immutable.

---

# 6. Request Flow

Typical request lifecycle

```
Client

↓

REST API

↓

Authentication

↓

Authorization

↓

Application Service

↓

Domain Service

↓

Repository

↓

Database

↓

Response
```

No controller communicates directly with the database.

---

# 7. AI Request Flow

```
User

↓

AI Chat

↓

Backend

↓

Context Builder

↓

Prompt Builder

↓

Knowledge Retrieval

↓

LLM

↓

Structured Response

↓

Validation

↓

Frontend
```

Generated results remain drafts until accepted.

---

# 8. Policy Creation Flow

```
User

↓

Create Policy

↓

Draft Policy

↓

Builder

↓

Validation

↓

Save Version

↓

Database
```

Publishing occurs as a separate action.

---

# 9. Compliance Analysis Flow

```
Policy

↓

Compliance Engine

↓

Knowledge Base

↓

Gap Analysis

↓

Recommendations

↓

User Review
```

Compliance analysis never modifies policies automatically.

---

# 10. Deployment Architecture

```
Browser

↓

Frontend

↓

Backend API

↓

PostgreSQL

↓

LLM Provider
```

Future deployments may include:

- Redis
- Message Queue
- Object Storage
- Search Engine
- Monitoring Platform

without affecting domain architecture.

---

# 11. Cross-Cutting Concerns

The following capabilities apply across all modules:

- Authentication
- Authorization
- Validation
- Logging
- Error Handling
- Audit Logging
- Monitoring
- Versioning
- Security
- Configuration

These concerns should be implemented consistently throughout the system.

---

# 12. Scalability Strategy

AEGO is designed for horizontal scalability.

Key principles:

- Stateless backend
- Independent frontend
- Database connection pooling
- Modular services
- Asynchronous AI requests
- Cache-friendly architecture

Future architecture can evolve into microservices without major domain redesign.

---

# 13. Security Architecture

Security is enforced at multiple layers.

Client

↓

HTTPS

↓

Authentication

↓

Authorization

↓

Input Validation

↓

Business Validation

↓

Database Constraints

↓

Audit Logging

Every request must pass through authentication and authorization before accessing business services.

---

# 14. Error Handling

Errors are categorized into:

- Validation Errors
- Business Rule Violations
- Authorization Failures
- Authentication Failures
- AI Processing Errors
- Infrastructure Errors

The system returns standardized error responses.

---

# 15. Architecture Decisions

The system adopts the following architectural decisions:

- Layered Architecture
- Domain-Oriented Design
- RESTful APIs
- Stateless Backend
- PostgreSQL as Primary Database
- React Flow for Visual Builder
- Immutable Policy Versioning
- AI as an Independent Domain Service
- Explainable AI by Design

Detailed rationale for each decision is documented in the Architecture Decision Records (ADR).

---

# 16. Future Evolution

The architecture is designed to support future enhancements, including:

- Multi-tenant deployment
- Event-driven architecture
- Microservices migration
- Workflow engine integration
- Real-time collaboration
- AI multi-agent orchestration
- Background job processing
- Plugin ecosystem
- Third-party compliance integrations
- Enterprise SSO providers

These capabilities can be introduced incrementally without changing the core domain model.