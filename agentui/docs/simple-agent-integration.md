# Simple Agent Integration

This guide shows how to create a simple page that calls an agent and displays the streaming response.

## Quick Start

The easiest way to call an agent is using the `useSimpleAgentCall` hook:

```tsx
'use client'

import { useSimpleAgentCall } from '@/hooks/useSimpleAgentCall'

export default function MyPage() {
  const { response, isLoading, error, sendMessage } = useSimpleAgentCall({
    baseUrl: 'http://localhost:7777',
    agentId: 'your-agent-id',
  })

  return (
    <div>
      <button onClick={() => sendMessage('Hello!')}>
        {isLoading ? 'Loading...' : 'Send'}
      </button>
      
      {error && <p className="text-red-500">{error}</p>}
      
      <div>{response}</div>
    </div>
  )
}
```

## Example Pages

Three example pages are available in the codebase:

| Page | Path | Description |
|------|------|-------------|
| Minimal | `/simple-agent-minimal` | Uses `useSimpleAgentCall` hook |
| With Hooks | `/simple-agent-hooks` | Uses existing `useAIResponseStream` |
| Standalone | `/simple-agent` | Self-contained, no dependencies |

## useSimpleAgentCall Hook

### Location

`src/hooks/useSimpleAgentCall.ts`

### Interface

```typescript
interface UseSimpleAgentCallOptions {
  /** AgentOS base URL (e.g., 'http://localhost:7777') */
  baseUrl: string
  /** Agent ID to call */
  agentId: string
  /** Optional authentication token */
  authToken?: string
}

interface UseSimpleAgentCallResult {
  /** Current response text (updates during streaming) */
  response: string
  /** Whether a request is in progress */
  isLoading: boolean
  /** Error message if any */
  error: string | null
  /** Send a message to the agent */
  sendMessage: (message: string) => Promise<void>
  /** Clear the current response and error */
  clear: () => void
}
```

### Usage Examples

#### Basic Usage

```tsx
const { response, isLoading, sendMessage } = useSimpleAgentCall({
  baseUrl: 'http://localhost:7777',
  agentId: 'my-agent-id',
})

// Send a message
await sendMessage('What is the weather today?')

// Response updates in real-time as it streams
console.log(response)
```

#### With Authentication

```tsx
const { response, sendMessage } = useSimpleAgentCall({
  baseUrl: 'http://localhost:7777',
  agentId: 'my-agent-id',
  authToken: 'your-bearer-token',
})
```

#### With Error Handling

```tsx
const { response, error, sendMessage } = useSimpleAgentCall({
  baseUrl: 'http://localhost:7777',
  agentId: 'my-agent-id',
})

if (error) {
  console.error('Agent error:', error)
}
```

#### With Form Input

```tsx
const [message, setMessage] = useState('')
const { response, isLoading, sendMessage } = useSimpleAgentCall({
  baseUrl: 'http://localhost:7777',
  agentId: 'my-agent-id',
})

const handleSubmit = (e: React.FormEvent) => {
  e.preventDefault()
  if (message.trim()) {
    sendMessage(message)
    setMessage('')
  }
}

return (
  <form onSubmit={handleSubmit}>
    <input
      value={message}
      onChange={(e) => setMessage(e.target.value)}
      disabled={isLoading}
    />
    <button type="submit" disabled={isLoading}>
      Send
    </button>
  </form>
)
```

## Complete Example Page

```tsx
'use client'

import { useState } from 'react'
import { useSimpleAgentCall } from '@/hooks/useSimpleAgentCall'

export default function AgentChatPage() {
  const [message, setMessage] = useState('')

  const { response, isLoading, error, sendMessage, clear } = useSimpleAgentCall({
    baseUrl: 'http://localhost:7777',
    agentId: 'your-agent-id',
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (message.trim()) {
      sendMessage(message)
    }
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-bold mb-6">Agent Chat</h1>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="flex gap-2 mb-6">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Type your message..."
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-2"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={isLoading || !message.trim()}
            className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 px-6 py-2 rounded-lg"
          >
            {isLoading ? '...' : 'Send'}
          </button>
          <button
            type="button"
            onClick={clear}
            className="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg"
          >
            Clear
          </button>
        </form>

        {/* Error Display */}
        {error && (
          <div className="bg-red-900/50 border border-red-500 rounded-lg p-4 mb-4">
            {error}
          </div>
        )}

        {/* Response Display */}
        <div className="bg-gray-800 rounded-lg p-6 min-h-[300px] whitespace-pre-wrap">
          {response || (
            <span className="text-gray-500">Response will appear here...</span>
          )}
          {isLoading && <span className="animate-pulse">▊</span>}
        </div>
      </div>
    </div>
  )
}
```

