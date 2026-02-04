import { ApiError, type ApiErrorHandler, defaultErrorHandler } from './errors'

interface ApiClientConfig {
  /** Base URL for API requests */
  baseUrl?: string
  /** Default headers to include in all requests */
  defaultHeaders?: Record<string, string>
  /** Error handler callback */
  onError?: ApiErrorHandler
  /** Auth token for Bearer authentication */
  authToken?: string
}

interface RequestOptions {
  /** HTTP method */
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH'
  /** Request headers */
  headers?: Record<string, string>
  /** Request body */
  body?: unknown
  /** Query parameters */
  params?: Record<string, string>
  /** Auth token override */
  authToken?: string
}

/**
 * API Client for making HTTP requests with consistent error handling
 */
export class ApiClient {
  private config: Required<Omit<ApiClientConfig, 'authToken'>> & { authToken?: string }

  constructor(config: ApiClientConfig = {}) {
    this.config = {
      baseUrl: config.baseUrl ?? '',
      defaultHeaders: config.defaultHeaders ?? { 'Content-Type': 'application/json' },
      onError: config.onError ?? defaultErrorHandler,
      authToken: config.authToken
    }
  }

  /**
   * Create a new client with updated config
   */
  withConfig(config: Partial<ApiClientConfig>): ApiClient {
    return new ApiClient({ ...this.config, ...config })
  }

  /**
   * Set the auth token
   */
  withAuth(authToken: string): ApiClient {
    return this.withConfig({ authToken })
  }

  /**
   * Set the error handler
   */
  withErrorHandler(onError: ApiErrorHandler): ApiClient {
    return this.withConfig({ onError })
  }

  /**
   * Build headers for a request
   */
  private buildHeaders(options: RequestOptions): HeadersInit {
    const headers: Record<string, string> = {
      ...this.config.defaultHeaders,
      ...options.headers
    }

    const token = options.authToken ?? this.config.authToken
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    return headers
  }

  /**
   * Build URL with query parameters
   */
  private buildUrl(endpoint: string, params?: Record<string, string>): string {
    const url = new URL(endpoint, this.config.baseUrl || undefined)
    
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          url.searchParams.set(key, value)
        }
      })
    }

    return url.toString()
  }

  /**
   * Make an HTTP request
   */
  async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const { method = 'GET', body, params } = options
    const url = this.buildUrl(endpoint, params)

    try {
      const response = await fetch(url, {
        method,
        headers: this.buildHeaders(options),
        body: body ? JSON.stringify(body) : undefined
      })

      if (!response.ok) {
        const error = new ApiError(
          response.status,
          response.statusText || `Request failed with status ${response.status}`,
          endpoint
        )
        this.config.onError(error)
        throw error
      }

      // Handle empty responses
      const contentType = response.headers.get('content-type')
      if (contentType?.includes('application/json')) {
        return await response.json()
      }

      return response as unknown as T
    } catch (error) {
      if (error instanceof ApiError) {
        throw error
      }

      const apiError = new ApiError(
        0,
        error instanceof Error ? error.message : 'Unknown error occurred',
        endpoint
      )
      this.config.onError(apiError)
      throw apiError
    }
  }

  /**
   * GET request
   */
  async get<T>(endpoint: string, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'GET' })
  }

  /**
   * POST request
   */
  async post<T>(endpoint: string, body?: unknown, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'POST', body })
  }

  /**
   * PUT request
   */
  async put<T>(endpoint: string, body?: unknown, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'PUT', body })
  }

  /**
   * DELETE request
   */
  async delete<T>(endpoint: string, options: Omit<RequestOptions, 'method'> = {}): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'DELETE' })
  }

  /**
   * PATCH request
   */
  async patch<T>(endpoint: string, body?: unknown, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: 'PATCH', body })
  }
}

/**
 * Create a pre-configured API client
 */
export const createApiClient = (config?: ApiClientConfig): ApiClient => {
  return new ApiClient(config)
}

/**
 * Default API client instance
 */
export const apiClient = new ApiClient()
