import React from 'react'
import type { Voice, Language } from '../types'
import { VOICE_OPTIONS } from '../types'
import { Settings, Trash2, Volume2 } from 'lucide-react'

interface Props {
  voice: Voice
  language: Language
  volume: number
  onVoiceChange: (v: Voice) => void
  onLanguageChange: (l: Language) => void
  onVolumeChange: (v: number) => void
  onClearConversation: () => void
}

export const SettingsPanel: React.FC<Props> = ({
  voice,
  language,
  volume,
  onVoiceChange,
  onLanguageChange,
  onVolumeChange,
  onClearConversation,
}) => {
  const filteredVoices = VOICE_OPTIONS.filter(v => v.lang === language)

  return (
    <div className="glass-dark rounded-2xl px-4 py-3 flex items-center gap-4 flex-wrap">
      {/* Label */}
      <div className="flex items-center gap-1.5 text-zinc-500">
        <Settings size={13} />
        <span className="text-xs font-medium uppercase tracking-wider">Settings</span>
      </div>

      <div className="h-4 w-px bg-zinc-800 hidden sm:block" />

      {/* Language toggle */}
      <div className="flex items-center gap-1 bg-zinc-900/60 rounded-lg p-0.5">
        {(['EN', 'HI'] as Language[]).map(lang => (
          <button
            key={lang}
            onClick={() => {
              onLanguageChange(lang)
              // Auto-switch voice to first available for this language
              const firstVoice = VOICE_OPTIONS.find(v => v.lang === lang)
              if (firstVoice && !VOICE_OPTIONS.find(v => v.value === voice && v.lang === lang)) {
                onVoiceChange(firstVoice.value)
              }
            }}
            className={`
              px-3 py-1 rounded-md text-xs font-semibold transition-all duration-200
              ${language === lang
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-zinc-500 hover:text-zinc-300'
              }
            `}
          >
            {lang}
          </button>
        ))}
      </div>

      {/* Voice selector */}
      <select
        value={voice}
        onChange={e => onVoiceChange(e.target.value as Voice)}
        className="bg-zinc-900/60 border border-zinc-800/60 text-zinc-300 text-xs rounded-lg px-3 py-1.5 outline-none focus:border-indigo-500/60 transition-all duration-200 cursor-pointer"
      >
        {filteredVoices.map(v => (
          <option key={v.value} value={v.value}>{v.label}</option>
        ))}
      </select>

      <div className="h-4 w-px bg-zinc-800 hidden sm:block" />

      {/* Volume */}
      <div className="flex items-center gap-2">
        <Volume2 size={14} className="text-zinc-500" />
        <input
          type="range"
          min={0}
          max={1}
          step={0.01}
          value={volume}
          onChange={e => onVolumeChange(parseFloat(e.target.value))}
          className="w-20 h-1 accent-indigo-500 cursor-pointer"
        />
        <span className="text-xs text-zinc-500 w-8 font-mono">
          {Math.round(volume * 100)}%
        </span>
      </div>

      <div className="ml-auto" />

      {/* Clear */}
      <button
        onClick={onClearConversation}
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs text-zinc-500 hover:text-red-400 hover:bg-red-500/10 border border-transparent hover:border-red-500/20 transition-all duration-200"
      >
        <Trash2 size={12} />
        Clear
      </button>
    </div>
  )
}
