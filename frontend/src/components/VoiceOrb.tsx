import React from 'react'
import type { OrbState } from '../types'

interface VoiceOrbProps {
  state: OrbState
  audioLevel?: number
}

const stateConfig = {
  idle: {
    label: 'Ready',
    outerColor: 'rgba(99, 102, 241, 0.15)',
    coreGradient: 'radial-gradient(circle at 35% 35%, #4f46e5, #312e81, #1e1b4b)',
    ringColor: 'rgba(99, 102, 241, 0.4)',
    description: 'Click to start talking',
  },
  listening: {
    label: 'Listening...',
    outerColor: 'rgba(59, 130, 246, 0.2)',
    coreGradient: 'radial-gradient(circle at 35% 35%, #60a5fa, #2563eb, #1d4ed8)',
    ringColor: 'rgba(59, 130, 246, 0.5)',
    description: 'Speak now',
  },
  thinking: {
    label: 'Thinking...',
    outerColor: 'rgba(139, 92, 246, 0.2)',
    coreGradient: 'conic-gradient(from 0deg, #7c3aed, #4f46e5, #2563eb, #7c3aed)',
    ringColor: 'rgba(139, 92, 246, 0.4)',
    description: 'Processing your request',
  },
  speaking: {
    label: 'Speaking...',
    outerColor: 'rgba(16, 185, 129, 0.2)',
    coreGradient: 'radial-gradient(circle at 35% 35%, #34d399, #059669, #064e3b)',
    ringColor: 'rgba(16, 185, 129, 0.5)',
    description: 'AI is responding',
  },
}

export const VoiceOrb: React.FC<VoiceOrbProps> = ({ state, audioLevel = 0 }) => {
  const config = stateConfig[state]
  const dynamicScale = state === 'listening' ? 1 + audioLevel * 0.12 : 1

  return (
    <div className="flex flex-col items-center gap-6 select-none">
      {/* Outer atmosphere */}
      <div className="relative flex items-center justify-center" style={{ width: 280, height: 280 }}>

        {/* Outermost ambient glow */}
        <div
          className="absolute rounded-full transition-all duration-700"
          style={{
            width: 280,
            height: 280,
            background: `radial-gradient(circle, ${config.outerColor} 0%, transparent 70%)`,
            filter: 'blur(20px)',
            opacity: state === 'idle' ? 0.7 : 1,
          }}
        />

        {/* Expanding rings (listening state) */}
        {state === 'listening' && (
          <>
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: `1px solid ${config.ringColor}`,
                animation: 'ringExpand 2s ease-out infinite',
              }}
            />
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: `1px solid ${config.ringColor}`,
                animation: 'ringExpand 2s ease-out 0.6s infinite',
              }}
            />
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: `1px solid ${config.ringColor}`,
                animation: 'ringExpand 2s ease-out 1.2s infinite',
              }}
            />
          </>
        )}

        {/* Wave rings (speaking state) */}
        {state === 'speaking' && (
          <>
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: '1px solid rgba(16, 185, 129, 0.4)',
                animation: 'ringExpand 1.5s ease-out infinite',
              }}
            />
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: '1px solid rgba(16, 185, 129, 0.3)',
                animation: 'ringExpand 1.5s ease-out 0.4s infinite',
              }}
            />
            <div
              className="absolute rounded-full"
              style={{
                width: 170,
                height: 170,
                border: '1px solid rgba(16, 185, 129, 0.2)',
                animation: 'ringExpand 1.5s ease-out 0.8s infinite',
              }}
            />
          </>
        )}

        {/* Middle halo */}
        <div
          className="absolute rounded-full transition-all duration-700"
          style={{
            width: 190,
            height: 190,
            background: `radial-gradient(circle, ${config.outerColor} 0%, transparent 60%)`,
            filter: 'blur(10px)',
          }}
        />

        {/* Orb wrapper (handles thinking rotation) */}
        <div
          className="absolute"
          style={{
            width: 150,
            height: 150,
            animation: state === 'thinking' ? 'orbThinking 2s linear infinite' : undefined,
          }}
        >
          {/* Core orb */}
          <div
            className="w-full h-full rounded-full transition-all duration-500"
            style={{
              background: config.coreGradient,
              transform: `scale(${dynamicScale})`,
              boxShadow: state === 'idle'
                ? '0 0 40px 10px rgba(99, 102, 241, 0.3), 0 0 80px 20px rgba(99, 102, 241, 0.1), inset 0 1px 0 rgba(255,255,255,0.1)'
                : state === 'listening'
                ? '0 0 60px 20px rgba(59, 130, 246, 0.5), 0 0 120px 40px rgba(59, 130, 246, 0.2), inset 0 1px 0 rgba(255,255,255,0.15)'
                : state === 'thinking'
                ? '0 0 50px 15px rgba(139, 92, 246, 0.4), 0 0 100px 30px rgba(139, 92, 246, 0.2), inset 0 1px 0 rgba(255,255,255,0.1)'
                : '0 0 60px 20px rgba(16, 185, 129, 0.5), 0 0 120px 40px rgba(16, 185, 129, 0.2), inset 0 1px 0 rgba(255,255,255,0.15)',
              animation: state === 'idle'
                ? 'orbIdle 4s ease-in-out infinite'
                : state === 'listening'
                ? 'orbListening 1.5s ease-in-out infinite'
                : state === 'speaking'
                ? 'orbSpeaking 0.8s ease-in-out infinite'
                : undefined,
              transition: 'background 0.6s ease, box-shadow 0.6s ease',
            }}
          >
            {/* Inner shine */}
            <div
              className="absolute rounded-full"
              style={{
                width: '45%',
                height: '35%',
                top: '12%',
                left: '15%',
                background: 'radial-gradient(circle, rgba(255,255,255,0.25) 0%, transparent 70%)',
                filter: 'blur(4px)',
              }}
            />

            {/* Thinking dots overlay */}
            {state === 'thinking' && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="flex gap-1.5">
                  {[0, 1, 2].map(i => (
                    <div
                      key={i}
                      className="w-2 h-2 rounded-full bg-white"
                      style={{
                        animation: `dotBounce 1.4s ease-in-out ${i * 0.2}s infinite`,
                      }}
                    />
                  ))}
                </div>
              </div>
            )}

            {/* Sound waves overlay (speaking) */}
            {state === 'speaking' && (
              <div className="absolute inset-0 flex items-center justify-center gap-1">
                {[0, 1, 2, 3, 4].map(i => (
                  <div
                    key={i}
                    className="rounded-full bg-white/60"
                    style={{
                      width: 3,
                      height: 20 + Math.sin(i) * 10,
                      animation: `wave 1.2s ease-in-out ${i * 0.15}s infinite`,
                    }}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Status text */}
      <div className="text-center">
        <p
          className="text-lg font-semibold tracking-wide transition-all duration-300"
          style={{
            color: state === 'listening' ? '#60a5fa'
              : state === 'thinking' ? '#a78bfa'
              : state === 'speaking' ? '#34d399'
              : '#818cf8',
          }}
        >
          {config.label}
        </p>
        <p className="text-sm text-zinc-500 mt-1">{config.description}</p>
      </div>
    </div>
  )
}
