import { useCallback, useEffect, useRef, useState } from 'react'

interface UseAudioPlayerReturn {
  isPlaying: boolean
  enqueueChunk: (base64Audio: string) => void
  onComplete: () => void
  stop: () => void
}

export function useAudioPlayer(): UseAudioPlayerReturn {
  const [isPlaying, setIsPlaying] = useState(false)

  const queueRef = useRef<string[]>([])
  const currentAudioRef = useRef<HTMLAudioElement | null>(null)
  const isPlayingRef = useRef(false)
  const mountedRef = useRef(true)

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      stop()
    }
  }, [])

  const playNext = useCallback(() => {
    if (!mountedRef.current) return
    if (queueRef.current.length === 0) {
      setIsPlaying(false)
      isPlayingRef.current = false
      return
    }

    const chunk = queueRef.current.shift()!
    try {
      const audio = new Audio(`data:audio/mp3;base64,${chunk}`)
      currentAudioRef.current = audio

      audio.onplay = () => {
        if (mountedRef.current) {
          setIsPlaying(true)
          isPlayingRef.current = true
        }
      }

      audio.onended = () => {
        if (mountedRef.current) playNext()
      }

      audio.onerror = () => {
        if (mountedRef.current) playNext()
      }

      audio.play().catch(() => {
        if (mountedRef.current) playNext()
      })
    } catch {
      playNext()
    }
  }, [])

  const enqueueChunk = useCallback((base64Audio: string) => {
    queueRef.current.push(base64Audio)
    if (!isPlayingRef.current) {
      playNext()
    }
  }, [playNext])

  const onComplete = useCallback(() => {
    // Called when audio_complete received — drain remaining queue
    // Already handled by playNext chain
  }, [])

  const stop = useCallback(() => {
    queueRef.current = []
    if (currentAudioRef.current) {
      currentAudioRef.current.pause()
      currentAudioRef.current.src = ''
      currentAudioRef.current = null
    }
    setIsPlaying(false)
    isPlayingRef.current = false
  }, [])

  return { isPlaying, enqueueChunk, onComplete, stop }
}
