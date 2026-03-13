import { useCallback, useEffect, useRef, useState } from 'react'

interface UseAudioRecorderOptions {
  onAudioChunk?: (base64: string) => void
  onAudioLevel?: (level: number) => void
}

interface UseAudioRecorderReturn {
  isRecording: boolean
  hasPermission: boolean | null
  audioLevel: number
  startRecording: () => Promise<void>
  stopRecording: () => void
  requestPermission: () => Promise<boolean>
}

export function useAudioRecorder(options: UseAudioRecorderOptions): UseAudioRecorderReturn {
  const { onAudioChunk, onAudioLevel } = options

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const animFrameRef = useRef<number | null>(null)
  const mountedRef = useRef(true)

  const [isRecording, setIsRecording] = useState(false)
  const [hasPermission, setHasPermission] = useState<boolean | null>(null)
  const [audioLevel, setAudioLevel] = useState(0)

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      stopAnalyser()
      stopRecording()
    }
  }, [])

  const stopAnalyser = useCallback(() => {
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current)
      animFrameRef.current = null
    }
  }, [])

  const startAnalyser = useCallback((stream: MediaStream) => {
    try {
      const ctx = new AudioContext()
      audioContextRef.current = ctx
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      analyser.smoothingTimeConstant = 0.8
      source.connect(analyser)
      analyserRef.current = analyser

      const dataArray = new Uint8Array(analyser.frequencyBinCount)

      const tick = () => {
        if (!mountedRef.current || !analyserRef.current) return
        analyserRef.current.getByteFrequencyData(dataArray)
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length
        const level = Math.min(avg / 128, 1)
        setAudioLevel(level)
        onAudioLevel?.(level)
        animFrameRef.current = requestAnimationFrame(tick)
      }
      tick()
    } catch {
      // Web Audio API not available or failed
    }
  }, [onAudioLevel])

  const requestPermission = useCallback(async (): Promise<boolean> => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      stream.getTracks().forEach(t => t.stop())
      setHasPermission(true)
      return true
    } catch {
      setHasPermission(false)
      return false
    }
  }, [])

  const startRecording = useCallback(async () => {
    if (isRecording) return

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
        }
      })
      streamRef.current = stream
      setHasPermission(true)

      // Determine best codec
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : MediaRecorder.isTypeSupported('audio/webm')
        ? 'audio/webm'
        : 'audio/ogg;codecs=opus'

      const recorder = new MediaRecorder(stream, { mimeType })
      mediaRecorderRef.current = recorder

      recorder.ondataavailable = async (e) => {
        if (e.data.size === 0) return
        const buffer = await e.data.arrayBuffer()
        const bytes = new Uint8Array(buffer)
        let binary = ''
        bytes.forEach(b => (binary += String.fromCharCode(b)))
        const base64 = btoa(binary)
        onAudioChunk?.(base64)
      }

      recorder.onstart = () => {
        if (mountedRef.current) setIsRecording(true)
      }

      recorder.onstop = () => {
        if (mountedRef.current) setIsRecording(false)
        stopAnalyser()
        setAudioLevel(0)
        stream.getTracks().forEach(t => t.stop())
      }

      recorder.start(250) // 250ms chunks
      startAnalyser(stream)
    } catch {
      setHasPermission(false)
      setIsRecording(false)
    }
  }, [isRecording, onAudioChunk, startAnalyser, stopAnalyser])

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current?.state !== 'inactive') {
      mediaRecorderRef.current?.stop()
    }
    streamRef.current?.getTracks().forEach(t => t.stop())
    stopAnalyser()
    if (audioContextRef.current?.state !== 'closed') {
      audioContextRef.current?.close()
    }
    setIsRecording(false)
    setAudioLevel(0)
  }, [stopAnalyser])

  return {
    isRecording,
    hasPermission,
    audioLevel,
    startRecording,
    stopRecording,
    requestPermission,
  }
}
