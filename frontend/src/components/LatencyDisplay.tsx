import React from 'react'
import type { LatencyStats } from '../types'

interface Props {
  stats: LatencyStats
}

function getLatencyColor(ms: number | null): string {
  if (ms === null) return 'text-zinc-600'
  if (ms < 500) return 'text-emerald-400'
  if (ms < 1000) return 'text-yellow-400'
  return 'text-red-400'
}

function getBarColor(ms: number | null): string {
  if (ms === null) return 'bg-zinc-700'
  if (ms < 500) return 'bg-emerald-500'
  if (ms < 1000) return 'bg-yellow-500'
  return 'bg-red-500'
}

function formatMs(ms: number | null): string {
  if (ms === null) return '—'
  return `${ms}ms`
}

function getBarWidth(ms: number | null, max = 2000): string {
  if (ms === null) return '0%'
  return `${Math.min((ms / max) * 100, 100)}%`
}

const LatencyRow: React.FC<{ label: string; ms: number | null }> = ({ label, ms }) => (
  <div className="flex flex-col gap-1">
    <div className="flex justify-between items-center">
      <span className="text-xs text-zinc-400">{label}</span>
      <span className={`text-xs font-mono font-medium ${getLatencyColor(ms)}`}>
        {formatMs(ms)}
      </span>
    </div>
    <div className="h-1 bg-zinc-800 rounded-full overflow-hidden">
      <div
        className={`h-full rounded-full transition-all duration-500 ${getBarColor(ms)}`}
        style={{ width: getBarWidth(ms) }}
      />
    </div>
  </div>
)

export const LatencyDisplay: React.FC<Props> = ({ stats }) => {
  return (
    <div className="flex flex-col gap-2.5">
      <LatencyRow label="STT (Speech→Text)" ms={stats.stt} />
      <LatencyRow label="LLM (AI thinking)" ms={stats.llm} />
      <LatencyRow label="TTS (Text→Speech)" ms={stats.tts} />
      <div className="border-t border-zinc-800 pt-2 mt-0.5">
        <div className="flex justify-between items-center">
          <span className="text-xs font-medium text-zinc-300">Total Latency</span>
          <span className={`text-sm font-mono font-bold ${getLatencyColor(stats.total)}`}>
            {formatMs(stats.total)}
          </span>
        </div>
      </div>
    </div>
  )
}
