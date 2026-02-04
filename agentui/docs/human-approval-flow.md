# Human Approval Flow

This guide explains how to implement human-in-the-loop approval for agent tool calls.

## Overview

Some agent tools require human approval before execution (e.g., sending emails, making payments, deleting data). Agent UI provides a hook and example page for handling this flow.

## Quick Start

```tsx
import { useAgentWithApproval } from '@/hooks/useAgentWithApproval'

function MyComponent() {
  const {
    response,
    isPaused,
    pendingApproval,
    sendMessage,
    approve,
    reject
  } = useAgentWithApproval({
    baseUrl: 'http://localhost:7777',
    agentId: 'my-agent-id'
  })

  if (isPaused && pendingApproval) {
    return (
      <div>
        <p>Tool "{pendingApproval.toolCall.tool_name}" needs approval</p>
        <button onClick={approve}>Approve</button>
        <button onClick={() => reject('Not allowed')}>Reject</button>
      </div>
    )
  }

  return (
    <div>
      <button onClick={() => sendMessage('Process this order')}>
        Start
      </button>
      <div>{response}</div>
    </div>
  )
}
```

## Example Page

Visit `/agent-with-approval` to see a complete working example.

## How It Works

### Flow Diagram

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│    User      │     │   Agent UI   │     │   AgentOS    │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       │ Send message       │                    │
       │───────────────────>│                    │
       │                    │ POST /runs         │
       │                    │───────────────────>│
       │                    │                    │
       │                    │ RunStarted         │
       │                    │<───────────────────│
       │                    │                    │
       │                    │ ToolCallStarted    │
       │                    │<───────────────────│
       │                    │                    │
       │                    │ RunPaused          │
       │                    │<───────────────────│
       │                    │                    │
       │ Show approval UI   │                    │
       │<───────────────────│                    │
       │                    │                    │
       │ User clicks Approve│                    │
       │───────────────────>│                    │
       │                    │ POST /continue     │
       │                    │───────────────────>│
       │                    │                    │
       │                    │ RunContinued       │
       │                    │<───────────────────│
       │                    │                    │
       │                    │ ToolCallCompleted  │
       │                    │<───────────────────│
       │                    │                    │
       │                    │ RunContent         │
       │                    │<───────────────────│
       │                    │                    │
       │                    │ RunCompleted       │
       │                    │<───────────────────│
       │                    │                    │
       │ Show response      │                    │
       │<───────────────────│                    │
       │                    │                    │
```

### Event Sequence

1. **RunStarted** - Agent run begins
2. **ToolCallStarted** - Agent wants to call a tool
3. **RunPaused** - Tool requires approval, run is paused
4. *(User approves or rejects)*
5. **RunContinued** - Run resumes after approval
6. **ToolCallCompleted** - Tool finished executing
7. **RunContent** - Agent provides response
8. **RunCompleted** - Run finished

## useAgentWithApproval Hook

### Location

`src/hooks/useAgentWithApproval.ts`

### Options

```typescript
interface UseAgentWithApprovalOptions {
  /** AgentOS base URL (e.g., 'http://localhost:7777') */
  baseUrl: string
  /** Agent ID to call */
  agentId: string
  /** Optional authentication token */
  authToken?: string
}
```

### Return Value

```typescript
interface UseAgentWithApprovalResult {
  /** Current response text */
  response: string
  
  /** Whether a request is in progress */
  isLoading: boolean
  
  /** Whether waiting for human approval */
  isPaused: boolean
  
  /** Error message if any */
  error: string | null
  
  /** Details about the pending approval */
  pendingApproval: {
    toolCall: ToolCall    // The tool that needs approval
    runId: string         // Run ID for continuing
    sessionId: string     // Session ID
  } | null
  
  /** All tool calls made during the run */
  toolCalls: ToolCall[]
  
  /** Send a message to the agent */
  sendMessage: (message: string, sessionId?: string) => Promise<void>
  
