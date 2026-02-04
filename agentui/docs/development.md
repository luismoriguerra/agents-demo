# Development Guide

This guide covers how to set up and develop the Agent UI application.

## Prerequisites

- **Node.js** 18.x or later
- **pnpm** (recommended) or npm
- **AgentOS backend** running locally or accessible remotely

## Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd agentui

# Install dependencies
pnpm install

# Start development server
pnpm dev

# Open http://localhost:3000
```

## Project Structure

```
agentui/
├── src/
│   ├── api/                 # API layer
│   │   ├── os.ts            # API functions
│   │   └── routes.ts        # URL construction
│   │
│   ├── app/                 # Next.js App Router
│   │   ├── layout.tsx       # Root layout
│   │   ├── page.tsx         # Home page
│   │   └── globals.css      # Global styles
│   │
│   ├── components/          # React components
│   │   ├── chat/            # Chat-related components
│   │   │   ├── ChatArea/    # Main chat area
│   │   │   └── Sidebar/     # Sidebar with controls
│   │   └── ui/              # Reusable UI components
│   │
│   ├── hooks/               # Custom React hooks
│   │   ├── useAIStreamHandler.tsx
│   │   ├── useToolCallManager.ts
│   │   ├── useSessionTracker.ts
│   │   └── ...
│   │
│   ├── lib/                 # Utilities and libraries
│   │   ├── api/             # API client utilities
│   │   ├── chat/            # Chat utilities
│   │   └── stream/          # Streaming utilities
│   │
│   ├── store/               # Zustand stores
│   │   ├── useChatStore.ts
│   │   ├── useAgentsStore.ts
│   │   └── ...
│   │
│   └── types/               # TypeScript types
│       ├── domain/          # Domain types
│       ├── api/             # API types
│       └── ui/              # UI prop types
│
├── docs/                    # Documentation
├── package.json
├── tailwind.config.ts
└── tsconfig.json
```

## Available Scripts

```bash
# Development
pnpm dev              # Start dev server on port 3000

# Build
pnpm build            # Create production build
pnpm start            # Start production server

# Quality
pnpm lint             # Run ESLint
pnpm lint:fix         # Fix ESLint issues
pnpm format           # Check Prettier formatting
pnpm format:fix       # Fix Prettier formatting
pnpm typecheck        # Run TypeScript type check
pnpm validate         # Run all checks (lint + format + typecheck)
```

## Configuration

### Environment Variables

Create a `.env.local` file for local configuration:

```bash
# Optional: Default AgentOS endpoint
NEXT_PUBLIC_DEFAULT_ENDPOINT=http://localhost:7777

# Optional: Default auth token
NEXT_PUBLIC_AUTH_TOKEN=your-token-here
```

### Tailwind CSS

Custom colors and theme are defined in `tailwind.config.ts`:

```typescript
// tailwind.config.ts
export default {
  theme: {
    extend: {
      colors: {
        primary: 'var(--primary)',
        background: 'var(--background)',
        accent: 'var(--accent)',
        // ...
      }
    }
  }
}
```

## Development Workflow

### 1. Creating a New Component

```bash
# Create component directory
mkdir -p src/components/chat/MyComponent

# Create files
touch src/components/chat/MyComponent/MyComponent.tsx
touch src/components/chat/MyComponent/index.ts
```

```typescript
// MyComponent.tsx
import type { FC } from 'react'

interface MyComponentProps {
  title: string
}

const MyComponent: FC<MyComponentProps> = ({ title }) => {
  return <div>{title}</div>
}

export default MyComponent
```

```typescript
// index.ts
export { default } from './MyComponent'
```

### 2. Creating a New Hook

```typescript
// src/hooks/useMyHook.ts
import { useCallback, useState } from 'react'

export const useMyHook = () => {
  const [state, setState] = useState('')

  const action = useCallback(() => {
    // Do something
  }, [])

  return { state, action }
}

export default useMyHook
```

### 3. Adding a New Store

```typescript
// src/store/useMyStore.ts
import { create } from 'zustand'

