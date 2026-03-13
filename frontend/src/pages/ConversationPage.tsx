import React, { useCallback, useEffect, useRef, useState } from 'react'
import { VoiceOrb } from '../components/VoiceOrb'
import { Transcript } from '../components/Transcript'
import { StatusBar } from '../components/StatusBar'
import { PushToTalkButton } from '../components/PushToTalkButton'
import { SettingsPanel } from '../components/SettingsPanel'
import { WaveformVisualizer } from '../components/WaveformVisualizer'
import { useWebSocket } from '../hooks/useWebSocket'
import { useAudioRecorder } from '../hooks/useAudioRecorder'
import { useAudioPlayer } from '../hooks/useAudioPlayer'
import type {
  OrbState,
  Voice,
  Language,
  TranscriptMessage,
  LatencyStats,
} from '../types'
import { DEMO_EXCHANGES } from '../types'
import { AlertCircle, Info } from 'lucide-react'

let msgIdCounter = 0
const makeId = () => `msg-${++msgIdCounter}-${Date.now()}`

const DEFAULT_VOICE: Voice = 'en-US-GuyNeural'
const DEFAULT_LANGUAGE: Language = 'EN'

export const ConversationPage: React.FC = () => {
  const sessionId = useRef(`session-${Date.now()}`).current
  const sessionStartRef = useRef<Date | null>(null)

  const [orbState, setOrbState] = useState<OrbState>('idle')
  const [messages, setMessages] = useState<TranscriptMessage[]>([])
  const [isThinking, setIsThinking] = useState(false)
  const [voice, setVoice] = useState<Voice>(DEFAULT_VOICE)
  const [language, setLanguage] = useState<Language>(DEFAULT_LANGUAGE)
  const [volume, setVolume] = useState(0.85)
  const [autoMode, setAutoMode] = useState(false)
  const [latencyStats, setLatencyStats] = useState<LatencyStats>({ stt: null, llm: null, tts: null, total: null })
  const [isDemo, setIsDemo] = useState(false)
  const [demoIndex, setDemoIndex] = useState(0)

  // Audio player
  const { isPlaying, enqueueChunk, onComplete, stop: stopPlayer } = useAudioPlayer()

  // Audio recorder
  const { isRecording, audioLevel, startRecording, stopRecording } = useAudioRecorder({
    onAudioChunk: useCallback((b64: string) => {
      sendAudioChunk(b64)
    }, []),
    onAudioLevel: useCallback((_level: number) => {
      // Used by WaveformVisualizer via audioLevel state
    }, []),
  })

  // WebSocket
  const {
    status: wsStatus,
    sendStartRecording,
    sendStopRecording,
    sendAudioChunk,
    sendConfig,
    sendClearHistory,
  } = useWebSocket({
    sessionId,
    onTranscription: useCallback((text: string, isFinal: boolean) => {
      if (isFinal && text.trim()) {
        addMessage('user', text)
        setOrbState('thinking')
        setIsThinking(true)
      }
    }, []),
    onAiResponse: useCallback((response: string) => {
      addMessage('assistant', response)
      setIsThinking(false)
      setOrbState('speaking')
    }, []),
    onAudioChunk: useCallback((audio: string) => {
      enqueueChunk(audio)
    }, [enqueueChunk]),
    onAudioComplete: useCallback(() => {
      onComplete()
    }, [onComplete]),
    onStatus: useCallback((msg: string) => {
      console.log('WS status:', msg)
    }, []),
    onError: useCallback((err: string) => {
      console.error('WS error:', err)
    }, []),
    onLatency: useCallback((stt: number, llm: number, tts: number, total: number) => {
      setLatencyStats({ stt, llm, tts, total })
    }, []),
  })

  // Detect demo mode when WS fails
  useEffect(() => {
    if (wsStatus === 'error' || wsStatus === 'disconnected') {
      // Give it a moment to connect before declaring demo mode
      const t = setTimeout(() => {
        setIsDemo(true)
      }, 3000)
      return () => clearTimeout(t)
    } else if (wsStatus === 'connected') {
      setIsDemo(false)
    }
  }, [wsStatus])

  // Update orb based on recording/playing state
  useEffect(() => {
    if (isRecording) setOrbState('listening')
    else if (isThinking) setOrbState('thinking')
    else if (isPlaying) setOrbState('speaking')
    else setOrbState('idle')
  }, [isRecording, isThinking, isPlaying])

  // Track session start
  useEffect(() => {
    sessionStartRef.current = new Date()
  }, [])

  // Sync config when voice/language changes
  useEffect(() => {
    sendConfig(voice, language)
  }, [voice, language, sendConfig])

  const addMessage = useCallback((role: 'user' | 'assistant', text: string, latencyMs?: number) => {
    setMessages(prev => [...prev, {
      id: makeId(),
      role,
      text,
      timestamp: new Date(),
      latencyMs,
    }])
  }, [])

  // Demo mode: simulate conversation
  const runDemoExchange = useCallback(async () => {
    const exchange = DEMO_EXCHANGES[demoIndex % DEMO_EXCHANGES.length]

    // User message
    addMessage('user', exchange.user)
    setOrbState('thinking')
    setIsThinking(true)

    // Simulate STT + LLM delay
    await new Promise(r => setTimeout(r, 800 + Math.random() * 600))

    // AI response
    setIsThinking(false)
    addMessage('assistant', exchange.assistant, Math.round(700 + Math.random() * 400))
    setOrbState('speaking')

    // Simulate TTS speaking time proportional to text length
    const speakMs = Math.min(exchange.assistant.length * 25, 5000)
    await new Promise(r => setTimeout(r, speakMs))
    setOrbState('idle')

    // Mock latency stats
    setLatencyStats({
      stt: Math.round(180 + Math.random() * 120),
      llm: Math.round(300 + Math.random() * 200),
      tts: Math.round(150 + Math.random() * 100),
      total: Math.round(680 + Math.random() * 320),
    })

    setDemoIndex(i => i + 1)
  }, [demoIndex, addMessage])

  const handleStartRecording = useCallback(async () => {
    if (isDemo) {
      await runDemoExchange()
      return
    }
    await startRecording()
    sendStartRecording()
    if (!sessionStartRef.current) sessionStartRef.current = new Date()
  }, [isDemo, runDemoExchange, startRecording, sendStartRecording])

  const handleStopRecording = useCallback(() => {
    if (isDemo) return
    stopRecording()
    sendStopRecording()
    setOrbState('thinking')
  }, [isDemo, stopRecording, sendStopRecording])

  const handleClearConversation = useCallback(() => {
    setMessages([])
    setLatencyStats({ stt: null, llm: null, tts: null, total: null })
    stopPlayer()
    setOrbState('idle')
    setIsThinking(false)
    sendClearHistory()
  }, [stopPlayer, sendClearHistory])

  const isConnected = wsStatus === 'connected'
  const connectionLabel = isDemo ? 'demo mode' : wsStatus

  return (
    <div className="min-h-screen flex flex-col pt-14">
      {/* Demo mode banner */}
      {isDemo && (
        <div className="flex items-center gap-2 px-4 py-2.5 bg-amber-500/10 border-b border-amber-500/20 text-amber-400 text-sm animate-fade-in">
          <AlertCircle size={14} />
          <span className="font-medium">Demo mode</span>
          <span className="text-amber-500/70">— Backend not connected. Using mock responses.</span>
          <div className="ml-auto flex items-center gap-1 text-xs text-amber-500/60">
            <Info size={11} />
            Start backend at localhost:8000 to enable real AI
          </div>
        </div>
      )}

      {/* Connecting banner */}
      {wsStatus === 'connecting' && !isDemo && (
        <div className="flex items-center gap-2 px-4 py-2.5 bg-blue-500/10 border-b border-blue-500/20 text-blue-400 text-sm">
          <div className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
          Connecting to voice backend...
        </div>
      )}

      {/* Main layout */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-[1fr_auto_1fr] gap-4 p-4 max-w-7xl mx-auto w-full">

        {/* Left: Transcript */}
        <div className="h-[calc(100vh-200px)] min-h-[400px]">
          <Transcript messages={messages} isThinking={isThinking} />
        </div>

        {/* Center: Orb + Controls */}
        <div className="flex flex-col items-center justify-start gap-6 w-full lg:w-[340px] py-4">
          <VoiceOrb state={orbState} audioLevel={audioLevel} />

          {/* Waveform */}
          <WaveformVisualizer
            audioLevel={audioLevel}
            isActive={isRecording || isPlaying}
            width={240}
            height={36}
          />

          <PushToTalkButton
            onStart={handleStartRecording}
            onStop={handleStopRecording}
            isRecording={isRecording}
            disabled={isThinking || (isPlaying && !isDemo)}
            autoMode={autoMode}
            onAutoModeToggle={() => setAutoMode(v => !v)}
          />
        </div>

        {/* Right: Stats */}
        <div className="h-[calc(100vh-200px)] min-h-[400px]">
          <StatusBar
            isConnected={isConnected}
            connectionStatus={connectionLabel}
            latencyStats={latencyStats}
            messageCount={messages.length}
            selectedVoice={voice}
            sessionStartTime={sessionStartRef.current}
          />
        </div>
      </div>

      {/* Bottom: Settings */}
      <div className="sticky bottom-0 px-4 pb-4 max-w-7xl mx-auto w-full">
        <SettingsPanel
          voice={voice}
          language={language}
          volume={volume}
          onVoiceChange={setVoice}
          onLanguageChange={setLanguage}
          onVolumeChange={setVolume}
          onClearConversation={handleClearConversation}
        />
      </div>
    </div>
  )
}
