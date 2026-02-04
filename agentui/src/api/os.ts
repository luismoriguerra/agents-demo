import { APIRoutes } from './routes'
import { ApiError } from '@/lib/api'
import type { AgentDetails, Sessions, TeamDetails } from '@/types/os'

/**
 * Helper function to create headers with optional auth token
 */
const createHeaders = (authToken?: string): HeadersInit => {
  const headers: HeadersInit = {
    'Content-Type': 'application/json'
  }

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`
  }

  return headers
}

/**
 * Fetch all agents from the endpoint
 * @throws {ApiError} When the request fails
 */
export const getAgentsAPI = async (
  endpoint: string,
  authToken?: string
): Promise<AgentDetails[]> => {
  const url = APIRoutes.GetAgents(endpoint)
  
  const response = await fetch(url, {
    method: 'GET',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Failed to fetch agents: ${response.statusText}`,
      url
    )
  }

  return response.json()
}

/**
 * Check endpoint health status
 * @returns HTTP status code
 */
export const getStatusAPI = async (
  base: string,
  authToken?: string
): Promise<number> => {
  const response = await fetch(APIRoutes.Status(base), {
    method: 'GET',
    headers: createHeaders(authToken)
  })
  return response.status
}

/**
 * Fetch all sessions for an agent or team
 * @throws {ApiError} When the request fails (except 404)
 */
export const getAllSessionsAPI = async (
  base: string,
  type: 'agent' | 'team',
  componentId: string,
  dbId: string,
  authToken?: string
): Promise<Sessions | { data: [] }> => {
  const url = new URL(APIRoutes.GetSessions(base))
  url.searchParams.set('type', type)
  url.searchParams.set('component_id', componentId)
  url.searchParams.set('db_id', dbId)

  const response = await fetch(url.toString(), {
    method: 'GET',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    if (response.status === 404) {
      return { data: [] }
    }
    throw new ApiError(
      response.status,
      `Failed to fetch sessions: ${response.statusText}`,
      url.toString()
    )
  }

  return response.json()
}

/**
 * Fetch a specific session by ID
 * @throws {ApiError} When the request fails
 */
export const getSessionAPI = async (
  base: string,
  type: 'agent' | 'team',
  sessionId: string,
  dbId?: string,
  authToken?: string
): Promise<unknown> => {
  const queryParams = new URLSearchParams({ type })
  if (dbId) queryParams.append('db_id', dbId)

  const url = `${APIRoutes.GetSession(base, sessionId)}?${queryParams.toString()}`
  
  const response = await fetch(url, {
    method: 'GET',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Failed to fetch session: ${response.statusText}`,
      url
    )
  }

  return response.json()
}

/**
 * Delete a session
 * @throws {ApiError} When the request fails
 */
export const deleteSessionAPI = async (
  base: string,
  dbId: string,
  sessionId: string,
  authToken?: string
): Promise<Response> => {
  const queryParams = new URLSearchParams()
  if (dbId) queryParams.append('db_id', dbId)
  
  const url = `${APIRoutes.DeleteSession(base, sessionId)}?${queryParams.toString()}`
  
  const response = await fetch(url, {
    method: 'DELETE',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Failed to delete session: ${response.statusText}`,
      url
    )
  }

  return response
}

/**
 * Fetch all teams from the endpoint
 * @throws {ApiError} When the request fails
 */
export const getTeamsAPI = async (
  endpoint: string,
  authToken?: string
): Promise<TeamDetails[]> => {
  const url = APIRoutes.GetTeams(endpoint)
  
  const response = await fetch(url, {
    method: 'GET',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Failed to fetch teams: ${response.statusText}`,
      url
    )
  }

  return response.json()
}

/**
 * Delete a team session
 * @throws {ApiError} When the request fails
 */
export const deleteTeamSessionAPI = async (
  base: string,
  teamId: string,
  sessionId: string,
  authToken?: string
): Promise<Response> => {
  const url = APIRoutes.DeleteTeamSession(base, teamId, sessionId)
  
  const response = await fetch(url, {
    method: 'DELETE',
    headers: createHeaders(authToken)
  })

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Failed to delete team session: ${response.statusText}`,
      url
    )
  }

  return response
}