interface MyState {
  value: string
  setValue: (value: string) => void
}

export const useMyStore = create<MyState>()((set) => ({
  value: '',
  setValue: (value) => set({ value })
}))
```

### 4. Adding New Types

```typescript
// src/types/domain/myType.ts
export interface MyType {
  id: string
  name: string
}

// Export from domain/index.ts
export * from './myType'
```

## Code Style

### Component Guidelines

1. **Use functional components** with TypeScript
2. **Use named exports** for types, default exports for components
3. **Co-locate related files** in component directories
4. **Use memo** for expensive components
5. **Extract hooks** for reusable logic

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Components | PascalCase | `ChatArea.tsx` |
| Hooks | camelCase with `use` prefix | `useAIStreamHandler.ts` |
| Types | PascalCase | `ChatMessage` |
| Stores | camelCase with `use` prefix | `useChatStore.ts` |
| Utilities | camelCase | `constructEndpointUrl.ts` |

### File Organization

```typescript
// Component file structure
'use client' // If using client-side features

import { ... } from 'react'           // React imports
import { ... } from '@/components'    // Local imports
import { ... } from '@/store'         // Store imports
import type { ... } from '@/types'    // Type imports

interface Props {                      // Props interface
  // ...
}

const Component: FC<Props> = () => {   // Component definition
  // Hooks
  // State
  // Effects
  // Handlers
  // Render
}

export default Component               // Default export
```

## Debugging

### React DevTools

Install the React DevTools browser extension for component inspection.

### Zustand DevTools

Add devtools middleware for store debugging:

```typescript
import { devtools } from 'zustand/middleware'

const useMyStore = create<State>()(
  devtools(
    (set) => ({ ... }),
    { name: 'MyStore' }
  )
)
```

### Network Debugging

Use browser DevTools Network tab to inspect:
- API requests to AgentOS
- Streaming responses (look for `fetch` requests with ReadableStream)

### Console Logging

```typescript
// Temporary debug logging
console.log('[StreamHandler]', chunk.event, chunk)
```

## Common Tasks

### Adding a New API Endpoint

1. Add route in `src/api/routes.ts`:
```typescript
export const APIRoutes = {
  // ...existing routes
  NewEndpoint: (url: string) => `${url}/new-endpoint`,
}
```

2. Add function in `src/api/os.ts`:
```typescript
export const newEndpointAPI = async (
  endpoint: string,
  authToken?: string
): Promise<ResponseType> => {
  const url = APIRoutes.NewEndpoint(endpoint)
  const response = await fetch(url, {
    method: 'GET',
    headers: createHeaders(authToken)
  })
  // ...
}
```

### Adding a New Event Handler

1. Add event to `src/types/api/events.ts`:
```typescript
export enum RunEvent {
  // ...existing events
  NewEvent = 'NewEvent',
}
```

2. Add handler in `useAIStreamHandler.tsx`:
```typescript
if (chunk.event === RunEvent.NewEvent) {
  // Handle the event
}
```

### Modifying the Chat Message Structure

1. Update type in `src/types/domain/message.ts`:
```typescript
export interface ChatMessage {
  // ...existing fields
  newField?: string
}
```

2. Update `MessageBuilder` in `src/lib/chat/MessageBuilder.ts`:
```typescript
withNewField(value: string): this {
  this.message.newField = value
  return this
}
```

## Troubleshooting

### Common Issues

**Port 3000 already in use:**
```bash
# Kill the process or use different port
pnpm dev -- -p 3001
```

**Dependencies not found:**
```bash
# Clear node_modules and reinstall
rm -rf node_modules pnpm-lock.yaml
pnpm install
```

**TypeScript errors:**
```bash
# Check for type errors
pnpm typecheck

# Sometimes clearing cache helps
rm -rf .next
pnpm dev
```

**Styles not updating:**
```bash
# Restart dev server
# Tailwind JIT sometimes needs restart for new classes
```
