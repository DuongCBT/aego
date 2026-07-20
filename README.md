# AEGO

> AI-Powered Data Loss Prevention (DLP) Policy Management Platform

AEGO is an AI-assisted platform that helps organizations design, manage, validate, and maintain enterprise Data Loss Prevention (DLP) policies through a visual Policy Builder, AI-powered Compliance Assistant, and centralized policy management.

---

# Project Vision

Traditional DLP products require security experts to manually understand regulations, translate legal requirements into technical rules, and maintain complex policy structures.

AEGO simplifies this workflow by combining:

- AI-powered policy generation
- Visual Policy Builder
- Compliance Templates
- Regulation-aware recommendations
- Version History
- Policy Governance

The goal is to allow Compliance Officers and Security Engineers to create enterprise-grade DLP policies without needing deep product-specific expertise.

---

# Current Project Status

Frontend:
- Generated using Google AI Studio
- Functional UI prototype
- React + TypeScript

Backend:
- Not implemented

Database:
- Not implemented

Authentication:
- Not implemented

AI Integration:
- Planned

---

# Main Modules

## Dashboard

Overview of:

- Policies
- Compliance Status
- Alerts
- AI Suggestions
- Recent Activities

---

## Policy Management

Features:

- Create Policy
- Edit Policy
- Delete Policy
- Search
- Filter
- Activate Policy
- Policy Metadata
- Version History

---

## Visual Policy Builder

Built using React Flow.

Supports:

- Condition Node
- Action Node
- Exception Node
- AND
- OR
- Nested Groups

The Builder is the core feature of AEGO.

---

## AI Assistant

Capabilities:

- Generate Policies
- Explain Regulations
- Recommend Improvements
- Detect Missing Rules
- Suggest Compliance Templates
- Explain Existing Policies

---

## Compliance Templates

Provide predefined templates for:

- PDPL
- ISO 27001
- NIST
- Internal Company Policies

Templates are editable.

---

## Version History

Supports:

- View versions
- Compare versions
- Restore versions
- Audit history

---

## User Management

Planned:

- Authentication
- RBAC
- Organizations
- Teams

---

# Tech Stack

Frontend

- React
- TypeScript
- React Flow
- Tailwind CSS

Backend (Planned)

- Python

Database

- PostgreSQL
- Mongodb

Authentication

- JWT
- Refresh Token

Documentation

- OpenAPI / Swagger

---

# Architecture

Browser

↓

Frontend (React)

↓

REST API

↓

Service Layer

↓

Repository Layer

↓

PostgreSQL

↓

LLM Service

The frontend should never directly access the database.

---

# Folder Structure

```
AEGO/

frontend/
backend/
database/
docs/
prompts/

README.md
CLAUDE.md
```

---

# Development Principles

This project follows:

- Clean Architecture
- Repository Pattern
- Service Layer Pattern
- SOLID Principles
- RESTful API Design

Business logic must never exist inside UI components.

---

# Coding Standards

General principles:

- TypeScript Strict Mode
- Small reusable components
- Reusable services
- Strong typing
- No duplicated logic
- No magic numbers
- Prefer composition over inheritance

---

# Git Workflow

Feature Branch

↓

Pull Request

↓

Review

↓

Merge

Main branch must always remain deployable.

---

# Future Modules

- Audit Log
- Notification Center
- AI Chat History
- Policy Approval Workflow
- Analytics Dashboard
- Data Classification Engine
- Sensitive Data Scanner

---

# Documentation

Detailed documents are located inside:

docs/

Each document explains one domain of the project.

---

# Development Philosophy

The project is AI-first.

Every major feature should be understandable by both developers and AI assistants.

Documentation is considered part of the source code.
