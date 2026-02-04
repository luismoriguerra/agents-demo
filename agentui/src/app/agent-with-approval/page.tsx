'use client'

import { useState } from 'react'
import { useAgentWithApproval } from '@/hooks/useAgentWithApproval'

/**
 * Agent with Human Approval Demo
 * 
 * This example demonstrates:
 * 1. Calling an agent that may trigger tool calls requiring approval
 * 2. Displaying the pending tool call information
 * 3. Approving or rejecting the tool call
 * 4. Continuing the run after approval
 */

export default function AgentWithApprovalPage() {
  const [message, setMessage] = useState('')
  const [agentId, setAgentId] = useState('your-agent-id')
  const [baseUrl, setBaseUrl] = useState('http://localhost:7777')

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
    baseUrl,
    agentId
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (message.trim()) {
      sendMessage(message)
    }
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Agent with Human Approval</h1>
        <p className="text-gray-400 text-sm mb-6">
          This demo shows how to handle tool calls that require human approval
        </p>

        {/* Configuration */}
        <div className="bg-gray-800 rounded-lg p-4 mb-6 space-y-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">AgentOS URL</label>
            <input
              type="text"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Agent ID</label>
            <input
              type="text"
              value={agentId}
              onChange={(e) => setAgentId(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm"
            />
          </div>
        </div>

        {/* Message Input */}
        <form onSubmit={handleSubmit} className="flex gap-2 mb-6">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Ask the agent to do something that needs approval..."
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-2"
            disabled={isLoading || isPaused}
          />
          <button
            type="submit"
            disabled={isLoading || isPaused || !message.trim()}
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
            <p className="text-red-400">{error}</p>
          </div>
        )}

        {/* Approval Request UI */}
        {isPaused && pendingApproval && (
          <div className="bg-yellow-900/30 border border-yellow-500 rounded-lg p-6 mb-6">
            <div className="flex items-start gap-3">
              <div className="text-yellow-500 text-2xl">⚠️</div>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-yellow-400 mb-2">
                  Approval Required
                </h3>
                <p className="text-gray-300 mb-4">
                  The agent wants to execute a tool that requires your approval:
                </p>
                
                <div className="bg-gray-800 rounded-lg p-4 mb-4">
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-gray-400">Tool Name:</span>
                      <p className="font-mono text-white">
                        {pendingApproval.toolCall.tool_name}
                      </p>
                    </div>
                    <div>
                      <span className="text-gray-400">Tool Call ID:</span>
                      <p className="font-mono text-white text-xs">
                        {pendingApproval.toolCall.tool_call_id}
                      </p>
                    </div>
                  </div>
                  
                  {pendingApproval.toolCall.tool_args && 
                   Object.keys(pendingApproval.toolCall.tool_args).length > 0 && (
                    <div className="mt-4">
                      <span className="text-gray-400 text-sm">Arguments:</span>
                      <pre className="mt-1 text-xs bg-gray-900 p-2 rounded overflow-x-auto">
                        {JSON.stringify(pendingApproval.toolCall.tool_args, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={approve}
                    disabled={isLoading}
                    className="bg-green-600 hover:bg-green-700 disabled:bg-gray-600 px-6 py-2 rounded-lg font-medium"
                  >
                    {isLoading ? 'Processing...' : '✓ Approve'}
                  </button>
                  <button
                    onClick={() => reject('Rejected by user')}
                    disabled={isLoading}
                    className="bg-red-600 hover:bg-red-700 disabled:bg-gray-600 px-6 py-2 rounded-lg font-medium"
                  >
                    ✗ Reject
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tool Calls Display */}
        {toolCalls.length > 0 && (
          <div className="mb-6">
            <h3 className="text-sm font-medium text-gray-400 mb-2">Tool Calls:</h3>
            <div className="flex flex-wrap gap-2">
              {toolCalls.map((tc, i) => (
                <div
                  key={tc.tool_call_id || i}
                  className={`px-3 py-1.5 rounded-full text-xs font-mono ${
                    tc.tool_call_error
                      ? 'bg-red-900/50 text-red-400'
                      : 'bg-blue-900/50 text-blue-400'
                  }`}
                >
                  {tc.tool_name}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Response Display */}
        <div className="bg-gray-800 rounded-lg p-6 min-h-[200px]">
          <h2 className="text-sm font-medium text-gray-400 mb-3">Response:</h2>
          <div className="whitespace-pre-wrap">
            {response || (
              <span className="text-gray-500 italic">
                {isPaused 
                  ? 'Waiting for approval...'
                  : 'Response will appear here...'}
              </span>
            )}
            {isLoading && !isPaused && <span className="animate-pulse">▊</span>}
          </div>
        </div>

        {/* How It Works Section */}
        <div className="mt-8 bg-gray-800/50 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-4">How It Works</h3>
          <div className="space-y-3 text-sm text-gray-300">
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">1.</span>
              <span>Send a message that triggers a tool requiring approval</span>
            </div>
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">2.</span>
              <span>Agent streams response until it hits a tool that needs approval</span>
            </div>
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">3.</span>
              <span>Agent sends <code className="bg-gray-700 px-1 rounded">RunPaused</code> event</span>
            </div>
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">4.</span>
              <span>UI shows approval dialog with tool details</span>
            </div>
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">5.</span>
              <span>User approves or rejects via API call</span>
            </div>
            <div className="flex gap-3">
              <span className="text-blue-400 font-bold">6.</span>
              <span>On approval, call continue endpoint to resume the run</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
