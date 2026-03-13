import React, { useEffect, useState } from 'react'
import type { LatencyStats, Voice } from '../types'
import { LatencyDisplay } from './LatencyDisplay'
import { Activity, Clock, MessageSquare, Wifi, WifiOff } from 'lucide-react'

interface Props {
  isConnected: boolean
  connectionStatus: string
  latencyStats: LatencyStats
  messageCount: number
  selectedVoice: Voice
  sessionStartTime: Date | null
}

function formatDuration(start: Date | null): string {
  if (!start) return '00:00'
  const elapsed = Math.floor((Date.now() - start.getTime()) / 1000)
  const m = Math.floor(elapsed / 60)
  const s = elapsed % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

const VOICE_LABELS: Record<Voice, string> = {
  'en-US-GuyNeural': 'Guy',
  'en-US-AriaNeural': 'Aria',
  'en-GB-RyanNeural': 'Ryan',
  'hi-IN-MadhurNeural': 'Madhur',
  'hi-IN-SwaraNeural': 'Swara',
}

export const StatusBar: React.FC<Props> = ({
  isConnected,
  connectionStatus,
  latencyStats,
  messageCount,
  selectedVoice,
  sessionStartTime,
}) => {
  const [duration, setDuration] = useState('00:00')

  useEffect(() => {
    const id = setInterval(() => {
      setDuration(formatDuration(sessionStartTime))
    }, 1000)
    return () => clearInterval(id)
  }, [sessionStartTime])

  return (
    <div className="glass rounded-2xl flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-zinc-800/60">
        <Activity size={15} className="text-zinc-400" />
        <span className="text-sm font-medium text-zinc-300">Session Stats</span>
      </div>

      <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-5">
        {/* Connection */}
        <div className="flex flex-col gap-2">
          <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider">Connection</span>
          <div className="flex items-center gap-2.5">
            <div className={`relative flex items-center justify-center w-6 h-6 rounded-full ${
              isConnected ? 'bg-emerald-500/20' : 'bg-zinc-700/40'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                isConnected ? 'bg-emerald-400' : 'bg-zinc-500'
              }`} />
              {isConnected && (
                <div className="absolute inset-0 rounded-full bg-emerald-400/20 animate-ping" />
              )}
            </div>
            {isConnected ? (
              <Wifi size={14} className="text-emerald-400" />
            ) : (
              <WifiOff size={14} className="text-zinc-500" />
            )}
            <span className={`text-sm font-medium capitalize ${
              isConnected ? 'text-emerald-400' : 'text-zinc-500'
            }`}>
              {connectionStatus}
            </span>
          </div>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-zinc-900/60 rounded-xl p-3 border border-zinc-800/50">
            <div className="flex items-center gap-1.5 mb-1">
              <Clock size={11} className="text-zinc-500" />
              <span className="text-xs text-zinc-500">Duration</span>
            </div>
            <span className="text-lg font-mono font-semibold text-zinc-200">{duration}</span>
          </div>

          <div className="bg-zinc-900/60 rounded-xl p-3 border border-zinc-800/50">
            <div className="flex items-center gap-1.5 mb-1">
              <MessageSquare size={11} className="text-zinc-500" />
              <span className="text-xs text-zinc-500">Messages</span>
            </div>
            <span className="text-lg font-mono font-semibold text-zinc-200">{messageCount}</span>
          </div>
        </div>

        {/* Voice */}
        <div className="flex flex-col gap-2">
          <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider">Voice</span>
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-full bg-violet-500/20 flex items-center justify-center">
              <span className="text-xs">🎙</span>
            </div>
            <span className="text-sm text-zinc-300 font-medium">{VOICE_LABELS[selectedVoice]}</span>
            <span className="text-xs text-zinc-600 ml-auto font-mono">{selectedVoice.split('-').slice(0, 2).join('-')}</span>
          </div>
        </div>

        {/* Latency */}
        <div className="flex flex-col gap-2">
          <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider">Latency</span>
          <LatencyDisplay stats={latencyStats} />
        </div>

        {/* Legend */}
        <div className="flex items-center gap-3 text-xs text-zinc-600">
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>&lt;500ms</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-full bg-yellow-500" />
            <span>&lt;1s</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-full bg-red-500" />
            <span>&gt;1s</span>
          </div>
        </div>
      </div>
    </div>
  )
}
