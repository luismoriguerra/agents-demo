import type {
  ChatMessage,
  ToolCall,
  AgentExtraData,
  ImageData,
  VideoData,
  AudioData,
  ResponseAudio,
  ReasoningSteps,
  ReferenceData
} from '@/types/os'

/**
 * Message Builder
 *
 * A fluent builder for constructing ChatMessage objects with proper defaults.
 *
 * @example
 * const message = new MessageBuilder()
 *   .role('agent')
 *   .content('Hello, how can I help you?')
 *   .withToolCalls([toolCall1, toolCall2])
 *   .build()
 *
 * // Or use the factory function
 * const userMessage = createMessage()
 *   .role('user')
 *   .content('What is the weather?')
 *   .build()
 */
export class MessageBuilder {
  private message: Partial<ChatMessage> = {}

  /**
   * Set the message role
   */
  role(role: ChatMessage['role']): this {
    this.message.role = role
    return this
  }

  /**
   * Set the message content
   */
  content(content: string): this {
    this.message.content = content
    return this
  }

  /**
   * Append to the message content
   */
  appendContent(content: string): this {
    this.message.content = (this.message.content ?? '') + content
    return this
  }

  /**
   * Set the created_at timestamp
   */
  createdAt(timestamp: number): this {
    this.message.created_at = timestamp
    return this
  }

  /**
   * Set created_at to now (unix timestamp in seconds)
   */
  createdNow(): this {
    this.message.created_at = Math.floor(Date.now() / 1000)
    return this
  }

  /**
   * Set streaming error state
   */
  streamingError(hasError: boolean): this {
    this.message.streamingError = hasError
    return this
  }

  /**
   * Set tool calls
   */
  withToolCalls(toolCalls: ToolCall[]): this {
    this.message.tool_calls = toolCalls
    return this
  }

  /**
   * Add a single tool call
   */
  addToolCall(toolCall: ToolCall): this {
    if (!this.message.tool_calls) {
      this.message.tool_calls = []
    }
    this.message.tool_calls.push(toolCall)
    return this
  }

  /**
   * Set extra data (reasoning steps, references)
   */
  withExtraData(extraData: AgentExtraData): this {
    this.message.extra_data = extraData
    return this
  }

  /**
   * Set reasoning steps
   */
  withReasoningSteps(steps: ReasoningSteps[]): this {
    if (!this.message.extra_data) {
      this.message.extra_data = {}
    }
    this.message.extra_data.reasoning_steps = steps
    return this
  }

  /**
   * Add a reasoning step
   */
  addReasoningStep(step: ReasoningSteps): this {
    if (!this.message.extra_data) {
      this.message.extra_data = {}
    }
    if (!this.message.extra_data.reasoning_steps) {
      this.message.extra_data.reasoning_steps = []
    }
    this.message.extra_data.reasoning_steps.push(step)
    return this
  }

  /**
   * Set references
   */
  withReferences(references: ReferenceData[]): this {
    if (!this.message.extra_data) {
      this.message.extra_data = {}
    }
    this.message.extra_data.references = references
    return this
  }

  /**
   * Set images
   */
  withImages(images: ImageData[]): this {
    this.message.images = images
    return this
  }

  /**
   * Set videos
   */
  withVideos(videos: VideoData[]): this {
    this.message.videos = videos
    return this
  }

  /**
   * Set audio data
   */
  withAudio(audio: AudioData[]): this {
    this.message.audio = audio
    return this
  }

  /**
   * Set response audio
   */
  withResponseAudio(responseAudio: ResponseAudio): this {
    this.message.response_audio = responseAudio
    return this
  }

  /**
   * Set all media at once
   */
  withMedia(media: {
    images?: ImageData[]
    videos?: VideoData[]
    audio?: AudioData[]
    responseAudio?: ResponseAudio
  }): this {
    if (media.images) this.message.images = media.images
    if (media.videos) this.message.videos = media.videos
    if (media.audio) this.message.audio = media.audio
    if (media.responseAudio) this.message.response_audio = media.responseAudio
    return this
  }

  /**
   * Build the final ChatMessage object
   * @throws Error if required fields are missing
   */
  build(): ChatMessage {
    if (!this.message.role) {
      throw new Error('Message role is required')
    }
    if (this.message.content === undefined) {
      this.message.content = ''
    }
    if (!this.message.created_at) {
      this.message.created_at = Math.floor(Date.now() / 1000)
    }

    return this.message as ChatMessage
  }

  /**
   * Build without validation (useful for partial updates)
   */
  buildPartial(): Partial<ChatMessage> {
    return { ...this.message }
  }

  /**
   * Reset the builder
   */
  reset(): this {
    this.message = {}
    return this
  }

  /**
   * Clone the current builder state
   */
  clone(): MessageBuilder {
    const cloned = new MessageBuilder()
    cloned.message = { ...this.message }
    if (this.message.tool_calls) {
      cloned.message.tool_calls = [...this.message.tool_calls]
    }
    if (this.message.extra_data) {
      cloned.message.extra_data = { ...this.message.extra_data }
    }
    return cloned
  }
}

/**
 * Create a new message builder
 */
export const createMessage = (): MessageBuilder => {
  return new MessageBuilder()
}

/**
 * Create a user message
 */
export const createUserMessage = (content: string): ChatMessage => {
  return createMessage().role('user').content(content).createdNow().build()
}

/**
 * Create an agent message placeholder (for streaming)
 */
export const createAgentPlaceholder = (): ChatMessage => {
  return createMessage()
    .role('agent')
    .content('')
    .streamingError(false)
    .withToolCalls([])
    .createdNow()
    .build()
}

export default MessageBuilder
