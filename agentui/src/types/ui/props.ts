/**
 * UI Component Props types
 */

import type { ToolCall, ReasoningSteps } from '../domain'

export interface ReasoningStepProps {
  index: number
  stepTitle: string
}

export interface ReasoningProps {
  reasoning: ReasoningSteps[]
}

export type ToolCallProps = {
  tools: ToolCall
}
