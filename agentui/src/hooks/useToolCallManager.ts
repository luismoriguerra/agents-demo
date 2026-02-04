import { useCallback } from 'react'
import type { ToolCall, RunResponseContent, RunResponse } from '@/types/os'

/**
 * Hook for managing tool call processing and deduplication
 */
export const useToolCallManager = () => {
  /**
   * Generate a unique identifier for a tool call
   */
  const getToolCallId = useCallback((toolCall: ToolCall): string => {
    return toolCall.tool_call_id || `${toolCall.tool_name}-${toolCall.created_at}`
  }, [])

  /**
   * Check if a tool call already exists in the list
   */
  const findExistingToolCall = useCallback(
    (toolCall: ToolCall, toolCalls: ToolCall[]): number => {
      const toolCallId = getToolCallId(toolCall)

      return toolCalls.findIndex(
        (tc) =>
          (tc.tool_call_id && tc.tool_call_id === toolCall.tool_call_id) ||
          (!tc.tool_call_id &&
            toolCall.tool_name &&
            toolCall.created_at &&
            getToolCallId(tc) === toolCallId)
      )
    },
    [getToolCallId]
  )

  /**
   * Process a single tool call and add/update it in the list
   */
  const processToolCall = useCallback(
    (toolCall: ToolCall, prevToolCalls: ToolCall[] = []): ToolCall[] => {
      const existingIndex = findExistingToolCall(toolCall, prevToolCalls)

      if (existingIndex >= 0) {
        // Update existing tool call
        const updatedToolCalls = [...prevToolCalls]
        updatedToolCalls[existingIndex] = {
          ...updatedToolCalls[existingIndex],
          ...toolCall
        }
        return updatedToolCalls
      }

      // Add new tool call
      return [...prevToolCalls, toolCall]
    },
    [findExistingToolCall]
  )

  /**
   * Process tool calls from a chunk, handling both single tool and array formats
   */
  const processChunkToolCalls = useCallback(
    (
      chunk: RunResponseContent | RunResponse,
      existingToolCalls: ToolCall[] = []
    ): ToolCall[] => {
      let updatedToolCalls = [...existingToolCalls]

      // Handle single tool object format
      if (chunk.tool) {
        updatedToolCalls = processToolCall(chunk.tool, updatedToolCalls)
      }

      // Handle tools array format
      if (chunk.tools && chunk.tools.length > 0) {
        for (const toolCall of chunk.tools) {
          updatedToolCalls = processToolCall(toolCall, updatedToolCalls)
        }
      }

      return updatedToolCalls
    },
    [processToolCall]
  )

  return {
    processToolCall,
    processChunkToolCalls,
    getToolCallId,
    findExistingToolCall
  }
}

export default useToolCallManager
