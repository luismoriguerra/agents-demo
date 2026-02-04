# Testing Guide

This guide covers testing strategies and approaches for the Agent UI application.

## Current Testing Status

The Agent UI currently focuses on:
- **Type checking** via TypeScript
- **Linting** via ESLint
- **Formatting** via Prettier

## Validation Commands

```bash
# Run all validation checks
pnpm validate

# Individual checks
pnpm lint        # ESLint
pnpm format      # Prettier check
pnpm typecheck   # TypeScript
```

## Manual Testing

### Testing the Chat Flow

1. **Start AgentOS backend** on `http://localhost:7777`

2. **Start Agent UI**:
   ```bash
   pnpm dev
   ```

3. **Configure endpoint**:
   - Enter the AgentOS URL in the sidebar
   - Verify the status indicator turns green

4. **Test agent selection**:
   - Switch between Agent and Team modes
   - Select different agents/teams from the dropdown

5. **Test chat**:
   - Send a message
   - Verify streaming content appears
   - Verify tool calls are displayed
   - Verify reasoning steps appear (if enabled)

6. **Test sessions**:
   - Start a new chat (creates new session)
   - Switch between sessions
   - Delete a session

### Testing Streaming

To test streaming behavior:

1. **Normal flow**: Send a message and verify content streams in
2. **Long response**: Ask for a detailed explanation
3. **Tool calls**: Ask to perform an action (e.g., "search the web for...")
4. **Errors**: Test with invalid endpoint to see error handling

### Testing Error Scenarios

| Scenario | Expected Behavior |
|----------|-------------------|
| Invalid endpoint | Status indicator red, error toast |
| Network disconnect | Streaming error message displayed |
| Invalid auth token | 401 error, appropriate error message |
| Backend error | Error message in chat, session cleanup |

## Future Testing Setup

### Recommended Testing Stack

```json
{
  "devDependencies": {
    "@testing-library/react": "^14.0.0",
    "@testing-library/jest-dom": "^6.0.0",
    "vitest": "^1.0.0",
    "jsdom": "^23.0.0",
    "msw": "^2.0.0"
  }
}
```

### Vitest Configuration

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: true,
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
})
```

### Example Test Structure

```
src/
├── __tests__/
│   ├── components/
│   │   ├── ChatArea.test.tsx
│   │   └── MessageItem.test.tsx
│   ├── hooks/
│   │   ├── useToolCallManager.test.ts
│   │   └── useMessageUpdater.test.ts
│   └── lib/
│       ├── JsonStreamParser.test.ts
│       └── MessageBuilder.test.ts
└── test/
    ├── setup.ts
    ├── mocks/
    │   └── handlers.ts
    └── utils/
        └── render.tsx
```

## Example Unit Tests

### Testing JsonStreamParser

```typescript
// src/__tests__/lib/JsonStreamParser.test.ts
import { describe, it, expect } from 'vitest'
import { JsonStreamParser } from '@/lib/stream/JsonStreamParser'

describe('JsonStreamParser', () => {
  it('parses complete JSON objects', () => {
    const parser = new JsonStreamParser()
    const results: unknown[] = []

    parser.parse('{"event":"test"}', (obj) => results.push(obj))

    expect(results).toHaveLength(1)
    expect(results[0]).toEqual({ event: 'test' })
  })

  it('handles partial JSON across chunks', () => {
    const parser = new JsonStreamParser()
    const results: unknown[] = []

    parser.parse('{"event":', (obj) => results.push(obj))
    expect(results).toHaveLength(0)

    parser.parse('"test"}', (obj) => results.push(obj))
    expect(results).toHaveLength(1)
    expect(results[0]).toEqual({ event: 'test' })
  })

  it('handles nested objects', () => {
    const parser = new JsonStreamParser()
    const results: unknown[] = []

    parser.parse('{"data":{"nested":"value"}}', (obj) => results.push(obj))

    expect(results).toHaveLength(1)
    expect(results[0]).toEqual({ data: { nested: 'value' } })
  })

  it('handles escaped strings', () => {
    const parser = new JsonStreamParser()
    const results: unknown[] = []

    parser.parse('{"text":"hello \\"world\\""}', (obj) => results.push(obj))

    expect(results).toHaveLength(1)
    expect(results[0]).toEqual({ text: 'hello "world"' })
  })
})
```

### Testing MessageBuilder

```typescript
// src/__tests__/lib/MessageBuilder.test.ts
import { describe, it, expect } from 'vitest'
import { MessageBuilder, createUserMessage } from '@/lib/chat/MessageBuilder'

describe('MessageBuilder', () => {
  it('builds a complete message', () => {
    const message = new MessageBuilder()
      .role('agent')
      .content('Hello')
      .createdNow()
      .build()

    expect(message.role).toBe('agent')
    expect(message.content).toBe('Hello')
    expect(message.created_at).toBeDefined()
  })

  it('throws error without role', () => {
    expect(() => {
      new MessageBuilder().content('test').build()
    }).toThrow('Message role is required')
  })

  it('appends content', () => {
    const message = new MessageBuilder()
      .role('agent')
      .content('Hello')
      .appendContent(' World')
      .build()

    expect(message.content).toBe('Hello World')
  })
})

