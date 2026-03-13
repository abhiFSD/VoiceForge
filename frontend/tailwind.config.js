/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        background: '#09090b',
        surface: 'rgba(255,255,255,0.04)',
        border: 'rgba(255,255,255,0.08)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 3s linear infinite',
        'ping-slow': 'ping 2s cubic-bezier(0, 0, 0.2, 1) infinite',
        'float': 'float 6s ease-in-out infinite',
        'gradient-shift': 'gradientShift 8s ease infinite',
        'orb-idle': 'orbIdle 4s ease-in-out infinite',
        'orb-listening': 'orbListening 1.5s ease-in-out infinite',
        'orb-thinking': 'orbThinking 2s linear infinite',
        'orb-speaking': 'orbSpeaking 0.8s ease-in-out infinite',
        'ring-expand': 'ringExpand 2s ease-out infinite',
        'ring-expand-2': 'ringExpand 2s ease-out 0.5s infinite',
        'ring-expand-3': 'ringExpand 2s ease-out 1s infinite',
        'wave': 'wave 1.2s ease-in-out infinite',
        'wave-2': 'wave 1.2s ease-in-out 0.2s infinite',
        'wave-3': 'wave 1.2s ease-in-out 0.4s infinite',
        'wave-4': 'wave 1.2s ease-in-out 0.6s infinite',
        'wave-5': 'wave 1.2s ease-in-out 0.8s infinite',
        'dot-bounce': 'dotBounce 1.4s ease-in-out infinite',
        'dot-bounce-2': 'dotBounce 1.4s ease-in-out 0.2s infinite',
        'dot-bounce-3': 'dotBounce 1.4s ease-in-out 0.4s infinite',
        'slide-up': 'slideUp 0.4s ease-out',
        'fade-in': 'fadeIn 0.3s ease-out',
        'glow-pulse': 'glowPulse 2s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-20px)' },
        },
        gradientShift: {
          '0%, 100%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
        },
        orbIdle: {
          '0%, 100%': { boxShadow: '0 0 40px 10px rgba(99, 102, 241, 0.3), 0 0 80px 20px rgba(99, 102, 241, 0.15)' },
          '50%': { boxShadow: '0 0 60px 20px rgba(99, 102, 241, 0.5), 0 0 120px 40px rgba(99, 102, 241, 0.2)' },
        },
        orbListening: {
          '0%, 100%': { boxShadow: '0 0 50px 15px rgba(59, 130, 246, 0.6), 0 0 100px 30px rgba(59, 130, 246, 0.3)', transform: 'scale(1)' },
          '50%': { boxShadow: '0 0 80px 25px rgba(59, 130, 246, 0.9), 0 0 150px 50px rgba(59, 130, 246, 0.4)', transform: 'scale(1.05)' },
        },
        orbThinking: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
        orbSpeaking: {
          '0%, 100%': { boxShadow: '0 0 40px 10px rgba(16, 185, 129, 0.4), 0 0 80px 20px rgba(16, 185, 129, 0.2)', transform: 'scale(1)' },
          '50%': { boxShadow: '0 0 80px 25px rgba(16, 185, 129, 0.8), 0 0 150px 50px rgba(16, 185, 129, 0.4)', transform: 'scale(1.08)' },
        },
        ringExpand: {
          '0%': { transform: 'scale(1)', opacity: '0.8' },
          '100%': { transform: 'scale(2.5)', opacity: '0' },
        },
        wave: {
          '0%, 100%': { transform: 'scaleY(0.4)' },
          '50%': { transform: 'scaleY(1)' },
        },
        dotBounce: {
          '0%, 80%, 100%': { transform: 'scale(0.6)', opacity: '0.4' },
          '40%': { transform: 'scale(1)', opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(20px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        glowPulse: {
          '0%, 100%': { opacity: '0.6' },
          '50%': { opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