  /** Approve the pending tool call and continue */
  approve: () => Promise<void>
  
  /** Reject the pending tool call */
  reject: (reason?: string) => Promise<void>
  
  /** Clear all state */
  clear: () => void
}
```

### ToolCall Interface

```typescript
interface ToolCall {
  tool_call_id: string
  tool_name: string
  tool_args: Record<string, string>
  tool_call_error: boolean
  content: string | null
  created_at: number
}
```

## API Endpoints

### Start a Run

```http
POST /agents/{agent_id}/runs
Content-Type: multipart/form-data

message=Process this order
stream=true
```

### Continue After Approval

```http
POST /agents/{agent_id}/runs/{run_id}/continue
Content-Type: multipart/form-data

action=approve
stream=true
```

### Approve via Approval API

```http
POST /api/approvals/{approval_id}/approve
Content-Type: application/json

{
  "approved_by": "user@example.com"
}
```

### Reject via Approval API

```http
POST /api/approvals/{approval_id}/reject
Content-Type: application/json

{
  "rejected_by": "user@example.com",
  "reason": "Not authorized for this action"
}
```

### Resume Workflow (Alternative)

```http
POST /api/workflows/executions/{execution_id}/resume
Content-Type: application/json

{
  "resume_mode": "continue"
}
```

Resume modes:
- `continue` - Continue from current step
- `retry_failed` - Retry only failed steps
- `skip_failed` - Skip failed steps, continue
- `restart` - Restart from beginning

## UI Implementation

### Approval Dialog

```tsx
{isPaused && pendingApproval && (
  <div className="approval-dialog">
    <h3>Approval Required</h3>
    
    <div className="tool-info">
      <p><strong>Tool:</strong> {pendingApproval.toolCall.tool_name}</p>
      <p><strong>Arguments:</strong></p>
      <pre>{JSON.stringify(pendingApproval.toolCall.tool_args, null, 2)}</pre>
    </div>

    <div className="actions">
      <button onClick={approve} disabled={isLoading}>
        Approve
      </button>
      <button onClick={() => reject('Rejected by user')} disabled={isLoading}>
        Reject
      </button>
    </div>
  </div>
)}
```

### Tool Call Badges

```tsx
{toolCalls.map((tc) => (
  <span 
    key={tc.tool_call_id}
    className={tc.tool_call_error ? 'error' : 'success'}
  >
    {tc.tool_name}
  </span>
))}
```

### Loading States

```tsx
<button disabled={isLoading || isPaused}>
  {isLoading ? 'Processing...' : isPaused ? 'Waiting for approval' : 'Send'}
</button>
```

## Complete Example

```tsx
'use client'

import { useState } from 'react'
import { useAgentWithApproval } from '@/hooks/useAgentWithApproval'