describe('createUserMessage', () => {
  it('creates a user message', () => {
    const message = createUserMessage('Test message')

    expect(message.role).toBe('user')
    expect(message.content).toBe('Test message')
    expect(message.created_at).toBeDefined()
  })
})
```

### Testing useToolCallManager

```typescript
// src/__tests__/hooks/useToolCallManager.test.ts
import { describe, it, expect } from 'vitest'
import { renderHook } from '@testing-library/react'
import { useToolCallManager } from '@/hooks/useToolCallManager'
import type { ToolCall, RunResponse } from '@/types/os'

const createToolCall = (overrides: Partial<ToolCall> = {}): ToolCall => ({
  role: 'tool',
  content: null,
  tool_call_id: 'call_123',
  tool_name: 'test_tool',
  tool_args: {},
  tool_call_error: false,
  metrics: { time: 100 },
  created_at: Date.now(),
  ...overrides,
})

describe('useToolCallManager', () => {
  it('adds new tool calls', () => {
    const { result } = renderHook(() => useToolCallManager())
    const toolCall = createToolCall()

    const updated = result.current.processToolCall(toolCall, [])

    expect(updated).toHaveLength(1)
    expect(updated[0]).toEqual(toolCall)
  })

  it('updates existing tool calls', () => {
    const { result } = renderHook(() => useToolCallManager())
    const original = createToolCall({ tool_name: 'original' })
    const updated = createToolCall({ tool_name: 'updated' })

    const existing = [original]
    const newList = result.current.processToolCall(updated, existing)

    expect(newList).toHaveLength(1)
    expect(newList[0].tool_name).toBe('updated')
  })

  it('deduplicates by tool_call_id', () => {
    const { result } = renderHook(() => useToolCallManager())
    const tool1 = createToolCall({ tool_call_id: 'same_id' })
    const tool2 = createToolCall({ tool_call_id: 'same_id' })

    let list = result.current.processToolCall(tool1, [])
    list = result.current.processToolCall(tool2, list)

    expect(list).toHaveLength(1)
  })
})
```

## Integration Testing with MSW

### Mock Service Worker Setup

```typescript
// src/test/mocks/handlers.ts
import { http, HttpResponse } from 'msw'

export const handlers = [
  http.get('*/health', () => {
    return HttpResponse.json({ status: 'ok' })
  }),

  http.get('*/agents', () => {
    return HttpResponse.json([
      { id: 'agent-1', name: 'Test Agent' }
    ])
  }),

  http.post('*/agents/:id/runs', async ({ request }) => {
    const encoder = new TextEncoder()
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(encoder.encode('{"event":"RunStarted","session_id":"sess_123"}'))
        controller.enqueue(encoder.encode('{"event":"RunContent","content":"Hello!"}'))
        controller.enqueue(encoder.encode('{"event":"RunCompleted","content":"Hello!"}'))
        controller.close()
      }
    })

    return new HttpResponse(stream, {
      headers: { 'Content-Type': 'application/json' }
    })
  })
]
```

```typescript
// src/test/setup.ts
import { setupServer } from 'msw/node'
import { handlers } from './mocks/handlers'

export const server = setupServer(...handlers)

beforeAll(() => server.listen())
afterEach(() => server.resetHandlers())
afterAll(() => server.close())
```

## Component Testing

### Testing Components with Zustand

```typescript
// src/test/utils/render.tsx
import { render } from '@testing-library/react'
import { useStore } from '@/store'

// Reset store between tests
export const resetStores = () => {
  useStore.setState({
    messages: [],
    isStreaming: false,
    // ... reset other state
  })
}

// Render with providers
export const renderWithProviders = (ui: React.ReactElement) => {
  return render(ui)
}
```

### Example Component Test

```typescript
// src/__tests__/components/ToolCallBadge.test.tsx
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import ToolCallBadge from '@/components/chat/ChatArea/Messages/ToolCallBadge'

describe('ToolCallBadge', () => {
  it('displays tool name', () => {
    const toolCall = {
      role: 'tool' as const,
      content: null,
      tool_call_id: 'call_123',
      tool_name: 'web_search',
      tool_args: {},
      tool_call_error: false,
      metrics: { time: 100 },
      created_at: Date.now(),
    }

    render(<ToolCallBadge tools={toolCall} />)

    expect(screen.getByText('WEB_SEARCH')).toBeInTheDocument()
  })
})
```

## E2E Testing (Playwright)

### Setup

```bash
pnpm add -D @playwright/test
npx playwright install
```

### Example E2E Test

```typescript
// e2e/chat.spec.ts
import { test, expect } from '@playwright/test'

test.describe('Chat', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:3000')
  })

  test('can send a message', async ({ page }) => {
    // Enter endpoint
    await page.click('[data-testid="endpoint-input"]')
    await page.fill('input', 'http://localhost:7777')
    await page.click('[data-testid="save-button"]')

    // Wait for agents to load
    await expect(page.locator('[data-testid="agent-selector"]')).toBeVisible()

    // Send message
    await page.fill('[data-testid="chat-input"]', 'Hello')
    await page.press('[data-testid="chat-input"]', 'Enter')

    // Verify response appears
    await expect(page.locator('[data-testid="agent-message"]')).toBeVisible()
  })
})
```

## Testing Checklist

### Before Committing

- [ ] `pnpm validate` passes
- [ ] Manual testing of changed features
- [ ] Error scenarios tested

### Before Release

- [ ] Full manual test of all features
- [ ] Test on different browsers
- [ ] Test with slow network (DevTools throttling)
- [ ] Test with invalid/missing backend
