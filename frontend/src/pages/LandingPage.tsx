import React, { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Zap,
  Mic2,
  Layers,
  MessageCircle,
  Brain,
  Volume2,
  Globe,
  Shield,
  Code2,
} from 'lucide-react'

const FEATURES = [
  {
    icon: <MessageCircle size={22} className="text-indigo-400" />,
    title: 'Real-time Conversation',
    desc: 'Natural back-and-forth dialogue with streaming audio. No waiting, no delays — just fluid conversation.',
    glow: 'rgba(99, 102, 241, 0.15)',
    border: 'rgba(99, 102, 241, 0.2)',
  },
  {
    icon: <Volume2 size={22} className="text-violet-400" />,
    title: 'Multiple Voices',
    desc: 'Choose from 5 premium neural voices across English and Hindi. Each voice is expressive and natural.',
    glow: 'rgba(139, 92, 246, 0.15)',
    border: 'rgba(139, 92, 246, 0.2)',
  },
  {
    icon: <Zap size={22} className="text-emerald-400" />,
    title: 'Sub-second Latency',
    desc: 'Optimized streaming pipeline keeps end-to-end latency under 800ms. The fastest voice AI you\'ve used.',
    glow: 'rgba(16, 185, 129, 0.15)',
    border: 'rgba(16, 185, 129, 0.2)',
  },
]

const STEPS = [
  {
    num: '01',
    icon: <Mic2 size={20} />,
    label: 'Speak',
    desc: 'Hold the button and talk naturally. Your audio is captured and streamed in real-time.',
    color: 'text-blue-400',
    bg: 'bg-blue-500/10 border-blue-500/20',
  },
  {
    num: '02',
    icon: <Brain size={20} />,
    label: 'AI Thinks',
    desc: 'Speech is transcribed instantly, then GPT-4 generates a contextual, intelligent response.',
    color: 'text-violet-400',
    bg: 'bg-violet-500/10 border-violet-500/20',
  },
  {
    num: '03',
    icon: <Volume2 size={20} />,
    label: 'AI Responds',
    desc: 'The response is synthesized with your chosen voice and played back immediately.',
    color: 'text-emerald-400',
    bg: 'bg-emerald-500/10 border-emerald-500/20',
  },
]

const TECH_STACK = [
  { label: 'React 18', icon: '⚛️', desc: 'Frontend' },
  { label: 'FastAPI', icon: '⚡', desc: 'Backend' },
  { label: 'WebSockets', icon: '🔌', desc: 'Real-time' },
  { label: 'Azure Speech', icon: '🎙', desc: 'STT / TTS' },
  { label: 'GPT-4', icon: '🧠', desc: 'LLM' },
  { label: 'TypeScript', icon: '🔷', desc: 'Type-safe' },
]

