import { create } from 'zustand'
import type { SessionEntry } from '@/types/os'

interface SessionsState {
  /** List of session entries */
  sessionsData: SessionEntry[] | null
  /** Whether sessions are loading */
  isSessionsLoading: boolean
}

interface SessionsActions {
  setSessionsData: (
    sessionsData:
      | SessionEntry[]
      | ((prevSessions: SessionEntry[] | null) => SessionEntry[] | null)
  ) => void
  addSession: (session: SessionEntry) => void
  removeSession: (sessionId: string) => void
  clearSessions: () => void
  setIsSessionsLoading: (isLoading: boolean) => void
}

type SessionsStore = SessionsState & SessionsActions

export const useSessionsStore = create<SessionsStore>()((set) => ({
  // State
  sessionsData: null,
  isSessionsLoading: false,

  // Actions
  setSessionsData: (sessionsData) =>
    set((state) => ({
      sessionsData:
        typeof sessionsData === 'function'
          ? sessionsData(state.sessionsData)
          : sessionsData
    })),
  addSession: (session) =>
    set((state) => ({
      sessionsData: [session, ...(state.sessionsData ?? [])]
    })),
  removeSession: (sessionId) =>
    set((state) => ({
      sessionsData:
        state.sessionsData?.filter((s) => s.session_id !== sessionId) ?? null
    })),
  clearSessions: () => set({ sessionsData: null }),
  setIsSessionsLoading: (isSessionsLoading) => set({ isSessionsLoading })
}))
