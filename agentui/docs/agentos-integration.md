# AgentOS Integration

This document describes how Agent UI integrates with the AgentOS backend.

## Overview

Agent UI is a frontend application that connects to an AgentOS backend server. The connection is configured through the sidebar's endpoint input, which persists in localStorage.

## API Endpoints

All API communication is handled through `src/api/routes.ts` and `src/api/os.ts`.

### Route Definitions

```typescript
// src/api/routes.ts
export const APIRoutes = {
  // Health check
  Status: (url: string) => `${url}/health`,

  // Agent endpoints
  GetAgents: (url: string) => `${url}/agents`,
  AgentRun: (url: string) => `${url}/agents/{agent_id}/runs`,

  // Team endpoints
  GetTeams: (url: string) => `${url}/teams`,
  TeamRun: (url: string, teamId: string) => `${url}/teams/${teamId}/runs`,

  // Session endpoints
  GetSessions: (url: string) => `${url}/sessions`,
  GetSession: (url: string, sessionId: string) => `${url}/sessions/${sessionId}/runs`,
  DeleteSession: (url: string, sessionId: string) => `${url}/sessions/${sessionId}`,
}
```

### API Functions

```typescript
// src/api/os.ts

// Check if the endpoint is reachable
getStatusAPI(endpoint: string, authToken?: string): Promise<number>

// Fetch available agents
getAgentsAPI(endpoint: string, authToken?: string): Promise<AgentDetails[]>

// Fetch available teams
getTeamsAPI(endpoint: string, authToken?: string): Promise<TeamDetails[]>

// Fetch all sessions
getAllSessionsAPI(base: string, type: 'agent' | 'team', componentId: string, dbId: string, authToken?: string): Promise<Sessions>

// Fetch a specific session
getSessionAPI(base: string, type: 'agent' | 'team', sessionId: string, dbId?: string, authToken?: string): Promise<unknown>

// Delete a session
deleteSessionAPI(base: string, dbId: string, sessionId: string, authToken?: string): Promise<Response>
```

## Connection Flow

```
┌──────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   User       │     │   Sidebar       │     │   AgentOS       │
│   Input      │────>│   Component     │────>│   Backend       │
└──────────────┘     └─────────────────┘     └─────────────────┘
                            │
                            v
                     ┌─────────────────┐
                     │  localStorage   │
                     │  (persistence)  │
                     └─────────────────┘
```

### 1. Endpoint Configuration

The endpoint URL is managed by the `EndpointInput` component in the sidebar:

```typescript
// src/components/chat/Sidebar/EndpointInput.tsx
const EndpointInput = () => {
  const { selectedEndpoint, setSelectedEndpoint } = useStore()

  const handleSave = (value: string) => {
    // Validate URL
    if (!isValidUrl(value)) {
      toast.error('Please enter a valid URL')
      return
    }
    // Save to store (persisted to localStorage)
    setSelectedEndpoint(cleanEndpoint)
  }
}
```

### 2. Authentication

Optional Bearer token authentication is supported:

```typescript
// src/components/chat/Sidebar/AuthToken.tsx
const AuthToken = () => {
  const { authToken, setAuthToken } = useStore()
  // Token is included in all API requests as Authorization header
}
```

### 3. Initialization Flow

When the app loads or endpoint changes:

```typescript
// src/hooks/useChatActions.ts
const initialize = async () => {
  // 1. Check endpoint health
  const status = await getStatus()

  if (status === 200) {
    // 2. Fetch available agents and teams
    const agents = await getAgents()
    const teams = await getTeams()

    // 3. Select first agent/team if none selected
    if (!agentId && !teamId) {
      if (mode === 'agent' && agents.length > 0) {
        setAgentId(agents[0].id)
      } else if (mode === 'team' && teams.length > 0) {
        setTeamId(teams[0].id)
      }
    }
  }
}
```

## Running Agents/Teams

### Request Flow

```
User Message
     │
     v
┌─────────────────┐
│ ChatInput       │ ── handleSubmit()
└─────────────────┘
     │
     v
┌─────────────────┐
│ useAIStream     │ ── handleStreamResponse()
│ Handler         │
└─────────────────┘
     │
     v
┌─────────────────┐
│ POST /agents/   │
│ {id}/runs       │ ── stream=true, session_id, message
└─────────────────┘
     │
     v
┌─────────────────┐
│ Streaming       │
│ Response        │ ── Server-Sent Events (JSON objects)
└─────────────────┘
```

### Request Format

```typescript
// FormData payload
{
  message: string,      // User's message
  stream: 'true',       // Enable streaming
  session_id: string    // Session ID (empty for new session)
}
```

### Headers

```typescript
{
  'Authorization': `Bearer ${authToken}` // If auth token is set
}
```

## Mode Selection

The UI supports two modes: Agent and Team.

```typescript
// src/store/useAgentsStore.ts
interface AgentsState {
  mode: 'agent' | 'team'
  agents: AgentDetails[]
  teams: TeamDetails[]
}
```

The mode determines which entities are displayed and which endpoint is called for runs:

- **Agent mode**: Uses `/agents/{agent_id}/runs`
- **Team mode**: Uses `/teams/{team_id}/runs`

## Session Management

Sessions persist conversation history on the backend.

### Creating Sessions

New sessions are created automatically when the first message is sent:

```typescript
// Session ID is returned in the RunStarted event
if (chunk.event === RunEvent.RunStarted) {
  setSessionId(chunk.session_id)
}
```

### Loading Sessions

```typescript
// src/hooks/useSessionLoader.tsx
const loadSession = async (sessionId: string) => {
  const response = await getSessionAPI(base, type, sessionId, dbId, authToken)
  // Transform API response to ChatMessage[]
  setMessages(transformedMessages)
}
```

### Deleting Sessions

```typescript
await deleteSessionAPI(base, dbId, sessionId, authToken)
```

## Error Handling

All API functions throw `ApiError` on failure:

```typescript
// src/lib/api/errors.ts
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly endpoint?: string
  ) {
    super(message)
  }
}
```

Errors are handled at the hook level and displayed via toast notifications:

```typescript
try {
  await getAgentsAPI(endpoint, authToken)
} catch (error) {
  toast.error('Error fetching agents')
}
```
