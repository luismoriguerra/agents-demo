import { create } from 'zustand'
import type { ChatMessage } from '@/types/os'

interface ChatState {
  /** Chat messages */
  messages: ChatMessage[]
  /** Whether a response is currently streaming */
  isStreaming: boolean
  /** Error message from streaming */
  streamingErrorMessage: string
  /** Reference to the chat input element */
  chatInputRef: React.RefObject<HTMLTextAreaElement | null>
}

interface ChatActions {
  setMessages: (
    messages: ChatMessage[] | ((prevMessages: ChatMessage[]) => ChatMessage[])
  ) => void
  addMessage: (message: ChatMessage) => void
  clearMessages: () => void
  setIsStreaming: (isStreaming: boolean) => void
  setStreamingErrorMessage: (message: string) => void
  updateLastMessage: (updates: Partial<ChatMessage>) => void
}

type ChatStore = ChatState & ChatActions

export const useChatStore = create<ChatStore>()((set) => ({
  // State
  messages: [],
  isStreaming: false,
  streamingErrorMessage: '',
  chatInputRef: { current: null },

  // Actions
  setMessages: (messages) =>
    set((state) => ({
      messages:
        typeof messages === 'function' ? messages(state.messages) : messages
    })),
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message]
    })),
  clearMessages: () => set({ messages: [] }),
  setIsStreaming: (isStreaming) => set({ isStreaming }),
  setStreamingErrorMessage: (streamingErrorMessage) =>
    set({ streamingErrorMessage }),
  updateLastMessage: (updates) =>
    set((state) => {
      if (state.messages.length === 0) return state
      const newMessages = [...state.messages]
      const lastIndex = newMessages.length - 1
      newMessages[lastIndex] = { ...newMessages[lastIndex], ...updates }
      return { messages: newMessages }
    })
}))
