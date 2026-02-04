'use client'

import { useState, useCallback } from 'react'
import useAIResponseStream from '@/hooks/useAIResponseStream'
import type { RunResponse } from '@/types/os'

/**
 * Simple Agent Demo using existing hooks
 * 
 * This version uses the existing useAIResponseStream hook
 * for cleaner streaming handling.
 */

const AGENT_OS_URL = 'http://localhost:7777'
const AGENT_ID = 'your-agent-id' // Replace with your agent ID

export default function SimpleAgentHooksPage() {
  const [response, setResponse] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState('Hello, what can you help me with?')
  
  const { streamResponse } = useAIResponseStream()

  const callAgent = useCallback(async () => {
    setIsLoading(true)
    setResponse('')
    setError(null)

    const formData = new FormData()
    formData.append('message', message)
    formData.append('stream', 'true')

    let lastContent = ''

    await streamResponse({
      apiUrl: `${AGENT_OS_URL}/agents/${AGENT_ID}/runs`,
      requestBody: formData,
      // headers: { 'Authorization': 'Bearer your-token' },
      
      onChunk: (chunk: RunResponse) => {
        // Handle different event types
        switch (chunk.event) {
          case 'RunContent':
          case 'TeamRunContent':
            if (typeof chunk.content === 'string') {
              // Only append new content (avoid duplicates)
              const newContent = chunk.content.slice(lastContent.length)
              setResponse((prev) => prev + newContent)
              lastContent = chunk.content
            }
            break

          case 'RunCompleted':
          case 'TeamRunCompleted':
            if (typeof chunk.content === 'string') {
              setResponse(chunk.content)
            }
            break

          case 'RunError':
          case 'TeamRunError':
            setError(String(chunk.content) || 'An error occurred')
            break
        }
      },

      onError: (err) => {
        setError(err.message)
      },

      onComplete: () => {
        setIsLoading(false)
      }
    })

    setIsLoading(false)
  }, [message, streamResponse])

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Simple Agent Demo (with Hooks)</h1>
        <p className="text-gray-400 text-sm mb-6">
          Using the existing <code>useAIResponseStream</code> hook
        </p>
        
        <div className="mb-4 p-4 bg-gray-800 rounded-lg">
          <label className="block text-sm font-medium text-gray-400 mb-2">
            Message:
          </label>
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            className="w-full bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white"
            placeholder="Enter your message..."
          />
        </div>

        <button
          onClick={callAgent}
          disabled={isLoading || !message.trim()}
          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 px-6 py-3 rounded-lg font-medium transition-colors mb-6"
        >
          {isLoading ? 'Loading...' : 'Send Message'}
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
                Enter a message and click send...
              </span>
            )}
            {isLoading && <span className="animate-pulse">▊</span>}
          </div>
        </div>
      </div>
    </div>
  )
}
