import { useState, useCallback } from 'react'
import type { RunResponse } from '@/types/os'

interface UseSimpleAgentCallOptions {
  /** AgentOS base URL */
  baseUrl: string
  /** Agent ID to call */
  agentId: string
  /** Optional auth token */
  authToken?: string
}

interface UseSimpleAgentCallResult {
  /** Current response text */
  response: string
  /** Whether a request is in progress */
  isLoading: boolean
  /** Error message if any */
  error: string | null
  /** Send a message to the agent */
  sendMessage: (message: string) => Promise<void>
  /** Clear the current response */
  clear: () => void
}

/**
 * Simple hook for calling an agent and getting streaming text response
 * 
 * @example
 * ```tsx
 * const { response, isLoading, sendMessage } = useSimpleAgentCall({
 *   baseUrl: 'http://localhost:7777',
 *   agentId: 'my-agent-id'
 * })
 * 
 * return (
 *   <div>
 *     <button onClick={() => sendMessage('Hello!')}>Send</button>
 *     <div>{response}</div>
 *   </div>
 * )
 * ```
 */
export function useSimpleAgentCall({
  baseUrl,
  agentId,
  authToken
}: UseSimpleAgentCallOptions): UseSimpleAgentCallResult {
  const [response, setResponse] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const clear = useCallback(() => {
    setResponse('')
    setError(null)
  }, [])

  const sendMessage = useCallback(async (message: string) => {
    setIsLoading(true)
    setResponse('')
    setError(null)

    try {
      const formData = new FormData()
      formData.append('message', message)
      formData.append('stream', 'true')

      const headers: HeadersInit = {}
      if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`
      }

      const res = await fetch(`${baseUrl}/agents/${agentId}/runs`, {
        method: 'POST',
        body: formData,
        headers
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`)
      }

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

        // Extract and process JSON objects
        let startIndex = buffer.indexOf('{')
        while (startIndex !== -1) {
          const endIndex = findMatchingBrace(buffer, startIndex)
          if (endIndex === -1) break

          const jsonString = buffer.slice(startIndex, endIndex + 1)
          buffer = buffer.slice(endIndex + 1)

          try {
            const chunk = JSON.parse(jsonString) as RunResponse

            if (chunk.event === 'RunContent' || chunk.event === 'TeamRunContent') {
              if (typeof chunk.content === 'string') {
                const newContent = chunk.content.slice(lastContent.length)
                setResponse((prev) => prev + newContent)
                lastContent = chunk.content
              }
            } else if (chunk.event === 'RunCompleted' || chunk.event === 'TeamRunCompleted') {
              if (typeof chunk.content === 'string') {
                setResponse(chunk.content)
              }
            } else if (chunk.event === 'RunError' || chunk.event === 'TeamRunError') {
              setError(String(chunk.content) || 'An error occurred')
            }
          } catch {
            // Skip invalid JSON
          }

          startIndex = buffer.indexOf('{')
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setIsLoading(false)
    }
  }, [baseUrl, agentId, authToken])

  return { response, isLoading, error, sendMessage, clear }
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

export default useSimpleAgentCall
