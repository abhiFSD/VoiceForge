import React, { useEffect, useRef } from 'react'

interface Props {
  audioLevel: number
  isActive: boolean
  width?: number
  height?: number
}

export const WaveformVisualizer: React.FC<Props> = ({
  audioLevel,
  isActive,
  width = 200,
  height = 40,
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animFrameRef = useRef<number | null>(null)
  const barsRef = useRef<number[]>(Array(30).fill(0))
  const timeRef = useRef(0)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const bars = barsRef.current
    const BAR_COUNT = 30
    const BAR_WIDTH = (width / BAR_COUNT) * 0.6
    const BAR_GAP = (width / BAR_COUNT) * 0.4

    const draw = () => {
      timeRef.current += 0.05
      ctx.clearRect(0, 0, width, height)

      for (let i = 0; i < BAR_COUNT; i++) {
        if (isActive) {
          const targetHeight = audioLevel > 0
            ? audioLevel * height * 0.9 * (0.5 + 0.5 * Math.abs(Math.sin(timeRef.current * 2 + i * 0.4)))
            : height * 0.15 * (0.5 + 0.5 * Math.abs(Math.sin(timeRef.current * 1.5 + i * 0.5)))
          bars[i] = bars[i] * 0.7 + targetHeight * 0.3
        } else {
          bars[i] = bars[i] * 0.9
          if (bars[i] < 0.5) bars[i] = 0
        }
      }

      const gradient = ctx.createLinearGradient(0, 0, width, 0)
      if (isActive) {
        gradient.addColorStop(0, 'rgba(99, 102, 241, 0.4)')
        gradient.addColorStop(0.5, 'rgba(59, 130, 246, 0.9)')
        gradient.addColorStop(1, 'rgba(99, 102, 241, 0.4)')
      } else {
        gradient.addColorStop(0, 'rgba(63, 63, 70, 0.3)')
        gradient.addColorStop(0.5, 'rgba(82, 82, 91, 0.5)')
        gradient.addColorStop(1, 'rgba(63, 63, 70, 0.3)')
      }

      ctx.fillStyle = gradient
      for (let i = 0; i < BAR_COUNT; i++) {
        const x = i * (BAR_WIDTH + BAR_GAP)
        const barH = Math.max(bars[i], 2)
        const y = (height - barH) / 2
        ctx.beginPath()
        ctx.roundRect(x, y, BAR_WIDTH, barH, 2)
        ctx.fill()
      }

      animFrameRef.current = requestAnimationFrame(draw)
    }

    draw()
    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    }
  }, [audioLevel, isActive, width, height])

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      className="opacity-80"
    />
  )
}