export default function ApprovalDemo() {
  const [message, setMessage] = useState('')
  
  const {
    response,
    isLoading,
    isPaused,
    error,
    pendingApproval,
    toolCalls,
    sendMessage,
    approve,
    reject,
    clear
  } = useAgentWithApproval({
    baseUrl: 'http://localhost:7777',
    agentId: 'workflow-agent'
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (message.trim()) {
      sendMessage(message)
    }
  }

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-6">Approval Demo</h1>

      {/* Message Form */}
      <form onSubmit={handleSubmit} className="mb-6">
        <input
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask the agent..."
          disabled={isLoading || isPaused}
          className="border p-2 mr-2"
        />
        <button 
          type="submit" 
          disabled={isLoading || isPaused}
          className="bg-blue-500 text-white px-4 py-2"
        >
          Send
        </button>
        <button 
          type="button" 
          onClick={clear}
          className="bg-gray-500 text-white px-4 py-2 ml-2"
        >
          Clear
        </button>
      </form>

      {/* Error */}
      {error && (
        <div className="bg-red-100 text-red-700 p-4 mb-4">
          {error}
        </div>
      )}

      {/* Approval Dialog */}
      {isPaused && pendingApproval && (
        <div className="bg-yellow-100 border-2 border-yellow-400 p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">⚠️ Approval Required</h2>
          
          <div className="mb-4">
            <p><strong>Tool:</strong> {pendingApproval.toolCall.tool_name}</p>
            {Object.keys(pendingApproval.toolCall.tool_args).length > 0 && (
              <div>
                <p><strong>Arguments:</strong></p>
                <pre className="bg-gray-100 p-2 mt-1">
                  {JSON.stringify(pendingApproval.toolCall.tool_args, null, 2)}
                </pre>
              </div>
            )}
          </div>

          <div className="flex gap-4">
            <button
              onClick={approve}
              disabled={isLoading}
              className="bg-green-500 text-white px-6 py-2"
            >
              ✓ Approve
            </button>
            <button
              onClick={() => reject('Rejected by user')}
              disabled={isLoading}
              className="bg-red-500 text-white px-6 py-2"
            >
              ✗ Reject
            </button>
          </div>
        </div>
      )}

      {/* Tool Calls */}
      {toolCalls.length > 0 && (
        <div className="mb-4">
          <h3 className="font-bold mb-2">Tool Calls:</h3>
          <div className="flex gap-2">
            {toolCalls.map((tc, i) => (
              <span
                key={tc.tool_call_id || i}
                className={`px-2 py-1 rounded ${
                  tc.tool_call_error ? 'bg-red-200' : 'bg-blue-200'
                }`}
              >
                {tc.tool_name}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Response */}
      <div className="bg-gray-100 p-4 min-h-[200px] whitespace-pre-wrap">
        {response || 'Response will appear here...'}
        {isLoading && !isPaused && <span className="animate-pulse">▊</span>}
      </div>
    </div>
  )
}
```

## Backend Configuration

### Configuring Tools to Require Approval

In AgentOS, tools can be configured to require approval:

```python
# In workflow step configuration
WorkflowStep(
    name="Send Email",
    type="hubspot_email",
    requires_approval=True,
    approval_type="always",  # Options: none, always, on_warning, on_first_run
    approval_roles=["admin", "marketing_manager"],
    approval_timeout_hours=24,
    on_failure="pause"  # Options: pause, retry, skip, abort
)
```

### Approval Types

| Type | Description |
|------|-------------|
| `none` | No approval needed |
| `always` | Always require approval |
| `on_warning` | Require approval if preview has warnings |
| `on_first_run` | Require approval on first run only |

### Agent Configuration

Configure your agent to handle approval:

```python
agent = Agent(
    name="Workflow Agent",
    instructions="""
    Handle workflow pausing for approvals and failures gracefully.
    Always list ALL workflow steps when showing preview.
    Clearly indicate which steps require approval.
    """
)
```

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| "No pending approval" | Tried to approve when not paused | Check `isPaused` before calling `approve()` |
| "Failed to continue" | Backend rejected continue request | Check auth token and permissions |
| "Approval expired" | Approval request timed out | Start a new run |

### Error Handling Pattern

```tsx
const { error, approve } = useAgentWithApproval({ ... })

const handleApprove = async () => {
  try {
    await approve()
  } catch (err) {
    console.error('Approval failed:', err)
    // Show error to user
  }
}
```

## Best Practices

1. **Always show tool details** - Users need to know what they're approving
2. **Disable inputs during loading** - Prevent double-submissions
3. **Provide clear feedback** - Show loading states and results
4. **Allow rejection with reason** - Helps with auditing
5. **Handle timeouts** - Approvals may expire
6. **Log decisions** - Keep audit trail of approvals/rejections

## Related Documentation

- [Streaming Architecture](./streaming-architecture.md)
- [Tool Calls](./tool-calls.md)
- [Simple Agent Integration](./simple-agent-integration.md)
