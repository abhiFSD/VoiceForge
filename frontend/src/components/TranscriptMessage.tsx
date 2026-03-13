import React from 'react'
import type { TranscriptMessage as TMsg } from '../types'

interface Props {
  message: TMsg
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

function formatLatency(ms: number): string {
  return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`
}

export const TranscriptMessage: React.FC<Props> = ({ message }) => {
  const isUser = message.role === 'user'

  return (
    <div
      className={`flex flex-col gap-1 animate-slide-up ${isUser ? 'items-end' : 'items-start'}`}
    >
      {/* Label */}
      <span className="text-xs text-zinc-500 px-1">
        {isUser ? 'You said' : 'AI'}
      </span>

      {/* Bubble */}
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2.5 ${
          isUser
            ? 'rounded-tr-sm bg-blue-600/20 border border-blue-500/30 text-blue-100'
            : 'rounded-tl-sm bg-zinc-800/60 border border-zinc-700/50 text-zinc-200'
        }`}
      >
        <p className="text-sm leading-relaxed">{message.text}</p>
      </div>

      {/* Meta row */}
      <div className="flex items-center gap-2 px-1">
        <span className="text-xs text-zinc-600">{formatTime(message.timestamp)}</span>
        {message.latencyMs != null && (
          <span className="text-xs text-zinc-600">
            · {formatLatency(message.latencyMs)}
          </span>
        )}
      </div>
    </div>
  )
}
