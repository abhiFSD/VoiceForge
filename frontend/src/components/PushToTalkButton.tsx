import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Mic, MicOff } from 'lucide-react'

interface Props {
  onStart: () => void
  onStop: () => void
  isRecording: boolean
  disabled?: boolean
  autoMode?: boolean
  onAutoModeToggle?: () => void
}

export const PushToTalkButton: React.FC<Props> = ({
  onStart,
  onStop,
  isRecording,
  disabled = false,
  autoMode = false,
  onAutoModeToggle,
}) => {
  const holdingRef = useRef(false)
  const [holding, setHolding] = useState(false)

  const handleStart = useCallback(() => {
    if (disabled || autoMode) return
    holdingRef.current = true
    setHolding(true)
    onStart()
  }, [disabled, autoMode, onStart])

  const handleStop = useCallback(() => {
    if (!holdingRef.current) return
    holdingRef.current = false
    setHolding(false)
    onStop()
  }, [onStop])

  // Keyboard support (spacebar)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.code === 'Space' && !e.repeat && !autoMode && !disabled) {
        e.preventDefault()
        if (!holdingRef.current) handleStart()
      }
    }
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.code === 'Space') {
        e.preventDefault()
        handleStop()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    window.addEventListener('keyup', onKeyUp)
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      window.removeEventListener('keyup', onKeyUp)
    }
  }, [handleStart, handleStop, autoMode, disabled])

  // Clean up on unmount
  useEffect(() => {
    return () => {
      holdingRef.current = false
    }
  }, [])

  const isActive = holding || (autoMode && isRecording)

  return (
    <div className="flex flex-col items-center gap-4">
      {/* Main PTT Button */}
      <button
        onMouseDown={handleStart}
        onMouseUp={handleStop}
        onMouseLeave={handleStop}
        onTouchStart={(e) => { e.preventDefault(); handleStart() }}
        onTouchEnd={(e) => { e.preventDefault(); handleStop() }}
        disabled={disabled || autoMode}
        className={`
          relative w-20 h-20 rounded-full flex items-center justify-center
          transition-all duration-200 select-none
          ${disabled ? 'opacity-30 cursor-not-allowed' : 'cursor-pointer active:scale-95'}
          ${isActive
            ? 'bg-blue-600 shadow-[0_0_0_8px_rgba(59,130,246,0.2),0_0_40px_rgba(59,130,246,0.4)] scale-105'
            : autoMode
            ? 'bg-zinc-700/80 cursor-not-allowed opacity-50'
            : 'bg-zinc-800 hover:bg-zinc-700 shadow-[0_0_0_1px_rgba(255,255,255,0.08)] hover:shadow-[0_0_0_1px_rgba(255,255,255,0.15),0_0_20px_rgba(99,102,241,0.2)]'
          }
        `}
      >
        {/* Pulse ring when active */}
        {isActive && (
          <div className="absolute inset-0 rounded-full bg-blue-500/20 animate-ping" />
        )}

        {/* Icon */}
        <div className={`relative z-10 transition-all duration-200 ${isActive ? 'scale-110' : ''}`}>
          {isActive ? (
            <Mic size={28} className="text-white" />
          ) : (
            <Mic size={28} className="text-zinc-400" />
          )}
        </div>
      </button>

      {/* Label */}
      <div className="text-center">
        {autoMode ? (
          <p className="text-xs text-zinc-500">Auto-detect active</p>
        ) : (
          <>
            <p className="text-xs font-medium text-zinc-400">
              {isActive ? 'Release to send' : 'Hold to speak'}
            </p>
            <p className="text-xs text-zinc-600 mt-0.5">or press Space</p>
          </>
        )}
      </div>

      {/* Auto-detect toggle */}
      {onAutoModeToggle && (
        <button
          onClick={onAutoModeToggle}
          className={`
            flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs transition-all duration-200
            ${autoMode
              ? 'bg-emerald-500/20 border border-emerald-500/40 text-emerald-400'
              : 'bg-zinc-800/60 border border-zinc-700/50 text-zinc-400 hover:border-zinc-600/60'
            }
          `}
        >
          {autoMode ? <Mic size={12} /> : <MicOff size={12} />}
          Auto-detect {autoMode ? 'ON' : 'OFF'}
        </button>
      )}
    </div>
  )
}
