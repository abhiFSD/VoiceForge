export type OrbState = 'idle' | 'listening' | 'thinking' | 'speaking'

export type Voice =
  | 'en-US-GuyNeural'
  | 'en-US-AriaNeural'
  | 'en-GB-RyanNeural'
  | 'hi-IN-MadhurNeural'
  | 'hi-IN-SwaraNeural'

export type Language = 'EN' | 'HI'

export interface TranscriptMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  timestamp: Date
  latencyMs?: number
}

export interface LatencyStats {
  stt: number | null
  llm: number | null
  tts: number | null
  total: number | null
}

export interface WebSocketMessage {
  type:
    | 'transcription'
    | 'ai_response'
    | 'audio_chunk'
    | 'audio_complete'
    | 'status'
    | 'error'
    | 'latency'
  // transcription
  text?: string
  is_final?: boolean
  // ai_response
  response?: string
  // audio_chunk
  audio?: string // base64
  // status
  message?: string
  // error
  error?: string
  // latency
  stt_ms?: number
  llm_ms?: number
  tts_ms?: number
  total_ms?: number
}

export interface VoiceOption {
  value: Voice
  label: string
  lang: Language
}

export const VOICE_OPTIONS: VoiceOption[] = [
  { value: 'en-US-GuyNeural', label: 'Guy (EN)', lang: 'EN' },
  { value: 'en-US-AriaNeural', label: 'Aria (EN)', lang: 'EN' },
  { value: 'en-GB-RyanNeural', label: 'Ryan (EN)', lang: 'EN' },
  { value: 'hi-IN-MadhurNeural', label: 'Madhur (HI)', lang: 'HI' },
  { value: 'hi-IN-SwaraNeural', label: 'Swara (HI)', lang: 'HI' },
]

export const DEMO_EXCHANGES: Array<{ user: string; assistant: string }> = [
  {
    user: "What can you help me with?",
    assistant: "I can assist with a wide range of tasks — answering questions, brainstorming ideas, writing, coding, analysis, and much more. Think of me as a knowledgeable companion available any time you need one.",
  },
  {
    user: "Tell me something fascinating about the universe.",
    assistant: "Here's a mind-bender: there are more stars in the observable universe than grains of sand on all of Earth's beaches. Yet despite this incomprehensible scale, the universe is mostly empty space — about 99.9999% of an atom is void. We're essentially talking to each other across a vast cosmic emptiness.",
  },
  {
    user: "How does real-time voice AI work?",
    assistant: "It's a three-stage pipeline. First, your speech is converted to text using automatic speech recognition. Then a large language model processes that text and generates a response. Finally, text-to-speech synthesis converts the response back to audio. The magic is doing all three stages in under a second.",
  },
  {
    user: "What makes this different from other voice assistants?",
    assistant: "Most voice assistants are optimized for short commands. VoiceForge is built for natural, flowing conversation — handling nuance, context, and complex topics. The architecture uses streaming at every stage to minimize latency, so responses feel immediate rather than staged.",
  },
]
