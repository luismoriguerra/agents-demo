/**
 * Types Module
 *
 * This module provides organized TypeScript types for the application.
 * Types are organized into three categories:
 *
 * - domain: Core business entities (Agent, Team, Message, Session, Media)
 * - api: API-related types (Events, Responses)
 * - ui: UI component props
 *
 * This file re-exports all types for backward compatibility.
 * For new code, consider importing directly from the specific module:
 *
 * @example
 * // Import from domain
 * import type { ChatMessage, ToolCall } from '@/types/domain'
 *
 * // Import from api
 * import type { RunEvent, RunResponse } from '@/types/api'
 *
 * // Import from ui
 * import type { ReasoningStepProps } from '@/types/ui'
 */

// Domain types
export {
  // Agent types
  type Model,
  type Agent,
  type Team,
  type AgentDetails,
  type TeamDetails,

  // Message types
  type ToolCall,
  type ReasoningSteps,
  type ReasoningMessage,
  type ReferenceData,
  type Reference,
  type AgentExtraData,
  type ChatMessage,
  type ChatEntry,

  // Session types
  type SessionEntry,
  type Pagination,
  type Sessions,

  // Media types
  type ImageData,
  type VideoData,
  type AudioData,
  type ResponseAudio
} from './domain'

// API types
export {
  RunEvent,
  type NewRunResponse,
  type RunResponseContent,
  type RunResponse
} from './api'

// UI types
export {
  type ReasoningStepProps,
  type ReasoningProps,
  type ToolCallProps
} from './ui'
