import React from 'react'
import { Mic2 } from 'lucide-react'

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-zinc-800/60 py-8 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <div className="w-6 h-6 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center">
            <Mic2 size={12} className="text-indigo-400" />
          </div>
          <span className="text-sm font-semibold text-zinc-400">
            Voice<span className="text-indigo-400">Forge</span>
          </span>
        </div>
        <p className="text-xs text-zinc-600">
          Built with React · FastAPI · Azure Speech · GPT-4
        </p>
        <p className="text-xs text-zinc-600">
          © {new Date().getFullYear()} VoiceForge
        </p>
      </div>
    </footer>
  )
}
