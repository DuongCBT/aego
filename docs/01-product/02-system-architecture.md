# 02. System Architecture

# Overview

AEGO follows a layered architecture to ensure maintainability, scalability, and clear separation of responsibilities.

```
Browser

↓

React Frontend

↓

REST API

↓

Controller Layer

↓

Service Layer

↓

Repository Layer

↓

PostgreSQL

↓

External AI Services
```

---

# Architecture Principles

- Separation of Concerns
- SOLID
- Repository Pattern
- Service Layer
- Stateless API
- Domain-driven structure

---

# Frontend

Technology

- React
- TypeScript
- Tailwind CSS
- React Flow

Responsibilities

- Render UI
- Call APIs
- Validate simple forms
- Manage application state

Frontend must not contain business logic.

---

# Backend

Technology

- Node.js
- Express
- TypeScript

Responsibilities

- Business logic
- Authentication
- Authorization
- Validation
- Audit
- API

---

# Database

Database

PostgreSQL

Responsibilities

- Store business data
- Version history
- Audit log
- User data
- Configuration

---

# AI Layer

Responsibilities

- Generate policies
- Explain regulations
- Suggest improvements
- Analyze existing policies

AI never directly modifies database records.

All AI outputs must be reviewed by users before saving.

---

# Layer Responsibilities

## Controller

Responsible for

- HTTP Request
- Validation
- Authentication
- Response

No business logic.

---

## Service

Responsible for

- Business rules
- Policy validation
- Version creation
- AI orchestration

---

## Repository

Responsible for

- CRUD
- Database queries
- Transactions

No business logic.

---

# Module Architecture

Each business module follows

```
Controller

↓

Service

↓

Repository

↓

Database
```

Example

Policy

PolicyVersion

PolicyRule

ComplianceTemplate

AuditLog

User

Role

Permission

---

# API Design

REST API

Versioned

/api/v1/

Future versions

/api/v2/

---

# Authentication

JWT

Refresh Token

RBAC

Session Management

---

# Logging

Application Log

Security Log

Audit Log

Error Log

AI Log

---

# Deployment Architecture

Client

↓

Load Balancer

↓

Backend API

↓

PostgreSQL

↓

LLM Service

↓

Object Storage

---

# Scalability

The architecture should support:

- Horizontal API scaling
- Database replication
- AI provider replacement
- Future microservice migration

---

# Design Constraints

Business logic must never exist inside:

- React Components
- Controllers
- Repository

Only Service Layer owns business rules.

---

# Future Architecture

Potential services:

- Notification Service
- AI Service
- Audit Service
- Compliance Service
- Report Service

Currently all modules remain inside a modular monolith.