/**
 * Domain types for Agents and Teams
 */

export interface Model {
  name: string
  model: string
  provider: string
}

export interface Agent {
  agent_id: string
  name: string
  description: string
  model: Model
  storage?: boolean
}

export interface Team {
  team_id: string
  name: string
  description: string
  model: Model
  storage?: boolean
}

export interface AgentDetails {
  id: string
  name?: string
  db_id?: string
  model?: Model
}

export interface TeamDetails {
  id: string
  name?: string
  db_id?: string
  model?: Model
}
