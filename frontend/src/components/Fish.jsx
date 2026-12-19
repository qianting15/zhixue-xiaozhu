import React, { useEffect, useRef, useState } from 'react'
import { registerMascot, subscribeMascot } from '../live2d.js'
import { playClickSound } from '../sound.js'

/* 大肥鱼 · 鲸鱼娘虚拟形象：气泡 + 由 live2d.js 单例渲染器借入的 Live2D 画布 */
export default function Fish({ mood = 'idle', size = 180, say = '', className = '', onClick, priority = 1 }) {
  const hostRef = useRef(null)
  const slotRef = useRef(null)
  const [status, setStatus] = useState('loading')

  const W = Math.round(size * 1.15)
  const H = Math.round(size)

  useEffect(() => subscribeMascot(setStatus), [])

  useEffect(() => {
    if (!hostRef.current) return undefined
    const slot = registerMascot({ el: hostRef.current, W, H, priority, mood })
    slotRef.current = slot
    return () => {
      slot.unregister()
      slotRef.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [W, H, priority])

  useEffect(() => {
    if (slotRef.current) slotRef.current.setMood(mood)
  }, [mood])

  const talking = !!say || mood === 'thinking'
  useEffect(() => {
    slotRef.current?.setTalking(talking)
  }, [talking])

  function handleClick(e) {
    playClickSound()
    onClick?.(e)
  }

  return (
    <div
      className={`fish-wrap wg-wrap mood-${mood} ${className}`}
      style={{ width: W, height: H }}
      onClick={handleClick}
      title="鲸鱼娘大肥鱼"
    >
      {say ? <div className="fish-bubble" key={say}>{say}</div> : null}
      <div ref={hostRef} className="fish-live" />
      {status === 'loading' && <div className="fish-placeholder">鲸鱼娘加载中…</div>}
      {status === 'failed' && (
        <img className="fish-fallback-img" src="/mascot-fallback.png" alt="鲸鱼娘大肥鱼" draggable="false" />
      )}
    </div>
  )
}
