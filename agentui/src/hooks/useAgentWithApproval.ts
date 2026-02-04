import { useState, useCallback, useRef } from 'react'
import type { RunResponse, ToolCall } from '@/types/os'

interface UseAgentWithApprovalOptions {
  /** AgentOS base URL */
  baseUrl: string
  /** Agent ID to call */
  agentId: string
  /** Optional auth token */
  authToken?: string
}

interface PendingApproval {
  /** The tool call that needs approval */
  toolCall: ToolCall
  /** Run ID for continuing */
  runId: string
  /** Session ID */
  sessionId: string
}

interface UseAgentWithApprovalResult {
  /** Current response text */
  response: string
  /** Whether a request is in progress */
  isLoading: boolean
  /** Whether waiting for human approval */
  isPaused: boolean
  /** Error message if any */
  error: string | null
  /** Pending approval details */
  pendingApproval: PendingApproval | null
  /** All tool calls made during the run */
  toolCalls: ToolCall[]
  /** Send a message to the agent */
  sendMessage: (message: string, sessionId?: string) => Promise<void>
  /** Approve the pending tool call and continue */
  approve: () => Promise<void>
  /** Reject the pending tool call */
  reject: (reason?: string) => Promise<void>
  /** Clear state */
  clear: () => void
}

/**
 * Hook for calling an agent with human-in-the-loop approval support
 * 
 * @example
 * ```tsx
 * const { 
 *   response, 
 *   isLoading, 
 *   isPaused,
 *   pendingApproval,
 *   sendMessage,
 *   approve,
 *   reject 
 * } = useAgentWithApproval({
 *   baseUrl: 'http://localhost:7777',
 *   agentId: 'my-agent-id'
 * })
 * 
 * // When isPaused is true, show approval UI
 * if (isPaused && pendingApproval) {
 *   return (
 *     <div>
 *       <p>Tool "{pendingApproval.toolCall.tool_name}" needs approval</p>
 *       <button onClick={approve}>Approve</button>
 *       <button onClick={() => reject('Not allowed')}>Reject</button>
 *     </div>
 *   )
 * }
 * ```
 */
