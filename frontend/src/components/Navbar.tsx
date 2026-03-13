import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Mic2, Github, ExternalLink } from 'lucide-react'

export const Navbar: React.FC = () => {
  const location = useLocation()
  const isConversation = location.pathname === '/conversation'

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 glass-dark border-b border-zinc-800/60">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center group-hover:bg-indigo-600/30 transition-all duration-200">
            <Mic2 size={16} className="text-indigo-400" />
          </div>
          <span className="font-bold text-zinc-100 tracking-tight">
            Voice<span className="text-indigo-400">Forge</span>
          </span>
        </Link>

        {/* Nav links */}
        <div className="hidden md:flex items-center gap-6">
          <Link
            to="/"
            className={`text-sm transition-colors duration-200 ${
              !isConversation ? 'text-zinc-200' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Home
          </Link>
          <Link
            to="/conversation"
            className={`text-sm transition-colors duration-200 ${
              isConversation ? 'text-zinc-200' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Conversation
          </Link>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-3">
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="text-zinc-500 hover:text-zinc-300 transition-colors duration-200"
          >
            <Github size={18} />
          </a>

          {!isConversation && (
            <Link
              to="/conversation"
              className="flex items-center gap-1.5 px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-sm font-medium transition-all duration-200 shadow-lg shadow-indigo-900/30"
            >
              Try it
              <ExternalLink size={13} />
            </Link>
          )}
        </div>
      </div>
    </nav>
  )
}
