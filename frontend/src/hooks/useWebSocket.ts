import { useCallback, useEffect, useRef, useState } from 'react'
import type { WebSocketMessage, Voice, Language } from '../types'

type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

interface UseWebSocketOptions {
  sessionId: string
  onTranscription?: (text: string, isFinal: boolean) => void
  onAiResponse?: (response: string) => void
  onAudioChunk?: (audio: string) => void
  onAudioComplete?: () => void
  onStatus?: (message: string) => void
  onError?: (error: string) => void
  onLatency?: (stt: number, llm: number, tts: number, total: number) => void
}

interface UseWebSocketReturn {
  status: ConnectionStatus
  sendStartRecording: () => void
  sendStopRecording: () => void
  sendAudioChunk: (data: string) => void
  sendConfig: (voice: Voice, language: Language) => void
  sendClearHistory: () => void
  latencyMs: number | null
}

export function useWebSocket(options: UseWebSocketOptions): UseWebSocketReturn {
  const {
    sessionId,
    onTranscription,
    onAiResponse,
    onAudioChunk,
    onAudioComplete,
    onStatus,
    onError,
    onLatency,
  } = options

  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const reconnectAttemptsRef = useRef(0)
  const maxReconnectAttempts = 5
  const mountedRef = useRef(true)

  const [status, setStatus] = useState<ConnectionStatus>('connecting')
  const [latencyMs] = useState<number | null>(null)

  const connect = useCallback(() => {
    if (!mountedRef.current) return

    const url = `ws://localhost:8000/ws/voice/${sessionId}`
    let ws: WebSocket

    try {
      ws = new WebSocket(url)
    } catch {
      setStatus('error')
      return
    }

    ws.onopen = () => {
      if (!mountedRef.current) { ws.close(); return }
      setStatus('connected')
      reconnectAttemptsRef.current = 0
    }

    ws.onmessage = (event) => {
      if (!mountedRef.current) return
      try {
        const msg: WebSocketMessage = JSON.parse(event.data)
        switch (msg.type) {
          case 'transcription':
            onTranscription?.(msg.text ?? '', msg.is_final ?? false)
            break
          case 'ai_response':
            onAiResponse?.(msg.response ?? '')
            break
          case 'audio_chunk':
            onAudioChunk?.(msg.audio ?? '')
            break
          case 'audio_complete':
            onAudioComplete?.()
            break
          case 'status':
            onStatus?.(msg.message ?? '')
            break
          case 'error':
            onError?.(msg.error ?? 'Unknown error')
            break
          case 'latency':
            onLatency?.(
              msg.stt_ms ?? 0,
              msg.llm_ms ?? 0,
              msg.tts_ms ?? 0,
              msg.total_ms ?? 0
            )
            break
        }
      } catch {
        // Ignore parse errors
      }
    }

    ws.onerror = () => {
      if (!mountedRef.current) return
      setStatus('error')
    }

    ws.onclose = () => {
      if (!mountedRef.current) return
      setStatus('disconnected')

      // Auto-reconnect with exponential backoff
      if (reconnectAttemptsRef.current < maxReconnectAttempts) {
        const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 30000)
        reconnectAttemptsRef.current++
        reconnectTimeoutRef.current = setTimeout(() => {
          if (mountedRef.current) {
            setStatus('connecting')
            connect()
          }
        }, delay)
      }
    }

    wsRef.current = ws
  }, [sessionId, onTranscription, onAiResponse, onAudioChunk, onAudioComplete, onStatus, onError, onLatency])

  useEffect(() => {
    mountedRef.current = true
    connect()

    return () => {
      mountedRef.current = false
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  const safeSend = useCallback((data: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  const sendStartRecording = useCallback(() => {
    safeSend({ type: 'start_recording' })
  }, [safeSend])

  const sendStopRecording = useCallback(() => {
    safeSend({ type: 'stop_recording' })
  }, [safeSend])

  const sendAudioChunk = useCallback((data: string) => {
    safeSend({ type: 'audio_chunk', audio: data })
  }, [safeSend])

  const sendConfig = useCallback((voice: Voice, language: Language) => {
    safeSend({ type: 'config', voice, language })
  }, [safeSend])

  const sendClearHistory = useCallback(() => {
    safeSend({ type: 'clear_history' })
  }, [safeSend])

  return {
    status,
    sendStartRecording,
    sendStopRecording,
    sendAudioChunk,
    sendConfig,
    sendClearHistory,
    latencyMs,
  }
}
