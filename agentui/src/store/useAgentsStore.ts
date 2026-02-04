import { create } from 'zustand'
import type { AgentDetails, TeamDetails } from '@/types/os'

interface AgentsState {
  /** List of available agents */
  agents: AgentDetails[]
  /** List of available teams */
  teams: TeamDetails[]
  /** Current mode: agent or team */
  mode: 'agent' | 'team'
  /** Currently selected model identifier */
  selectedModel: string
}

interface AgentsActions {
  setAgents: (agents: AgentDetails[]) => void
  setTeams: (teams: TeamDetails[]) => void
  setMode: (mode: 'agent' | 'team') => void
  setSelectedModel: (model: string) => void
  clearAgents: () => void
  clearTeams: () => void
}

type AgentsStore = AgentsState & AgentsActions

export const useAgentsStore = create<AgentsStore>()((set) => ({
  // State
  agents: [],
  teams: [],
  mode: 'agent',
  selectedModel: '',

  // Actions
  setAgents: (agents) => set({ agents }),
  setTeams: (teams) => set({ teams }),
  setMode: (mode) => set({ mode }),
  setSelectedModel: (selectedModel) => set({ selectedModel }),
  clearAgents: () => set({ agents: [] }),
  clearTeams: () => set({ teams: [] })
}))
