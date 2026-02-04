import { useCallback } from 'react'
import { useStore } from '@/store'
import type { ChatMessage, RunResponse, ToolCall } from '@/types/os'
import { getJsonMarkdown } from '@/lib/utils'

interface MessageUpdateOptions {
  processChunkToolCalls: (
    chunk: RunResponse,
    existingToolCalls?: ToolCall[]
  ) => ToolCall[]
}

/**
 * Hook for managing message state updates during streaming
 */
export const useMessageUpdater = ({ processChunkToolCalls }: MessageUpdateOptions) => {
  const setMessages = useStore((state) => state.setMessages)
  const setStreamingErrorMessage = useStore((state) => state.setStreamingErrorMessage)

  /**
   * Add a user message
   */
  const addUserMessage = useCallback(
    (content: string) => {
      const message: ChatMessage = {
        role: 'user',
        content,
        created_at: Math.floor(Date.now() / 1000)
      }
      setMessages((prev) => [...prev, message])
    },
    [setMessages]
  )

  /**
   * Add an empty agent message placeholder
   */
  const addAgentPlaceholder = useCallback(() => {
    const message: ChatMessage = {
      role: 'agent',
      content: '',
      tool_calls: [],
      streamingError: false,
      created_at: Math.floor(Date.now() / 1000) + 1
    }
    setMessages((prev) => [...prev, message])
  }, [setMessages])

  /**
   * Remove failed message pair (user + error agent message)
   */
  const removeFailedMessagePair = useCallback(() => {
    setMessages((prevMessages) => {
      if (prevMessages.length >= 2) {
        const lastMessage = prevMessages[prevMessages.length - 1]
        const secondLastMessage = prevMessages[prevMessages.length - 2]
        if (
          lastMessage.role === 'agent' &&
          lastMessage.streamingError &&
          secondLastMessage.role === 'user'
        ) {
          return prevMessages.slice(0, -2)
        }
      }
      return prevMessages
    })
  }, [setMessages])

  /**
   * Update the last message with error state
   */
  const setErrorState = useCallback(() => {
    setMessages((prevMessages) => {
      const newMessages = [...prevMessages]
      const lastMessage = newMessages[newMessages.length - 1]
      if (lastMessage && lastMessage.role === 'agent') {
        lastMessage.streamingError = true
      }
      return newMessages
    })
  }, [setMessages])

  /**
   * Update the last agent message with tool calls
   */
  const updateToolCalls = useCallback(
    (chunk: RunResponse) => {
      setMessages((prevMessages) => {
        const newMessages = [...prevMessages]
        const lastMessage = newMessages[newMessages.length - 1]
        if (lastMessage && lastMessage.role === 'agent') {
          lastMessage.tool_calls = processChunkToolCalls(
            chunk,
            lastMessage.tool_calls
          )
        }
        return newMessages
      })
    },
    [setMessages, processChunkToolCalls]
  )

  /**
   * Update the last agent message with streaming content
   */
  const updateContent = useCallback(
    (chunk: RunResponse, lastContent: string): string => {
      let newLastContent = lastContent

      setMessages((prevMessages) => {
        const newMessages = [...prevMessages]
        const lastMessage = newMessages[newMessages.length - 1]

        if (!lastMessage || lastMessage.role !== 'agent') {
          return newMessages
        }

        if (typeof chunk.content === 'string') {
          const uniqueContent = chunk.content.replace(lastContent, '')
          lastMessage.content += uniqueContent
          newLastContent = chunk.content

          // Update tool calls
          lastMessage.tool_calls = processChunkToolCalls(
            chunk,
            lastMessage.tool_calls
          )

          // Update extra data
          if (chunk.extra_data?.reasoning_steps) {
            lastMessage.extra_data = {
              ...lastMessage.extra_data,
              reasoning_steps: chunk.extra_data.reasoning_steps
            }
          }
          if (chunk.extra_data?.references) {
            lastMessage.extra_data = {
              ...lastMessage.extra_data,
              references: chunk.extra_data.references
            }
          }

          // Update timestamp and media
          lastMessage.created_at = chunk.created_at ?? lastMessage.created_at
          if (chunk.images) lastMessage.images = chunk.images
          if (chunk.videos) lastMessage.videos = chunk.videos
          if (chunk.audio) lastMessage.audio = chunk.audio
        } else if (chunk.content !== null && chunk.content !== undefined) {
          const jsonBlock = getJsonMarkdown(chunk.content)
          lastMessage.content += jsonBlock
          newLastContent = jsonBlock
        } else if (chunk.response_audio?.transcript) {
          lastMessage.response_audio = {
            ...lastMessage.response_audio,
            transcript:
              (lastMessage.response_audio?.transcript ?? '') +
              chunk.response_audio.transcript
          }
        }

        return newMessages
      })

      return newLastContent
    },
    [setMessages, processChunkToolCalls]
  )

  /**
   * Update the last agent message with reasoning steps
   */
  const updateReasoningSteps = useCallback(
    (chunk: RunResponse) => {
      setMessages((prevMessages) => {
        const newMessages = [...prevMessages]
        const lastMessage = newMessages[newMessages.length - 1]
        if (lastMessage && lastMessage.role === 'agent') {
          const existingSteps = lastMessage.extra_data?.reasoning_steps ?? []
          const incomingSteps = chunk.extra_data?.reasoning_steps ?? []
          lastMessage.extra_data = {
            ...lastMessage.extra_data,
            reasoning_steps: [...existingSteps, ...incomingSteps]
          }
        }
        return newMessages
      })
    },
    [setMessages]
  )

  /**
   * Finalize the agent message when streaming completes
   */
  const finalizeMessage = useCallback(
    (chunk: RunResponse) => {
      setMessages((prevMessages) => {
        return prevMessages.map((message, index) => {
          if (index === prevMessages.length - 1 && message.role === 'agent') {
            let updatedContent: string
            if (typeof chunk.content === 'string') {
              updatedContent = chunk.content
            } else {
              try {
                updatedContent = JSON.stringify(chunk.content)
              } catch {
                updatedContent = 'Error parsing response'
              }
            }

            return {
              ...message,
              content: updatedContent,
              tool_calls: processChunkToolCalls(chunk, message.tool_calls),
              images: chunk.images ?? message.images,
              videos: chunk.videos ?? message.videos,
              response_audio: chunk.response_audio,
              created_at: chunk.created_at ?? message.created_at,
              extra_data: {
                reasoning_steps:
                  chunk.extra_data?.reasoning_steps ??
                  message.extra_data?.reasoning_steps,
                references:
                  chunk.extra_data?.references ?? message.extra_data?.references
              }
            }
          }
          return message
        })
      })
    },
    [setMessages, processChunkToolCalls]
  )

  /**
   * Handle streaming error
   */
  const handleError = useCallback(
    (errorMessage: string) => {
      setErrorState()
      setStreamingErrorMessage(errorMessage)
    },
    [setErrorState, setStreamingErrorMessage]
  )

  return {
    addUserMessage,
    addAgentPlaceholder,
    removeFailedMessagePair,
    setErrorState,
    updateToolCalls,
    updateContent,
    updateReasoningSteps,
    finalizeMessage,
    handleError
  }
}

export default useMessageUpdater