## How It Works

### 1. Request

The hook sends a POST request to the agent's run endpoint:

```
POST {baseUrl}/agents/{agentId}/runs
Content-Type: multipart/form-data

message=Hello
stream=true
```

### 2. Streaming Response

The backend returns a stream of JSON objects:

```json
{"event":"RunStarted","session_id":"sess_123","created_at":1706234567}
{"event":"RunContent","content":"Hello","created_at":1706234568}
{"event":"RunContent","content":"Hello, how","created_at":1706234569}
{"event":"RunContent","content":"Hello, how can I help?","created_at":1706234570}
{"event":"RunCompleted","content":"Hello, how can I help?","created_at":1706234571}
```

### 3. Content Updates

The hook processes each event:

| Event | Action |
|-------|--------|
| `RunContent` | Append new content to response |
| `RunCompleted` | Set final response |
| `RunError` | Set error state |

### 4. Deduplication

Content is deduplicated to avoid showing repeated text:

```typescript
// Only append the NEW part of the content
const newContent = chunk.content.slice(lastContent.length)
setResponse((prev) => prev + newContent)
```

## Architecture Diagram

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Your Page     │     │ useSimpleAgent  │     │    AgentOS      │
│                 │     │ Call Hook       │     │    Backend      │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         │ sendMessage('Hi')     │                       │
         │──────────────────────>│                       │
         │                       │ POST /agents/id/runs  │
         │                       │──────────────────────>│
         │                       │                       │
         │                       │   Stream: RunContent  │
         │                       │<──────────────────────│
         │ response updates      │                       │
         │<──────────────────────│   Stream: RunContent  │
         │                       │<──────────────────────│
         │ response updates      │                       │
         │<──────────────────────│  Stream: RunCompleted │
         │                       │<──────────────────────│
         │ final response        │                       │
         │<──────────────────────│                       │
         │                       │                       │
```

## Alternative: Manual Implementation

If you need more control, you can implement streaming manually:

```typescript
const callAgent = async (message: string) => {
  const formData = new FormData()
  formData.append('message', message)
  formData.append('stream', 'true')

  const res = await fetch(`${baseUrl}/agents/${agentId}/runs`, {
    method: 'POST',
    body: formData,
  })

  const reader = res.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })

    // Parse JSON objects from buffer
    // ... (see full implementation in /simple-agent page)
  }
}
```

## Using with Teams

To call a team instead of an agent, modify the URL:

```typescript
// For agents
`${baseUrl}/agents/${agentId}/runs`

// For teams
`${baseUrl}/teams/${teamId}/runs`
```

You can create a `useSimpleTeamCall` hook by adapting the agent hook.

## Tips

### 1. Loading States

Always show a loading indicator during streaming:

```tsx
{isLoading && <span className="animate-pulse">▊</span>}
```

### 2. Error Handling

Display errors prominently:

```tsx
{error && (
  <div className="bg-red-100 border border-red-400 text-red-700 p-4 rounded">
    {error}
  </div>
)}
```

### 3. Disable Input During Loading

Prevent double-sends:

```tsx
<button disabled={isLoading}>Send</button>
<input disabled={isLoading} />
```

### 4. Preserve Whitespace

Use `whitespace-pre-wrap` for proper formatting:

```tsx
<div className="whitespace-pre-wrap">{response}</div>
```

### 5. Auto-scroll

For long responses, scroll to bottom:

```tsx
const responseRef = useRef<HTMLDivElement>(null)

useEffect(() => {
  responseRef.current?.scrollIntoView({ behavior: 'smooth' })
}, [response])
```

## Troubleshooting

### No Response

- Check that the AgentOS backend is running
- Verify the `baseUrl` is correct
- Check browser console for CORS errors

### CORS Errors

Ensure AgentOS allows requests from your frontend origin:

```python
# In AgentOS configuration
CORS_ORIGINS = ["http://localhost:3000"]
```

### Authentication Errors

If you get 401 errors, make sure to pass the auth token:

```typescript
useSimpleAgentCall({
  baseUrl: '...',
  agentId: '...',
  authToken: 'your-token-here',
})
```

### Partial Responses

If responses seem cut off, check for network issues or increase backend timeouts.
