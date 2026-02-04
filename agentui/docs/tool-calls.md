# Tool Calls

This document explains how Agent UI handles and displays tool calls from AI agents.

## Overview

Tool calls represent actions taken by the AI agent, such as searching the web, executing code, or accessing external services. The UI displays these as badges in the message stream.

## Data Structure

### ToolCall Interface

```typescript
// src/types/domain/message.ts
export interface ToolCall {
  role: 'user' | 'tool' | 'system' | 'assistant'
  content: string | null
  tool_call_id: string
  tool_name: string
  tool_args: Record<string, string>
  tool_call_error: boolean
  metrics: {
    time: number
  }
  created_at: number
}
```

### In Chat Messages

Tool calls are stored in the `tool_calls` array of a `ChatMessage`:

```typescript
interface ChatMessage {
  role: 'user' | 'agent' | 'system' | 'tool'
  content: string
  tool_calls?: ToolCall[]
  // ... other fields
}
```

## Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    Tool Call Processing                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ToolCallStarted/Completed Event                               │
│              │                                                   │
│              v                                                   │
│   ┌─────────────────────┐                                       │
│   │ useToolCallManager  │                                       │
│   │ processChunkToolCalls│                                       │
│   └─────────────────────┘                                       │
│              │                                                   │
│              v                                                   │
│   ┌─────────────────────┐                                       │
│   │ Deduplication       │                                       │
│   │ (by tool_call_id)   │                                       │
│   └─────────────────────┘                                       │
│              │                                                   │
│              v                                                   │
│   ┌─────────────────────┐                                       │
│   │ Store Update        │                                       │
│   │ message.tool_calls  │                                       │
│   └─────────────────────┘                                       │
│              │                                                   │
│              v                                                   │
│   ┌─────────────────────┐                                       │
│   │ ToolCallBadge       │                                       │
│   │ Component           │                                       │
│   └─────────────────────┘                                       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Tool Call Manager Hook

The `useToolCallManager` hook handles tool call processing and deduplication.

**Location**: `src/hooks/useToolCallManager.ts`

```typescript
export const useToolCallManager = () => {
  /**
   * Generate a unique identifier for a tool call
   */
  const getToolCallId = (toolCall: ToolCall): string => {
    return toolCall.tool_call_id || `${toolCall.tool_name}-${toolCall.created_at}`
  }

  /**
   * Check if a tool call already exists
   */
  const findExistingToolCall = (toolCall: ToolCall, toolCalls: ToolCall[]): number => {
    const toolCallId = getToolCallId(toolCall)
    return toolCalls.findIndex((tc) =>
      tc.tool_call_id === toolCall.tool_call_id ||
      getToolCallId(tc) === toolCallId
    )
  }

  /**
   * Process a single tool call - add or update
   */
  const processToolCall = (toolCall: ToolCall, prevToolCalls: ToolCall[] = []): ToolCall[] => {
    const existingIndex = findExistingToolCall(toolCall, prevToolCalls)

    if (existingIndex >= 0) {
      // Update existing tool call
      const updated = [...prevToolCalls]
      updated[existingIndex] = { ...updated[existingIndex], ...toolCall }
      return updated
    }

    // Add new tool call
    return [...prevToolCalls, toolCall]
  }

  /**
   * Process tool calls from a chunk (handles both formats)
   */
  const processChunkToolCalls = (
    chunk: RunResponse,
    existingToolCalls: ToolCall[] = []
  ): ToolCall[] => {
    let updated = [...existingToolCalls]

    // Handle single tool object format
    if (chunk.tool) {
      updated = processToolCall(chunk.tool, updated)
    }

    // Handle tools array format
    if (chunk.tools?.length > 0) {
      for (const toolCall of chunk.tools) {
        updated = processToolCall(toolCall, updated)
      }
    }

    return updated
  }

  return { processToolCall, processChunkToolCalls }
}
```

## Event Handling

Tool calls are received via streaming events:

```typescript
// In useAIStreamHandler.tsx
if (chunk.event === RunEvent.ToolCallStarted ||
    chunk.event === RunEvent.ToolCallCompleted) {
  updateToolCalls(chunk)
}
```

