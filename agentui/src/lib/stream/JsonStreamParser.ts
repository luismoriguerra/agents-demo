/**
 * JSON Stream Parser
 *
 * A reusable parser for extracting complete JSON objects from a streaming buffer.
 * Handles partial JSON data and correctly tracks nested objects and string escaping.
 *
 * @example
 * const parser = new JsonStreamParser()
 *
 * // Process incoming chunks
 * parser.parse(chunk1, (obj) => console.log('Parsed:', obj))
 * parser.parse(chunk2, (obj) => console.log('Parsed:', obj))
 *
 * // Get remaining unparsed data
 * const remaining = parser.getBuffer()
 *
 * // Reset the parser
 * parser.flush()
 */
export class JsonStreamParser<T = unknown> {
  private buffer = ''

  /**
   * Parse incoming data and extract complete JSON objects
   * @param chunk - New data to add to the buffer
   * @param onObject - Callback for each complete JSON object found
   */
  parse(chunk: string, onObject: (obj: T) => void): void {
    this.buffer += chunk
    this.extractObjects(onObject)
  }

  /**
   * Get the current unparsed buffer content
   */
  getBuffer(): string {
    return this.buffer
  }

  /**
   * Clear the buffer
   */
  flush(): void {
    this.buffer = ''
  }

  /**
   * Extract complete JSON objects from the buffer
   */
  private extractObjects(onObject: (obj: T) => void): void {
    let currentIndex = 0
    let jsonStartIndex = this.buffer.indexOf('{', currentIndex)

    while (jsonStartIndex !== -1 && jsonStartIndex < this.buffer.length) {
      const jsonEndIndex = this.findMatchingBrace(jsonStartIndex)

      if (jsonEndIndex !== -1) {
        const jsonString = this.buffer.slice(jsonStartIndex, jsonEndIndex + 1)

        try {
          const parsed = JSON.parse(jsonString) as T
          onObject(parsed)
        } catch {
          // Move past the starting brace to avoid re-parsing invalid JSON
          jsonStartIndex = this.buffer.indexOf('{', jsonStartIndex + 1)
          continue
        }

        // Move past the parsed JSON and trim whitespace
        currentIndex = jsonEndIndex + 1
        this.buffer = this.buffer.slice(currentIndex).trim()
        currentIndex = 0
        jsonStartIndex = this.buffer.indexOf('{', currentIndex)
      } else {
        // Incomplete JSON, wait for more data
        break
      }
    }
  }

  /**
   * Find the index of the closing brace that matches the opening brace
   * @param startIndex - Index of the opening brace
   * @returns Index of the matching closing brace, or -1 if not found
   */
  private findMatchingBrace(startIndex: number): number {
    let braceCount = 0
    let inString = false
    let escapeNext = false

    for (let i = startIndex; i < this.buffer.length; i++) {
      const char = this.buffer[i]

      if (inString) {
        if (escapeNext) {
          escapeNext = false
        } else if (char === '\\') {
          escapeNext = true
        } else if (char === '"') {
          inString = false
        }
      } else {
        if (char === '"') {
          inString = true
        } else if (char === '{') {
          braceCount++
        } else if (char === '}') {
          braceCount--
          if (braceCount === 0) {
            return i
          }
        }
      }
    }

    return -1
  }
}

/**
 * Create a new JSON stream parser
 */
export const createJsonStreamParser = <T = unknown>(): JsonStreamParser<T> => {
  return new JsonStreamParser<T>()
}

export default JsonStreamParser
