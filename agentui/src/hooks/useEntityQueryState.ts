import { useQueryState } from 'nuqs'
import { useStore } from '@/store'

/**
 * Hook for managing entity-related query state
 * Consolidates agent, team, and session query parameters
 */
export const useEntityQueryState = () => {
  const [agentId, setAgentId] = useQueryState('agent')
  const [teamId, setTeamId] = useQueryState('team')
  const [sessionId, setSessionId] = useQueryState('session')
  const [dbId, setDbId] = useQueryState('db_id')
  const mode = useStore((state) => state.mode)

  // Get the current entity ID based on mode
  const currentEntityId = mode === 'team' ? teamId : agentId
  const setCurrentEntityId = mode === 'team' ? setTeamId : setAgentId

  // Clear all entity state
  const clearEntityState = () => {
    setAgentId(null)
    setTeamId(null)
    setSessionId(null)
    setDbId(null)
  }

  // Check if an entity is selected
  const hasSelectedEntity = Boolean(agentId || teamId)

  return {
    // Individual state
    agentId,
    setAgentId,
    teamId,
    setTeamId,
    sessionId,
    setSessionId,
    dbId,
    setDbId,
    mode,

    // Derived state
    currentEntityId,
    setCurrentEntityId,
    hasSelectedEntity,

    // Actions
    clearEntityState
  }
}

export default useEntityQueryState
