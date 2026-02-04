/**
 * Store Module
 *
 * This module provides domain-specific Zustand stores for better separation of concerns.
 * Each store handles a specific domain:
 *
 * - useEndpointStore: Endpoint configuration and status
 * - useAuthStore: Authentication token management
 * - useAgentsStore: Agents, teams, and mode selection
 * - useChatStore: Chat messages and streaming state
 * - useSessionsStore: Session management
 *
 * For backward compatibility, the combined `useStore` hook is also exported.
 */

import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import type { AgentDetails, TeamDetails, SessionEntry, ChatMessage } from '@/types/os'

// Re-export individual stores
export { useEndpointStore } from './useEndpointStore'
export { useAuthStore } from './useAuthStore'
export { useAgentsStore } from './useAgentsStore'
export { useChatStore } from './useChatStore'
export { useSessionsStore } from './useSessionsStore'

/**
 * Combined store interface for backward compatibility
 * @deprecated Use individual domain stores instead
 */
interface Store {
  // Endpoint state
  hydrated: boolean
  setHydrated: () => void
  endpoints: { endpoint: string; id__endpoint: string }[]
  setEndpoints: (endpoints: { endpoint: string; id__endpoint: string }[]) => void
  isEndpointActive: boolean
  setIsEndpointActive: (isActive: boolean) => void
  isEndpointLoading: boolean
  setIsEndpointLoading: (isLoading: boolean) => void
  selectedEndpoint: string
  setSelectedEndpoint: (selectedEndpoint: string) => void

  // Auth state
  authToken: string
  setAuthToken: (authToken: string) => void

  // Agents state
  agents: AgentDetails[]
  setAgents: (agents: AgentDetails[]) => void
  teams: TeamDetails[]
  setTeams: (teams: TeamDetails[]) => void
  selectedModel: string
  setSelectedModel: (model: string) => void
  mode: 'agent' | 'team'
  setMode: (mode: 'agent' | 'team') => void

  // Chat state
  messages: ChatMessage[]
  setMessages: (
    messages: ChatMessage[] | ((prevMessages: ChatMessage[]) => ChatMessage[])
  ) => void
  isStreaming: boolean
  setIsStreaming: (isStreaming: boolean) => void
  streamingErrorMessage: string
  setStreamingErrorMessage: (streamingErrorMessage: string) => void
  chatInputRef: React.RefObject<HTMLTextAreaElement | null>

  // Sessions state
  sessionsData: SessionEntry[] | null
  setSessionsData: (
    sessionsData:
      | SessionEntry[]
      | ((prevSessions: SessionEntry[] | null) => SessionEntry[] | null)
  ) => void
  isSessionsLoading: boolean
  setIsSessionsLoading: (isSessionsLoading: boolean) => void
}

/**
 * Combined store for backward compatibility
 * @deprecated Use individual domain stores (useEndpointStore, useAuthStore, etc.) instead
 */
export const useStore = create<Store>()(
  persist(
    (set) => ({
      // Endpoint state
      hydrated: false,
      setHydrated: () => set({ hydrated: true }),
      endpoints: [],
      setEndpoints: (endpoints) => set({ endpoints }),
      isEndpointActive: false,
      setIsEndpointActive: (isEndpointActive) => set({ isEndpointActive }),
      isEndpointLoading: true,
      setIsEndpointLoading: (isEndpointLoading) => set({ isEndpointLoading }),
      selectedEndpoint: 'http://localhost:7777',
      setSelectedEndpoint: (selectedEndpoint) => set({ selectedEndpoint }),

      // Auth state
      authToken: '',
      setAuthToken: (authToken) => set({ authToken }),

      // Agents state
      agents: [],
      setAgents: (agents) => set({ agents }),
      teams: [],
      setTeams: (teams) => set({ teams }),
      selectedModel: '',
      setSelectedModel: (selectedModel) => set({ selectedModel }),
      mode: 'agent',
      setMode: (mode) => set({ mode }),

      // Chat state
      messages: [],
      setMessages: (messages) =>
        set((state) => ({
          messages:
            typeof messages === 'function' ? messages(state.messages) : messages
        })),
      isStreaming: false,
      setIsStreaming: (isStreaming) => set({ isStreaming }),
      streamingErrorMessage: '',
      setStreamingErrorMessage: (streamingErrorMessage) =>
        set({ streamingErrorMessage }),
      chatInputRef: { current: null },

      // Sessions state
      sessionsData: null,
      setSessionsData: (sessionsData) =>
        set((state) => ({
          sessionsData:
            typeof sessionsData === 'function'
              ? sessionsData(state.sessionsData)
              : sessionsData
        })),
      isSessionsLoading: false,
      setIsSessionsLoading: (isSessionsLoading) => set({ isSessionsLoading })
    }),
    {
      name: 'endpoint-storage',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        selectedEndpoint: state.selectedEndpoint
      }),
      onRehydrateStorage: () => (state) => {
        state?.setHydrated?.()
      }
    }
  )
)
