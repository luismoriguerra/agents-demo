# Streaming Architecture

This document explains how Agent UI handles streaming responses from the AgentOS backend.

## Overview

Agent UI uses a custom streaming implementation to process Server-Sent Events (SSE) style JSON responses from the backend. The streaming pipeline handles real-time content updates, tool calls, reasoning steps, and media.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Streaming Pipeline                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────────────┐│
│  │ fetch()      │──>│ ReadableStream│──>│ useAIResponseStream    ││
│  │ POST /runs   │   │ Reader       │   │ (JSON parsing)          ││
│  └──────────────┘   └──────────────┘   └──────────────────────────┘│
│                                                   │                 │
│                                                   v                 │
│                     ┌──────────────────────────────────────────────┐│
│                     │ useAIStreamHandler                           ││
│                     │ (Event routing & orchestration)              ││
│                     └──────────────────────────────────────────────┘│
│                           │         │         │         │          │
│                           v         v         v         v          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │useMessage   │ │useToolCall  │ │useSession   │ │Store        │  │
│  │Updater      │ │Manager      │ │Tracker      │ │Updates      │  │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## Key Components

### 1. useAIResponseStream

Low-level hook for reading and parsing the streaming response.

**Location**: `src/hooks/useAIResponseStream.tsx`

```typescript
const { streamResponse } = useAIResponseStream()

await streamResponse({
  apiUrl: runUrl,
  headers: { Authorization: `Bearer ${token}` },
  requestBody: formData,
  onChunk: (chunk: RunResponse) => {
    // Process each parsed JSON object
  },
  onError: (error) => {
    // Handle errors
  },
  onComplete: () => {
    // Streaming finished
  }
})
```

**How it works:**

1. Makes a POST request to the run endpoint
2. Gets a ReadableStream from the response body
3. Uses TextDecoder to convert bytes to text
4. Accumulates text in a buffer
5. Extracts complete JSON objects using brace-counting
6. Calls `onChunk` for each parsed object

### 2. JSON Stream Parsing

The parser handles partial JSON by tracking nested braces and string escaping:

```typescript
// src/lib/stream/JsonStreamParser.ts
export class JsonStreamParser<T> {
  private buffer = ''

  parse(chunk: string, onObject: (obj: T) => void): void {
    this.buffer += chunk
    // Find complete JSON objects
    // Handle nested braces { { } }
    // Handle escaped strings "hello \"world\""
  }
}
```

### 3. useAIStreamHandler

Main orchestrator that routes events to appropriate handlers.

**Location**: `src/hooks/useAIStreamHandler.tsx`

```typescript
const handleChunk = (chunk: RunResponse) => {
  const event = chunk.event

  if (isSessionStartEvent(event)) {
    // Track new session
    setSessionId(chunk.session_id)
    trackNewSession(chunk.session_id, message, chunk.created_at)
  }

  if (isToolCallEvent(event)) {
    // Update tool calls
    updateToolCalls(chunk)
  }

  if (isContentEvent(event)) {
    // Append content to message
    updateContent(chunk, lastContent)
  }

  if (isCompletionEvent(event)) {
    // Finalize the message
    finalizeMessage(chunk)
  }
}
```

## Event Types

The backend sends different event types during streaming:

### Run Events

| Event | Description |
|-------|-------------|
| `RunStarted` | Run has started, includes session_id |
| `RunContent` | New content chunk available |
| `RunCompleted` | Run finished successfully |
| `RunError` | An error occurred |
| `RunCancelled` | Run was cancelled |

### Tool Events

| Event | Description |
|-------|-------------|
| `ToolCallStarted` | A tool call has started |
| `ToolCallCompleted` | A tool call has finished |

### Reasoning Events

| Event | Description |
|-------|-------------|
| `ReasoningStarted` | Reasoning phase started |
| `ReasoningStep` | A reasoning step was added |
| `ReasoningCompleted` | Reasoning phase finished |

### Team Events

Team events mirror agent events with a `Team` prefix:
- `TeamRunStarted`, `TeamRunContent`, `TeamRunCompleted`, etc.

## Content Display Flow

```
RunContent Event
      │
      v
┌─────────────────┐
│ updateContent() │
│ in useMessage   │
│ Updater         │
└─────────────────┘
      │
      v
┌─────────────────┐
│ setMessages()   │
│ Zustand store   │
└─────────────────┘
      │
      v
┌─────────────────┐
│ MessageArea     │
│ Component       │
└─────────────────┘
      │
      v
┌─────────────────┐
│ AgentMessage    │
│ MarkdownRender  │
└─────────────────┘
```

### Message Updates

Content is updated incrementally to avoid flicker:

```typescript
// src/hooks/useMessageUpdater.ts
const updateContent = (chunk: RunResponse, lastContent: string): string => {
  setMessages((prevMessages) => {
    const lastMessage = newMessages[newMessages.length - 1]

    if (typeof chunk.content === 'string') {
      // Only append NEW content (avoid duplicates)
      const uniqueContent = chunk.content.replace(lastContent, '')
      lastMessage.content += uniqueContent
    }

    return newMessages
  })
}
```

## UI Components

### MessageArea

Displays the list of messages with auto-scroll:

```typescript
// src/components/chat/ChatArea/MessageArea.tsx
const MessageArea = () => {
  const { messages } = useStore()

  return (
    <StickToBottom> {/* Auto-scrolls during streaming */}
      <Messages messages={messages} />
    </StickToBottom>
  )
}
```

### AgentMessage

Renders agent responses with markdown support:

```typescript
// src/components/chat/ChatArea/Messages/MessageItem.tsx
const AgentMessage = ({ message }) => {
  if (message.streamingError) {
    return <ErrorDisplay />
  }

  if (message.content) {
    return <MarkdownRenderer>{message.content}</MarkdownRenderer>
  }

  // Show thinking loader while waiting
  return <AgentThinkingLoader />
}
```

### AgentThinkingLoader

Animated loading indicator shown while waiting for content:

```typescript
// src/components/chat/ChatArea/Messages/AgentThinkingLoader.tsx
const AgentThinkingLoader = () => (
  <div className="flex items-center gap-1">
    <motion.div animate={{ opacity: [0.4, 1, 0.4] }} />
    <motion.div animate={{ opacity: [0.4, 1, 0.4] }} />
    <motion.div animate={{ opacity: [0.4, 1, 0.4] }} />
  </div>
)
```

## Error Handling

Streaming errors are handled at multiple levels:

### 1. Network Errors

```typescript
// In useAIResponseStream
try {
  const response = await fetch(apiUrl, options)
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
} catch (error) {
  onError(error)
}
```

### 2. Run Errors

```typescript
// In useAIStreamHandler
if (chunk.event === RunEvent.RunError) {
  handleError(chunk.content || 'Error during run')
  handleSessionError() // Clean up session
}
```

### 3. UI Display

```typescript
// Message with error state
{
  role: 'agent',
  content: '',
  streamingError: true
}

// Displayed as:
<p className="text-destructive">
  Oops! Something went wrong while streaming.
</p>
```

## Performance Considerations

### 1. Incremental Updates

Content is appended incrementally rather than replaced:

```typescript
lastMessage.content += uniqueContent
```

### 2. Memoization

Components use `memo` to prevent unnecessary re-renders:

```typescript
const AgentMessage = memo(({ message }) => { ... })
```

### 3. Ref-based Tracking

Session IDs are tracked in refs to avoid dependency array issues:

```typescript
const newSessionIdRef = useRef<string | null>(null)
```

### 4. Auto-scroll

`use-stick-to-bottom` library handles smooth scrolling during streaming.
