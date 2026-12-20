import React from 'react'

/** 结束动画：关闭原生窗口前播放的告别画面 */
export default function EndScreen() {
  return (
    <div className="end-screen" role="status" aria-label="鲸音学园正在关闭">
      <div className="end-stars" aria-hidden="true" />
      <div className="end-core">
        <img className="end-mascot" src="/mascot-fallback.png" alt="" draggable="false" />
        <div className="end-word">鲸音学园</div>
        <div className="end-tip">下课啦～大肥鱼在深海等你回来</div>
        <div className="end-sub">SEE YOU NEXT TIME</div>
      </div>
    </div>
  )
}
