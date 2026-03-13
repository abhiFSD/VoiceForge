import React, { useEffect, useRef } from 'react'
import type { TranscriptMessage as TMsg } from '../types'
import { TranscriptMessage } from './TranscriptMessage'
import { MessageSquare } from 'lucide-react'

interface Props {
  messages: TMsg[]
  isThinking: boolean
}

export const Transcript: React.FC<Props> = ({ messages, isThinking }) => {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isThinking])

  return (
    <div className="glass rounded-2xl flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-zinc-800/60">
        <MessageSquare size={15} className="text-zinc-400" />
        <span className="text-sm font-medium text-zinc-300">Live Transcript</span>
        {messages.length > 0 && (
          <span className="ml-auto text-xs text-zinc-500">{messages.length} messages</span>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4">
        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center py-12">
            <div className="w-12 h-12 rounded-full bg-zinc-800/60 flex items-center justify-center">
              <MessageSquare size={20} className="text-zinc-600" />
            </div>
            <p className="text-zinc-500 text-sm">Conversation will appear here</p>
            <p className="text-zinc-600 text-xs">Press and hold the button to start talking</p>
          </div>
        ) : (
          messages.map(msg => (
            <TranscriptMessage key={msg.id} message={msg} />
          ))
        )}

        {/* Typing indicator */}
        {isThinking && (
          <div className="flex items-start gap-2 animate-fade-in">
            <div className="flex flex-col gap-1 items-start">
              <span className="text-xs text-zinc-500 px-1">AI</span>
              <div className="glass-dark rounded-2xl rounded-tl-sm px-4 py-3">
                <div className="flex gap-1.5 items-center h-4">
                  {[0, 1, 2].map(i => (
                    <div
                      key={i}
                      className="w-1.5 h-1.5 rounded-full bg-violet-400"
                      style={{
                        animation: `dotBounce 1.4s ease-in-out ${i * 0.2}s infinite`,
                      }}
                    />
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  )
}
