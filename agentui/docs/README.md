# Agent UI Documentation

Welcome to the Agent UI documentation. This guide covers the architecture, integration patterns, and development workflows for the Agent UI frontend application.

## Table of Contents

1. [AgentOS Integration](./agentos-integration.md) - How Agent UI connects to the AgentOS backend
2. [Streaming Architecture](./streaming-architecture.md) - How streaming responses are handled and displayed
3. [Tool Calls](./tool-calls.md) - How tool calls are processed and rendered
4. [Simple Agent Integration](./simple-agent-integration.md) - Create a simple page to call an agent
5. [Human Approval Flow](./human-approval-flow.md) - Handle tool calls requiring human approval
6. [Development Guide](./development.md) - How to set up and develop locally
7. [Testing Guide](./testing.md) - How to test the application

## Quick Start

```bash
# Install dependencies
pnpm install

# Start development server
pnpm dev

# The app will be available at http://localhost:3000
```

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Agent UI (Next.js)                        │
├─────────────────────────────────────────────────────────────────┤
│  Components          │  Hooks              │  State              │
│  ├── ChatArea        │  ├── useAIStream    │  ├── useChatStore   │
│  ├── Sidebar         │  ├── useToolCall    │  ├── useAgentsStore │
│  └── Messages        │  └── useSession     │  └── useSessionStore│
├─────────────────────────────────────────────────────────────────┤
│                         API Layer                                │
│  ├── routes.ts (URL construction)                               │
│  └── os.ts (API functions)                                      │
├─────────────────────────────────────────────────────────────────┤
│                         AgentOS Backend                          │
│  ├── /agents - Agent management                                 │
│  ├── /teams - Team management                                   │
│  └── /sessions - Session management                             │
└─────────────────────────────────────────────────────────────────┘
```

## Key Technologies

- **Next.js 15** - React framework with App Router
- **Zustand** - Lightweight state management
- **Tailwind CSS** - Utility-first CSS framework
- **Framer Motion** - Animation library
- **nuqs** - URL query state management
- **Sonner** - Toast notifications
