'use client'

import { useState } from 'react'
import { useSimpleAgentCall } from '@/hooks/useSimpleAgentCall'

/**
 * Minimal Agent Demo
 * 
 * This is the simplest possible implementation using
 * the useSimpleAgentCall hook.
 */

export default function MinimalAgentPage() {
  const [message, setMessage] = useState('')

  const { response, isLoading, error, sendMessage, clear } = useSimpleAgentCall({
    baseUrl: 'http://localhost:7777',
    agentId: 'your-agent-id', // Replace with your agent ID
    // authToken: 'your-token', // Optional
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
        <h1 className="text-2xl font-bold mb-6">Minimal Agent Demo</h1>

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

        {error && (
          <div className="bg-red-900/50 border border-red-500 rounded-lg p-4 mb-4">
            {error}
          </div>
        )}

        <div className="bg-gray-800 rounded-lg p-6 min-h-[300px] whitespace-pre-wrap">
          {response || <span className="text-gray-500">Response will appear here...</span>}
          {isLoading && <span className="animate-pulse">▊</span>}
        </div>
      </div>
    </div>
  )
}
