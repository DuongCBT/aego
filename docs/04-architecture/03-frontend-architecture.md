# Frontend Architecture

## 1. Overview

The AEGO frontend provides a modern web interface for managing Data Loss Prevention (DLP) policies, interacting with AI, and designing policies visually through a drag-and-drop Policy Builder.

The frontend follows a component-driven architecture with clear separation between UI, state management, business interactions, and API communication.

Core objectives:

- Highly maintainable
- Scalable
- Reusable components
- Predictable state management
- Responsive UI
- AI-first experience
- Enterprise-grade user experience

---

# 2. Technology Stack

| Component | Technology |
|-----------|------------|
| Framework | React 19 |
| Language | TypeScript |
| Build Tool | Vite |
| UI Library | Tailwind CSS |
| Component Library | shadcn/ui |
| Flow Builder | React Flow |
| Routing | React Router |
| Server State | TanStack Query |
| Form | React Hook Form |
| Validation | Zod |
| Icons | Lucide React |
| HTTP Client | Axios |

---

# 3. Frontend Architecture

```
+---------------------------------------------------+
|                   UI Components                   |
+---------------------------------------------------+
|               Feature Components                  |
+---------------------------------------------------+
|              Business Hooks (Hooks)               |
+---------------------------------------------------+
|                 API Client Layer                  |
+---------------------------------------------------+
|                   REST Backend                    |
+---------------------------------------------------+
```

Each layer has a single responsibility.

---

# 4. Design Principles

## Component Driven

The UI is built from reusable components.

Large pages are composed of many smaller components.

Example:

```
Policy Page

├── Toolbar
├── Search Bar
├── Filter Panel
├── Policy Table
├── Pagination
└── Action Menu
```

---

## Feature-Based Organization

Application code is grouped by business feature rather than file type.

Example:

```
policy/

builder/

compliance/

ai/

authentication/
```

Each feature owns its own components, hooks, services, and types.

---

## Smart vs Dumb Components

Presentation Components

Responsible for:

- Rendering UI
- Displaying data
- Receiving props

Business Components

Responsible for:

- Loading data
- Calling APIs
- Managing business state

Presentation components should remain reusable.

---

## API-Driven UI

Frontend never contains business logic.

Business decisions belong to the backend.

Frontend responsibilities:

- Display data
- Collect user input
- Trigger actions
- Handle UI state

---

# 5. Recommended Folder Structure

```
src

├── app
├── assets
├── components
│
├── features
│   ├── authentication
│   ├── policy
│   ├── builder
│   ├── ai
│   ├── compliance
│   ├── version
│   └── workspace
│
├── hooks
├── layouts
├── lib
├── pages
├── routes
├── services
├── store
├── styles
├── types
├── utils
└── constants
```

---

# 6. Feature Structure

Each feature follows the same structure.

Example:

```
policy

├── api
├── components
├── hooks
├── pages
├── types
├── utils
└── validation
```

Benefits:

- Better modularity
- Easier maintenance
- Independent development

---

# 7. UI Layers

```
Page

↓

Feature Component

↓

Shared Component

↓

Primitive UI Component
```

Example:

```
Policy Page

↓

Policy Table

↓

Data Table

↓

Button
```

Each layer should only communicate with adjacent layers.

---

# 8. State Management

Frontend distinguishes between three categories of state.

---

## Server State

Managed using TanStack Query.

Examples:

- Policies
- Versions
- Compliance Reports
- AI Responses

Server state should never be duplicated manually.

---

## UI State

Managed locally.

Examples:

- Dialog visibility
- Selected tab
- Sidebar state
- Expanded nodes

UI state belongs to the component.

---

## Form State

Managed using React Hook Form.

Examples:

- Create Policy
- Edit Rule
- AI Prompt
- User Settings

Validation uses Zod.

---

# 9. Routing

Example routes

```
/

↓

Dashboard

/policies

/policies/:id

/policies/:id/builder

/compliance

/ai

/settings

/users

/login
```

Route definitions are centralized.

---

# 10. API Communication

The frontend communicates exclusively through REST APIs.

```
Component

↓

Hook

↓

API Service

↓

Axios

↓

Backend
```

Components never call Axios directly.

---

# 11. Authentication Flow

```
Login

↓

JWT

↓

Store Token

↓

Authenticated Requests

↓

Protected Routes
```

Authentication state is managed globally.

---

# 12. Policy Builder Architecture

The Policy Builder is one of the core modules.

```
Canvas

↓

React Flow

↓

Nodes

↓

Edges

↓

Rule Tree

↓

JSON
```

Builder edits an in-memory graph representation.

Persistence occurs only after saving.

---

# 13. Builder Components

```
Builder

├── Canvas
├── Toolbar
├── Node Panel
├── Property Panel
├── AI Assistant
├── Validation Panel
└── Minimap
```

Each component has clearly defined responsibilities.

---

# 14. AI Integration

The frontend provides an AI assistant interface.

```
AI Chat

↓

Prompt

↓

Backend

↓

AI Service

↓

Structured Response

↓

UI Rendering
```

AI-generated content is displayed before being accepted.

Users decide whether to apply AI recommendations.

---

# 15. Compliance Module

The Compliance UI includes:

- Framework Browser
- Regulation Viewer
- Compliance Report
- Gap Analysis
- Recommendations

Compliance results are read-only until approved.

---

# 16. Error Handling

Frontend handles:

- Network errors
- Validation errors
- Authentication failures
- Authorization failures
- AI processing failures

User-friendly messages should always be displayed.

---

# 17. Loading Strategy

Every asynchronous operation should provide visual feedback.

Examples:

- Skeleton loading
- Progress indicators
- AI generation spinner
- Disabled actions while processing

Users should never wonder whether the system is working.

---

# 18. Notification Strategy

Notifications are used for:

- Successful operations
- Validation errors
- AI completion
- Background processing
- Save confirmation

Notifications should be concise and actionable.

---

# 19. Design System

The frontend uses a shared design system.

Includes:

- Typography
- Colors
- Buttons
- Cards
- Dialogs
- Forms
- Tables
- Icons
- Badges

All features should reuse shared UI components whenever possible.

---

# 20. Accessibility

The application should support:

- Keyboard navigation
- Screen readers
- Focus management
- Color contrast
- Semantic HTML

Accessibility should be considered from the beginning.

---

# 21. Performance Strategy

Performance principles:

- Lazy loading routes
- Code splitting
- Virtualized tables
- Memoized components
- Optimized React Flow rendering
- Image optimization
- Query caching

Avoid unnecessary re-renders.

---

# 22. Responsive Design

The application supports:

- Desktop
- Laptop
- Tablet

The Policy Builder is optimized primarily for desktop usage.

Mobile support is limited to viewing and basic management tasks.

---

# 23. Testing Strategy

Frontend testing includes:

| Layer | Test Type |
|--------|-----------|
| Components | Unit Test |
| Hooks | Unit Test |
| Pages | Integration Test |
| API Layer | Mock Test |
| User Flow | End-to-End Test |

Critical workflows should be covered by automated tests.

---

# 24. Frontend Principles

The frontend follows these principles:

- Component Reusability
- Feature Isolation
- Type Safety
- Predictable State
- API First
- Accessibility
- Performance
- Responsive Design

---

# 25. Future Evolution

The frontend architecture is designed to support future enhancements, including:

- Real-time collaboration
- Multi-user Policy Builder
- Offline editing
- Plugin-based Builder extensions
- Theme customization
- AI Copilot panel
- Live compliance monitoring
- Multi-workspace support

These enhancements can be introduced incrementally without restructuring the overall frontend architecture.