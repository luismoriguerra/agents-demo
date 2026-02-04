import { JsonStreamParser } from './JsonStreamParser'

/**
 * Event Stream Reader
 *
 * An async generator for reading and parsing streaming JSON responses.
 *
 * @example
 * const response = await fetch('/api/stream')
 * for await (const event of readEventStream<MyEventType>(response)) {
 *   console.log('Received:', event)
 * }
 */

interface EventStreamOptions {
  /** Optional transform function to convert raw objects */
  transform?: <T, R>(obj: T) => R
}

/**
 * Read a streaming response and yield parsed JSON objects
 * @param response - Fetch Response object with streaming body
 * @param options - Optional configuration
 */
export async function* readEventStream<T>(
  response: Response,
  options?: EventStreamOptions
): AsyncGenerator<T> {
  if (!response.body) {
    throw new Error('Response body is not available')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  const parser = new JsonStreamParser<T>()

  const pendingObjects: T[] = []

  try {
    while (true) {
      const { done, value } = await reader.read()

      if (done) {
        // Process any remaining data in the buffer
        const remaining = parser.getBuffer()
        if (remaining.trim()) {
          try {
            const obj = JSON.parse(remaining) as T
            const transformed = options?.transform ? options.transform(obj) : obj
            yield transformed as T
          } catch {
            // Ignore incomplete JSON at end of stream
          }
        }
        break
      }

      // Decode and parse the chunk
      const chunk = decoder.decode(value, { stream: true })
      parser.parse(chunk, (obj) => {
        pendingObjects.push(obj)
      })

      // Yield all parsed objects
      while (pendingObjects.length > 0) {
        const obj = pendingObjects.shift()!
        const transformed = options?.transform ? options.transform(obj) : obj
        yield transformed as T
      }
    }
  } finally {
    reader.releaseLock()
  }
}

/**
 * Read a streaming response and call a callback for each event
 * @param response - Fetch Response object with streaming body
 * @param onEvent - Callback for each parsed event
 * @param onError - Optional error callback
 * @param onComplete - Optional completion callback
 */
export async function processEventStream<T>(
  response: Response,
  onEvent: (event: T) => void,
  onError?: (error: Error) => void,
  onComplete?: () => void
): Promise<void> {
  try {
    for await (const event of readEventStream<T>(response)) {
      onEvent(event)
    }
    onComplete?.()
  } catch (error) {
    onError?.(error instanceof Error ? error : new Error(String(error)))
  }
}

export default readEventStream