### Event Types

| Event | Description |
|-------|-------------|
| `ToolCallStarted` | Agent started executing a tool |
| `ToolCallCompleted` | Tool execution finished |
| `TeamToolCallStarted` | Team member started a tool |
| `TeamToolCallCompleted` | Team member finished a tool |

### Event Payload

```typescript
{
  event: 'ToolCallStarted',
  tool: {
    tool_call_id: 'call_abc123',
    tool_name: 'web_search',
    tool_args: { query: 'latest news' },
    tool_call_error: false,
    created_at: 1706234567
  }
}
```

## UI Components

### AgentMessageWrapper

Renders tool calls above the message content:

```typescript
// src/components/chat/ChatArea/Messages/AgentMessageWrapper.tsx
const AgentMessageWrapper = ({ message }) => {
  return (
    <div className="flex flex-col gap-y-9">
      {/* Tool Calls Section */}
      {message.tool_calls && message.tool_calls.length > 0 && (
        <div className="flex items-start gap-3">
          <Tooltip content="Tool Calls">
            <Icon type="hammer" />
          </Tooltip>

          <div className="flex flex-wrap gap-2">
            {message.tool_calls.map((toolCall, index) => (
              <ToolCallBadge
                key={toolCall.tool_call_id || `${toolCall.tool_name}-${index}`}
                tools={toolCall}
              />
            ))}
          </div>
        </div>
      )}

      {/* Message Content */}
      <AgentMessage message={message} />
    </div>
  )
}
```

### ToolCallBadge

Simple badge showing the tool name:

```typescript
// src/components/chat/ChatArea/Messages/ToolCallBadge.tsx
import { memo } from 'react'
import type { ToolCallProps } from '@/types/os'

const ToolCallBadge = memo(({ tools }: ToolCallProps) => (
  <div className="cursor-default rounded-full bg-accent px-2 py-1.5 text-xs">
    <p className="font-dmmono uppercase text-primary/80">
      {tools.tool_name}
    </p>
  </div>
))

ToolCallBadge.displayName = 'ToolCallBadge'
export default ToolCallBadge
```

## Visual Display

Tool calls appear as pill-shaped badges:

```
┌─────────────────────────────────────────────────────────┐
│ 🔨 Tool Calls                                           │
│                                                         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐    │
│  │ WEB_SEARCH   │ │ CODE_EXEC    │ │ FILE_READ    │    │
│  └──────────────┘ └──────────────┘ └──────────────┘    │
│                                                         │
│ 🤖 Agent Response                                       │
│                                                         │
│  I searched the web and found the following results...  │
└─────────────────────────────────────────────────────────┘
```

## Deduplication Logic

Tool calls can be received multiple times (e.g., started and completed). The deduplication logic ensures each tool call is shown once:

```typescript
const findExistingToolCall = (toolCall: ToolCall, toolCalls: ToolCall[]): number => {
  const toolCallId = getToolCallId(toolCall)

  return toolCalls.findIndex((tc) =>
    // Match by tool_call_id if available
    (tc.tool_call_id && tc.tool_call_id === toolCall.tool_call_id) ||
    // Fallback to name + timestamp matching
    (!tc.tool_call_id &&
      toolCall.tool_name &&
      toolCall.created_at &&
      getToolCallId(tc) === toolCallId)
  )
}
```

## Session Loading

When loading a previous session, tool calls are extracted from the response:

```typescript
// src/hooks/useSessionLoader.tsx
const transformToMessages = (chatEntries: ChatEntry[]): ChatMessage[] => {
  return chatEntries.map((entry) => ({
    role: 'agent',
    content: entry.response.content,
    tool_calls: entry.response.tools || [],
    // ... other fields
  }))
}
```

## Future Enhancements

Potential improvements to tool call display:

1. **Expandable Details**: Show tool arguments and results on click
2. **Status Indicators**: Show loading spinner while tool is executing
3. **Error Display**: Highlight failed tool calls with error details
4. **Execution Time**: Display how long each tool took
5. **Grouping**: Group related tool calls together
