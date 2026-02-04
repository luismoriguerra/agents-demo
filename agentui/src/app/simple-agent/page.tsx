'use client'

import { useState, useCallback } from 'react'

/**
 * Simple Agent Demo Page
 * 
 * This example shows the minimal code needed to:
 * 1. Call an agent's run endpoint
 * 2. Stream the response
 * 3. Display the text in a div
 */

// Configuration - change these values for your setup
const AGENT_OS_URL = 'http://localhost:7777'
const AGENT_ID = 'your-agent-id' // Replace with your agent ID

export default function SimpleAgentPage() {
  const [response, setResponse] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const callAgent = useCallback(async () => {
    setIsLoading(true)
    setResponse('')
    setError(null)

    try {
      // Create form data for the request
      const formData = new FormData()
      formData.append('message', 'Hello, what can you help me with?')
      formData.append('stream', 'true')

      // Make the request
      const res = await fetch(`${AGENT_OS_URL}/agents/${AGENT_ID}/runs`, {
        method: 'POST',
        body: formData,
        // Add auth header if needed:
        // headers: { 'Authorization': 'Bearer your-token' }
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`)
      }

      if (!res.body) {
        throw new Error('No response body')
      }

      // Read the stream
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        
        if (done) break

        // Decode the chunk and add to buffer
        buffer += decoder.decode(value, { stream: true })

        // Extract complete JSON objects from buffer
        const { objects, remaining } = extractJsonObjects(buffer)
        buffer = remaining

        // Process each event
        for (const obj of objects) {
          if (obj.event === 'RunContent' || obj.event === 'TeamRunContent') {
            // Append content to response
            if (typeof obj.content === 'string') {
              setResponse((prev) => prev + obj.content.slice(prev.length))
            }
          } else if (obj.event === 'RunCompleted' || obj.event === 'TeamRunCompleted') {
            // Final content
            if (typeof obj.content === 'string') {
              setResponse(obj.content)
            }
          } else if (obj.event === 'RunError' || obj.event === 'TeamRunError') {
            setError(obj.content || 'An error occurred')
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setIsLoading(false)
    }
  }, [])

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-bold mb-6">Simple Agent Demo</h1>
        
        <div className="mb-4">
          <p className="text-gray-400 text-sm mb-2">
            Agent: <code className="bg-gray-800 px-2 py-1 rounded">{AGENT_ID}</code>
          </p>
          <p className="text-gray-400 text-sm">
            Endpoint: <code className="bg-gray-800 px-2 py-1 rounded">{AGENT_OS_URL}</code>
          </p>
        </div>

        <button
          onClick={callAgent}
          disabled={isLoading}
          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 px-6 py-3 rounded-lg font-medium transition-colors mb-6"
        >
          {isLoading ? 'Loading...' : 'Call Agent'}
        </button>

        {error && (
          <div className="bg-red-900/50 border border-red-500 rounded-lg p-4 mb-6">
            <p className="text-red-400">{error}</p>
          </div>
        )}

        <div className="bg-gray-800 rounded-lg p-6 min-h-[200px]">
          <h2 className="text-sm font-medium text-gray-400 mb-3">Response:</h2>
          <div className="whitespace-pre-wrap">
            {response || (
              <span className="text-gray-500 italic">
                Click the button to call the agent...
              </span>
            )}
            {isLoading && <span className="animate-pulse">▊</span>}
          </div>
        </div>
      </div>
    </div>
  )
}

/**
 * Extract complete JSON objects from a buffer string
 */
function extractJsonObjects(buffer: string): { objects: any[]; remaining: string } {
  const objects: any[] = []
  let currentIndex = 0

  while (true) {
    const startIndex = buffer.indexOf('{', currentIndex)
    if (startIndex === -1) break

    const endIndex = findMatchingBrace(buffer, startIndex)
    if (endIndex === -1) {
      // Incomplete JSON, keep in buffer
      return { objects, remaining: buffer.slice(startIndex) }
    }

    const jsonString = buffer.slice(startIndex, endIndex + 1)
    try {
      const parsed = JSON.parse(jsonString)
      objects.push(parsed)
    } catch {
      // Invalid JSON, skip
    }

    currentIndex = endIndex + 1
  }

  return { objects, remaining: '' }
}

/**
 * Find the matching closing brace for an opening brace
 */
function findMatchingBrace(str: string, startIndex: number): number {
  let braceCount = 0
  let inString = false
  let escapeNext = false

  for (let i = startIndex; i < str.length; i++) {
    const char = str[i]

    if (inString) {
      if (escapeNext) {
        escapeNext = false
      } else if (char === '\\') {
        escapeNext = true
      } else if (char === '"') {
        inString = false
      }
    } else {
      if (char === '"') {
        inString = true
      } else if (char === '{') {
        braceCount++
      } else if (char === '}') {
        braceCount--
        if (braceCount === 0) {
          return i
        }
      }
    }
  }

  return -1
}
