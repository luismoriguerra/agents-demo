import { useCallback } from 'react'

import { APIRoutes } from '@/api/routes'
import { useStore } from '@/store'
import { RunEvent, type RunResponse } from '@/types/os'
import { constructEndpointUrl } from '@/lib/constructEndpointUrl'
import useAIResponseStream from './useAIResponseStream'
import useToolCallManager from './useToolCallManager'
import useSessionTracker from './useSessionTracker'
import useMessageUpdater from './useMessageUpdater'
import useEntityQueryState from './useEntityQueryState'
import useChatActions from './useChatActions'

/**
 * Hook for handling AI chat streaming responses
 * Orchestrates tool call processing, session tracking, and message updates
 */
const useAIChatStreamHandler = () => {
  // Store selectors
  const selectedEndpoint = useStore((state) => state.selectedEndpoint)
  const authToken = useStore((state) => state.authToken)
  const setIsStreaming = useStore((state) => state.setIsStreaming)

  // Hooks
  const { agentId, teamId, sessionId, setSessionId, mode } = useEntityQueryState()
  const { streamResponse } = useAIResponseStream()
  const { processChunkToolCalls } = useToolCallManager()
  const { trackNewSession, handleSessionError, resetTracking } = useSessionTracker()
  const { focusChatInput } = useChatActions()

  const {
    addUserMessage,
    addAgentPlaceholder,
    removeFailedMessagePair,
    updateToolCalls,
    updateContent,
    updateReasoningSteps,
    finalizeMessage,
    handleError
  } = useMessageUpdater({ processChunkToolCalls })

  /**
   * Handle the stream response from the AI
   */
  const handleStreamResponse = useCallback(
    async (input: string | FormData) => {
      setIsStreaming(true)
      resetTracking()

      // Prepare form data
      const formData = input instanceof FormData ? input : new FormData()
      if (typeof input === 'string') {
        formData.append('message', input)
      }

      // Remove any previous failed message pair
      removeFailedMessagePair()

      // Add user message and agent placeholder
      const messageContent = formData.get('message') as string
      addUserMessage(messageContent)
      addAgentPlaceholder()

      // Track content for deduplication
      let lastContent = ''

      try {
        const endpointUrl = constructEndpointUrl(selectedEndpoint)

        // Determine the run URL based on mode
        let runUrl: string | null = null
        if (mode === 'team' && teamId) {
          runUrl = APIRoutes.TeamRun(endpointUrl, teamId)
        } else if (mode === 'agent' && agentId) {
          runUrl = APIRoutes.AgentRun(endpointUrl).replace('{agent_id}', agentId)
        }

        if (!runUrl) {
          handleError('Please select an agent or team first.')
          setIsStreaming(false)
          return
        }

        // Prepare request
        formData.append('stream', 'true')
        formData.append('session_id', sessionId ?? '')

        const headers: Record<string, string> = {}
        if (authToken) {
          headers['Authorization'] = `Bearer ${authToken}`
        }

        // Process stream
        await streamResponse({
          apiUrl: runUrl,
          headers,
          requestBody: formData,
          onChunk: (chunk: RunResponse) => {
            handleChunk(chunk)
          },
          onError: (error) => {
            handleError(error.message)
            handleSessionError()
          },
          onComplete: () => {}
        })

        function handleChunk(chunk: RunResponse) {
          const event = chunk.event

          // Session started events
          if (isSessionStartEvent(event)) {
            if (chunk.session_id) {
              setSessionId(chunk.session_id)
              if (!sessionId || sessionId !== chunk.session_id) {
                trackNewSession(
                  chunk.session_id,
                  messageContent,
                  chunk.created_at
                )
              }
            }
            return
          }

          // Tool call events
          if (isToolCallEvent(event)) {
            updateToolCalls(chunk)
            return
          }

          // Content streaming events
          if (isContentEvent(event)) {
            lastContent = updateContent(chunk, lastContent)
            return
          }

          // Reasoning events
          if (isReasoningStepEvent(event)) {
            updateReasoningSteps(chunk)
            return
          }

          // Reasoning completed events
          if (isReasoningCompletedEvent(event)) {
            updateReasoningSteps(chunk)
            return
          }

          // Error events
          if (isErrorEvent(event)) {
            const errorContent =
              (chunk.content as string) ||
              (event === RunEvent.TeamRunCancelled ? 'Run cancelled' : 'Error during run')
            handleError(errorContent)
            handleSessionError()
            return
          }

          // Memory events (no-op for now)
          if (isMemoryEvent(event)) {
            return
          }

          // Completion events
          if (isCompletionEvent(event)) {
            finalizeMessage(chunk)
            return
          }
        }
      } catch (error) {
        handleError(error instanceof Error ? error.message : String(error))
        handleSessionError()
      } finally {
        focusChatInput()
        setIsStreaming(false)
      }
    },
    [
      selectedEndpoint,
      authToken,
      mode,
      agentId,
      teamId,
      sessionId,
      setSessionId,
      setIsStreaming,
      streamResponse,
      addUserMessage,
      addAgentPlaceholder,
      removeFailedMessagePair,
      updateToolCalls,
      updateContent,
      updateReasoningSteps,
      finalizeMessage,
      handleError,
      trackNewSession,
      handleSessionError,
      resetTracking,
      focusChatInput
    ]
  )

  return { handleStreamResponse }
}

// Event type helpers
function isSessionStartEvent(event: RunEvent): boolean {
  return [
    RunEvent.RunStarted,
    RunEvent.TeamRunStarted,
    RunEvent.ReasoningStarted,
    RunEvent.TeamReasoningStarted
  ].includes(event)
}

function isToolCallEvent(event: RunEvent): boolean {
  return [
    RunEvent.ToolCallStarted,
    RunEvent.TeamToolCallStarted,
    RunEvent.ToolCallCompleted,
    RunEvent.TeamToolCallCompleted
  ].includes(event)
}

function isContentEvent(event: RunEvent): boolean {
  return [RunEvent.RunContent, RunEvent.TeamRunContent].includes(event)
}

function isReasoningStepEvent(event: RunEvent): boolean {
  return [RunEvent.ReasoningStep, RunEvent.TeamReasoningStep].includes(event)
}

function isReasoningCompletedEvent(event: RunEvent): boolean {
  return [RunEvent.ReasoningCompleted, RunEvent.TeamReasoningCompleted].includes(event)
}

function isErrorEvent(event: RunEvent): boolean {
  return [
    RunEvent.RunError,
    RunEvent.TeamRunError,
    RunEvent.TeamRunCancelled
  ].includes(event)
}

function isMemoryEvent(event: RunEvent): boolean {
  return [
    RunEvent.UpdatingMemory,
    RunEvent.TeamMemoryUpdateStarted,
    RunEvent.TeamMemoryUpdateCompleted
  ].includes(event)
}

function isCompletionEvent(event: RunEvent): boolean {
  return [RunEvent.RunCompleted, RunEvent.TeamRunCompleted].includes(event)
}

export default useAIChatStreamHandler