export const LandingPage: React.FC = () => {
  const orbRef = useRef<HTMLDivElement>(null)

  // Subtle mouse parallax on hero orb
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!orbRef.current) return
      const { innerWidth, innerHeight } = window
      const x = (e.clientX / innerWidth - 0.5) * 20
      const y = (e.clientY / innerHeight - 0.5) * 20
      orbRef.current.style.transform = `translate(${x}px, ${y}px)`
    }
    window.addEventListener('mousemove', handleMouseMove)
    return () => window.removeEventListener('mousemove', handleMouseMove)
  }, [])

  return (
    <div className="min-h-screen flex flex-col">
      {/* Hero Section */}
      <section className="relative min-h-screen flex flex-col items-center justify-center overflow-hidden pt-20 pb-16">
        {/* Background grid */}
        <div
          className="absolute inset-0 opacity-[0.03]"
          style={{
            backgroundImage: `linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px),
                              linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)`,
            backgroundSize: '60px 60px',
          }}
        />

        {/* Gradient blobs */}
        <div
          className="absolute top-1/4 left-1/4 w-[600px] h-[600px] rounded-full pointer-events-none"
          style={{
            background: 'radial-gradient(circle, rgba(99, 102, 241, 0.08) 0%, transparent 70%)',
            filter: 'blur(40px)',
          }}
        />
        <div
          className="absolute bottom-1/4 right-1/4 w-[400px] h-[400px] rounded-full pointer-events-none"
          style={{
            background: 'radial-gradient(circle, rgba(139, 92, 246, 0.06) 0%, transparent 70%)',
            filter: 'blur(40px)',
          }}
        />

        {/* Floating orb visual */}
        <div ref={orbRef} className="mb-12 transition-transform duration-300 ease-out">
          <div className="relative flex items-center justify-center" style={{ width: 180, height: 180 }}>
            <div
              className="absolute rounded-full"
              style={{
                width: 180,
                height: 180,
                background: 'radial-gradient(circle, rgba(99, 102, 241, 0.2) 0%, transparent 70%)',
                filter: 'blur(20px)',
                animation: 'orbIdle 4s ease-in-out infinite',
              }}
            />
            <div
              className="w-28 h-28 rounded-full"
              style={{
                background: 'radial-gradient(circle at 35% 35%, #6366f1, #4f46e5, #312e81)',
                boxShadow: '0 0 60px 20px rgba(99, 102, 241, 0.3), 0 0 120px 40px rgba(99, 102, 241, 0.15), inset 0 1px 0 rgba(255,255,255,0.15)',
                animation: 'orbIdle 4s ease-in-out infinite',
              }}
            >
              {/* Shine */}
              <div
                className="absolute rounded-full"
                style={{
                  width: '40%', height: '30%', top: '14%', left: '18%',
                  background: 'radial-gradient(circle, rgba(255,255,255,0.3) 0%, transparent 70%)',
                  filter: 'blur(3px)',
                }}
              />
            </div>
          </div>
        </div>

        {/* Headline */}
        <div className="text-center px-4 max-w-3xl mx-auto relative z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full glass border border-zinc-700/50 text-xs text-zinc-400 mb-6">
            <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            Live · Real-time voice AI
          </div>

          <h1 className="text-5xl sm:text-6xl md:text-7xl font-black tracking-tight mb-6 leading-[1.05]">
            Talk to AI.{' '}
            <span className="gradient-text">Naturally.</span>
          </h1>

          <p className="text-lg sm:text-xl text-zinc-400 max-w-2xl mx-auto leading-relaxed mb-10">
            Real-time voice conversations powered by GPT-4, Azure Speech, and WebSocket streaming.
            Speak — get a response in under a second.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to="/conversation"
              className="
                group flex items-center gap-2.5 px-8 py-3.5 rounded-xl
                bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-base
                shadow-xl shadow-indigo-900/40 transition-all duration-200
                hover:shadow-indigo-800/50 hover:scale-105 active:scale-100
              "
            >
              <Mic2 size={18} />
              Start Talking
              <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
            </Link>

            <a
              href="#how-it-works"
              className="
                flex items-center gap-2 px-6 py-3.5 rounded-xl
                glass border border-zinc-700/60 text-zinc-300 font-medium text-base
                hover:border-zinc-600/80 hover:text-zinc-100 transition-all duration-200
              "
            >
              See how it works
            </a>
          </div>
        </div>

        {/* Scroll hint */}
        <div className="absolute bottom-8 flex flex-col items-center gap-2 animate-bounce opacity-40">
          <div className="w-0.5 h-8 bg-zinc-600 rounded-full" />
        </div>
      </section>

      {/* Features */}
      <section className="py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="text-center mb-14">
          <h2 className="text-3xl sm:text-4xl font-bold text-zinc-100 mb-3">
            Built for real conversation
          </h2>
          <p className="text-zinc-500 max-w-xl mx-auto">
            Every component is optimized for minimal latency and maximum naturalness.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {FEATURES.map((f, i) => (
            <div
              key={i}
              className="relative p-6 rounded-2xl overflow-hidden group transition-all duration-300 hover:-translate-y-1"
              style={{
                background: `radial-gradient(ellipse at top left, ${f.glow}, transparent 60%), rgba(255,255,255,0.03)`,
                border: `1px solid ${f.border}`,
              }}
            >
              <div className="w-11 h-11 rounded-xl bg-zinc-900/60 border border-zinc-800/60 flex items-center justify-center mb-4">
                {f.icon}
              </div>
              <h3 className="text-lg font-semibold text-zinc-100 mb-2">{f.title}</h3>
              <p className="text-sm text-zinc-400 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="text-center mb-14">
          <h2 className="text-3xl sm:text-4xl font-bold text-zinc-100 mb-3">
            How it works
          </h2>
          <p className="text-zinc-500 max-w-xl mx-auto">
            Three steps. Sub-second end-to-end. Powered by state-of-the-art AI.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
          {/* Connector line */}
          <div className="hidden md:block absolute top-12 left-1/3 right-1/3 h-px bg-gradient-to-r from-transparent via-zinc-700 to-transparent" />

          {STEPS.map((step, i) => (
            <div key={i} className="flex flex-col items-center text-center gap-4">
              <div className={`w-16 h-16 rounded-2xl flex items-center justify-center border ${step.bg} ${step.color}`}>
                {step.icon}
              </div>
              <div>
                <div className="text-xs font-mono text-zinc-600 mb-1">{step.num}</div>
                <h3 className={`text-xl font-bold mb-2 ${step.color}`}>{step.label}</h3>
                <p className="text-sm text-zinc-500 leading-relaxed max-w-xs mx-auto">{step.desc}</p>
              </div>
              {i < STEPS.length - 1 && (
                <ArrowRight size={20} className="text-zinc-700 md:hidden mt-2" />
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Tech Stack */}
      <section className="py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="text-center mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-zinc-100 mb-3">
            Powered by modern tech
          </h2>
          <p className="text-zinc-500 text-sm">
            Best-in-class tools chosen for performance and reliability.
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {TECH_STACK.map((t, i) => (
            <div
              key={i}
              className="glass rounded-xl p-4 flex flex-col items-center gap-2 hover:bg-white/[0.06] transition-all duration-200 cursor-default"
            >
              <span className="text-2xl">{t.icon}</span>
              <span className="text-xs font-semibold text-zinc-200">{t.label}</span>
              <span className="text-xs text-zinc-600">{t.desc}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Extra features */}
      <section className="py-24 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        <div className="glass rounded-3xl p-8 sm:p-12 relative overflow-hidden">
          <div
            className="absolute inset-0 opacity-30"
            style={{
              background: 'radial-gradient(ellipse at 20% 50%, rgba(99, 102, 241, 0.15) 0%, transparent 50%), radial-gradient(ellipse at 80% 50%, rgba(139, 92, 246, 0.1) 0%, transparent 50%)',
            }}
          />
          <div className="relative z-10 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
            <div>
              <h2 className="text-3xl sm:text-4xl font-bold text-zinc-100 mb-4">
                Ready to experience voice AI?
              </h2>
              <p className="text-zinc-400 text-base leading-relaxed mb-6">
                No setup required. Open the conversation page, grant microphone access, and start talking.
                Works in any modern browser.
              </p>
              <div className="flex flex-col sm:flex-row gap-3">
                <Link
                  to="/conversation"
                  className="flex items-center justify-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-white font-semibold transition-all duration-200 hover:scale-105 shadow-lg shadow-indigo-900/30"
                >
                  <Mic2 size={16} />
                  Launch App
                </Link>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[
                { icon: <Globe size={16} />, text: 'Multi-language support' },
                { icon: <Zap size={16} />, text: 'Sub-second responses' },
                { icon: <Layers size={16} />, text: 'Streaming pipeline' },
                { icon: <Shield size={16} />, text: 'Privacy first' },
                { icon: <Code2 size={16} />, text: 'Open architecture' },
                { icon: <MessageCircle size={16} />, text: 'Context-aware AI' },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-2 text-sm text-zinc-400">
                  <span className="text-indigo-400 flex-shrink-0">{item.icon}</span>
                  {item.text}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
