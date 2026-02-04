import { useCallback, useRef } from 'react'
import { useStore } from '@/store'
import type { SessionEntry } from '@/types/os'

/**
 * Hook for tracking and managing session state during streaming
 */
export const useSessionTracker = () => {
  const setSessionsData = useStore((state) => state.setSessionsData)
  const newSessionIdRef = useRef<string | null>(null)

  /**
   * Track a new session when streaming starts
   */
  const trackNewSession = useCallback(
    (sessionId: string, sessionName: string, createdAt: number) => {
      newSessionIdRef.current = sessionId

      const sessionData: SessionEntry = {
        session_id: sessionId,
        session_name: sessionName,
        created_at: createdAt
      }

      setSessionsData((prevSessionsData) => {
        const sessionExists = prevSessionsData?.some(
          (session) => session.session_id === sessionId
        )
        if (sessionExists) {
          return prevSessionsData
        }
        return [sessionData, ...(prevSessionsData ?? [])]
      })
    },
    [setSessionsData]
  )

  /**
   * Remove a session (e.g., on error)
   */
  const removeSession = useCallback(
    (sessionId?: string) => {
      const idToRemove = sessionId ?? newSessionIdRef.current
      if (!idToRemove) return

      setSessionsData(
        (prevSessionsData) =>
          prevSessionsData?.filter(
            (session) => session.session_id !== idToRemove
          ) ?? null
      )
    },
    [setSessionsData]
  )

  /**
   * Clean up session tracking on error
   */
  const handleSessionError = useCallback(() => {
    if (newSessionIdRef.current) {
      removeSession(newSessionIdRef.current)
    }
  }, [removeSession])

  /**
   * Reset session tracking
   */
  const resetTracking = useCallback(() => {
    newSessionIdRef.current = null
  }, [])

  /**
   * Get the currently tracked session ID
   */
  const getTrackedSessionId = useCallback(() => {
    return newSessionIdRef.current
  }, [])

  return {
    trackNewSession,
    removeSession,
    handleSessionError,
    resetTracking,
    getTrackedSessionId
  }
}

export default useSessionTracker