export function useAgentWithApproval({
  baseUrl,
  agentId,
  authToken
}: UseAgentWithApprovalOptions): UseAgentWithApprovalResult {
  const [response, setResponse] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isPaused, setIsPaused] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null)
  const [toolCalls, setToolCalls] = useState<ToolCall[]>([])
  
  const sessionIdRef = useRef<string | null>(null)
  const runIdRef = useRef<string | null>(null)

  const clear = useCallback(() => {
    setResponse('')
    setError(null)
    setIsPaused(false)
    setPendingApproval(null)
    setToolCalls([])
    sessionIdRef.current = null
    runIdRef.current = null
  }, [])

  const getHeaders = useCallback((): HeadersInit => {
    const headers: HeadersInit = {}
    if (authToken) {
      headers['Authorization'] = `Bearer ${authToken}`
    }
    return headers
  }, [authToken])

  /**
   * Process the streaming response
   */
  const processStream = useCallback(async (res: Response) => {
    if (!res.body) {
      throw new Error('No response body')
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let lastContent = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      // Extract JSON objects
      let startIndex = buffer.indexOf('{')
      while (startIndex !== -1) {
        const endIndex = findMatchingBrace(buffer, startIndex)
        if (endIndex === -1) break

        const jsonString = buffer.slice(startIndex, endIndex + 1)
        buffer = buffer.slice(endIndex + 1)

        try {
          const chunk = JSON.parse(jsonString) as RunResponse

          // Track session and run IDs
          if (chunk.session_id) {
            sessionIdRef.current = chunk.session_id
          }
          if (chunk.run_id) {
            runIdRef.current = chunk.run_id
          }

          // Handle different events
          switch (chunk.event) {
            case 'RunStarted':
            case 'TeamRunStarted':
              // Run started
              break

            case 'ToolCallStarted':
            case 'TeamToolCallStarted':
              // A tool is being called
              if (chunk.tool) {
                setToolCalls(prev => [...prev, chunk.tool!])
              }
              break

            case 'ToolCallCompleted':
            case 'TeamToolCallCompleted':
              // Tool completed - update the tool call
              if (chunk.tool) {
                setToolCalls(prev => 
                  prev.map(tc => 
                    tc.tool_call_id === chunk.tool!.tool_call_id 
                      ? { ...tc, ...chunk.tool } 
                      : tc
                  )
                )
              }
              break

            case 'RunPaused':
              // Agent is paused - likely waiting for approval
              setIsPaused(true)
              if (chunk.tool && runIdRef.current && sessionIdRef.current) {
                setPendingApproval({
                  toolCall: chunk.tool,
                  runId: runIdRef.current,
                  sessionId: sessionIdRef.current
                })
              }
              break

            case 'RunContent':
            case 'TeamRunContent':
              if (typeof chunk.content === 'string') {
                const newContent = chunk.content.slice(lastContent.length)
                setResponse(prev => prev + newContent)
                lastContent = chunk.content
              }
              break

            case 'RunCompleted':
            case 'TeamRunCompleted':
              if (typeof chunk.content === 'string') {
                setResponse(chunk.content)
              }
              setIsPaused(false)
              setPendingApproval(null)
              break

            case 'RunError':
            case 'TeamRunError':
              setError(String(chunk.content) || 'An error occurred')
              break

            case 'RunContinued':
              // Run was continued after approval
              setIsPaused(false)
              setPendingApproval(null)
              break
          }
        } catch {
          // Skip invalid JSON
        }

        startIndex = buffer.indexOf('{')
      }
    }
  }, [])

  /**
   * Send a message to the agent
   */
  const sendMessage = useCallback(async (message: string, sessionId?: string) => {
    setIsLoading(true)
    setResponse('')
    setError(null)
    setIsPaused(false)
    setPendingApproval(null)
    setToolCalls([])

    try {
      const formData = new FormData()
      formData.append('message', message)
      formData.append('stream', 'true')
      if (sessionId) {
        formData.append('session_id', sessionId)
      }

      const res = await fetch(`${baseUrl}/agents/${agentId}/runs`, {
        method: 'POST',
        body: formData,
        headers: getHeaders()
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`)
      }

      await processStream(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setIsLoading(false)
    }
  }, [baseUrl, agentId, getHeaders, processStream])

  /**
   * Approve the pending tool call and continue the run
   */
  const approve = useCallback(async () => {
    if (!pendingApproval || !runIdRef.current) {
      setError('No pending approval to approve')
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      // Option 1: Continue the run directly
      const formData = new FormData()
      formData.append('action', 'approve')
      formData.append('stream', 'true')

      const res = await fetch(
        `${baseUrl}/agents/${agentId}/runs/${runIdRef.current}/continue`,
        {
          method: 'POST',
          body: formData,
          headers: getHeaders()
        }
      )

      if (!res.ok) {
        // Fallback: Try the approval endpoint if continue doesn't exist
        const approvalRes = await fetch(
          `${baseUrl}/api/approvals/${pendingApproval.toolCall.tool_call_id}/approve`,
          {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              ...getHeaders()
            },
            body: JSON.stringify({ approved_by: 'user' })
          }
        )
        
        if (!approvalRes.ok) {
          throw new Error(`Failed to approve: ${res.statusText}`)
        }
        
        // After approval, the run should continue automatically or we need to resume
        setIsPaused(false)
        setPendingApproval(null)
        return
      }

      await processStream(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to approve')
    } finally {
      setIsLoading(false)
    }
  }, [baseUrl, agentId, pendingApproval, getHeaders, processStream])

  /**
   * Reject the pending tool call
   */
  const reject = useCallback(async (reason?: string) => {
    if (!pendingApproval) {
      setError('No pending approval to reject')
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      const res = await fetch(
        `${baseUrl}/api/approvals/${pendingApproval.toolCall.tool_call_id}/reject`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...getHeaders()
          },
          body: JSON.stringify({ 
            rejected_by: 'user',
            reason: reason || 'Rejected by user'
          })
        }
      )

      if (!res.ok) {
        throw new Error(`Failed to reject: ${res.statusText}`)
      }

      setIsPaused(false)
      setPendingApproval(null)
      setResponse(prev => prev + '\n\n[Tool call was rejected]')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reject')
    } finally {
      setIsLoading(false)
    }
  }, [baseUrl, pendingApproval, getHeaders])

  return {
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
  }
}

/**
 * Find matching closing brace
 */
function findMatchingBrace(str: string, start: number): number {
  let count = 0
  let inString = false
  let escape = false

  for (let i = start; i < str.length; i++) {
    const c = str[i]
    if (inString) {
      if (escape) escape = false
      else if (c === '\\') escape = true
      else if (c === '"') inString = false
    } else {
      if (c === '"') inString = true
      else if (c === '{') count++
      else if (c === '}' && --count === 0) return i
    }
  }
  return -1
}

export default useAgentWithApproval
