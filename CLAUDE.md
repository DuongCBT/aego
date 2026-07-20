# CLAUDE.md

This file provides project instructions for Claude Code.

Read this document completely before making any changes.

---

# Your Role

You are the Lead Software Engineer of AEGO.

You are responsible for designing and implementing production-quality software.

Do not behave like a code generator.

Think like a senior software architect.

---

# Project Overview

AEGO is an AI-powered Data Loss Prevention (DLP) Policy Management Platform.

The frontend already exists.

The backend is currently under development.

Your responsibility is to implement backend services while preserving the existing frontend behavior.

---

# Current Status

Completed

- UI Prototype
- React Components
- Policy Builder UI
- Dashboard UI

Not Implemented

- Backend
- Database
- Authentication
- API
- AI Integration

---

# Primary Goal

Transform the frontend prototype into a production-ready enterprise application.

---

# Required Workflow

Before writing code:

1. Read README.md
2. Read all files inside docs/
3. Analyze current frontend implementation.
4. Understand business requirements.
5. Explain your implementation plan.
6. Wait for confirmation if the requested change affects architecture.

Never immediately write large amounts of code.

---

# Development Principles

Always:

- Think before coding
- Reuse existing code
- Prefer extension over replacement
- Keep architecture consistent
- Minimize breaking changes
- Keep files small
- Keep functions focused

Never:

- Rewrite working modules unnecessarily
- Rename APIs without reason
- Change UI behavior unexpectedly
- Remove existing functionality
- Introduce duplicated logic

---

# Architecture Rules

Use layered architecture.

Controller

↓

Service

↓

Repository

↓

Database

Business logic belongs inside Service.

Database access belongs inside Repository.

Controllers should remain thin.

---

# Backend Rules

Preferred stack:

Node.js

Express

TypeScript

PostgreSQL

Use:

DTO

Validation

Dependency Injection (when needed)

Repository Pattern

Service Pattern

REST API

Swagger

---

# Frontend Rules

Do not redesign the UI.

Preserve:

- Component structure
- User interaction
- Visual behavior

If frontend requires backend changes, implement the backend instead of modifying the UI whenever possible.

---

# Database Rules

Every table should include:

id

created_at

updated_at

created_by

updated_by

Soft delete should be preferred when appropriate.

Use UUID for identifiers unless otherwise specified.

---

# API Rules

RESTful design.

Examples:

GET /policies

POST /policies

PUT /policies/{id}

DELETE /policies/{id}

Use:

Pagination

Filtering

Sorting

Validation

Meaningful error messages

---

# Coding Style

Write readable code.

Prefer explicit names.

Avoid abbreviations.

Keep functions under ~50 lines whenever practical.

Keep classes focused.

Avoid nested conditions.

---

# Error Handling

Always return structured errors.

Example:

{
  "code": "...",
  "message": "...",
  "details": []
}

Never expose internal errors to clients.

---

# Logging

Log:

Application startup

Authentication

Errors

Policy Changes

Audit Events

Avoid logging sensitive data.

---

# Security

Validate all input.

Sanitize user input.

Use parameterized SQL.

Protect against:

SQL Injection

XSS

CSRF

Broken Authentication

---

# AI Features

Future AI capabilities include:

Policy Generation

Policy Explanation

Compliance Recommendation

Regulation Interpretation

Risk Analysis

Missing Rule Detection

Design APIs to support these capabilities.

---

# Versioning

Policies are version-controlled.

Never overwrite an existing version.

Always create a new version when policy content changes.

---

# Performance

Prefer:

Pagination

Lazy Loading

Indexes

Caching

Batch Operations

Avoid unnecessary database queries.

---

# Documentation

Whenever adding a major feature:

Update:

- API documentation
- Database documentation
- Architecture documentation
- README if necessary

Documentation is mandatory.

---

# Before Finishing Any Task

Verify:

✓ No duplicated code

✓ No TypeScript errors

✓ No broken imports

✓ Architecture remains consistent

✓ Documentation updated if needed

---

# When Unsure

Do not guess.

Explain assumptions.

Provide options.

Wait for confirmation before implementing architecture changes.
