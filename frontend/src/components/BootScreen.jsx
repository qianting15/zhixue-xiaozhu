import React from 'react'

/** 开机动画：仿游戏启动画面的大 Logo 开场（深海底色 + 光环 + 鲸鱼娘徽记 + 大字标） */
export default function BootScreen() {
  return (
    <div className="boot-screen" role="status" aria-label="鲸音学园正在启动">
      <div className="boot-stars" aria-hidden="true" />
      <div className="boot-ring" aria-hidden="true" />
      <div className="boot-core">
        <div className="boot-emblem">
          <img className="boot-mascot" src="/favicon.png" alt="" draggable="false" />
        </div>
        <div className="boot-word">鲸音学园</div>
        <div className="boot-sub">WHALE SOUND ACADEMY</div>
        <div className="boot-bar" aria-hidden="true"><span /></div>
        <div className="boot-tip">正在潜入深海学园…</div>
      </div>
    </div>
  )
}
