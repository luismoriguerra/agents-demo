/**
 * Custom API Error class with status code and message
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly endpoint?: string
  ) {
    super(message)
    this.name = 'ApiError'
  }

  get isNotFound(): boolean {
    return this.status === 404
  }

  get isUnauthorized(): boolean {
    return this.status === 401
  }

  get isForbidden(): boolean {
    return this.status === 403
  }

  get isServerError(): boolean {
    return this.status >= 500
  }
}

/**
 * Error handler type for API errors
 */
export type ApiErrorHandler = (error: ApiError) => void

/**
 * Default error handler (no-op)
 */
export const defaultErrorHandler: ApiErrorHandler = () => {}

/**
 * Create an error handler that logs to console
 */
export const createConsoleErrorHandler = (): ApiErrorHandler => (error) => {
  console.error(`API Error [${error.status}]: ${error.message}`, error.endpoint)
}
