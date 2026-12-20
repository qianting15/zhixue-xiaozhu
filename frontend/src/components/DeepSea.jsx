import React from 'react'

/** 深海风背景装饰：光束、鱼群、水母、气泡、海床与海草（纯装饰，不接收鼠标事件） */
export default function DeepSea() {
  return (
    <svg className="deep-sea" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="dsWater" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#70d8ff" stopOpacity="0" />
          <stop offset="0.42" stopColor="#2296e8" stopOpacity="0.22" />
          <stop offset="0.78" stopColor="#0d5fbd" stopOpacity="0.38" />
          <stop offset="1" stopColor="#05275c" stopOpacity="0.56" />
        </linearGradient>
        <linearGradient id="dsRay" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffffff" stopOpacity="0.55" />
          <stop offset="1" stopColor="#bff3ff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="dsBed" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0a3f7e" />
          <stop offset="1" stopColor="#041d45" />
        </linearGradient>
        <radialGradient id="dsGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0" stopColor="#b9f3ff" stopOpacity="0.55" />
          <stop offset="1" stopColor="#b9f3ff" stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect width="1440" height="900" fill="url(#dsWater)" />

      {/* 自海面斜射入水的光束 */}
      <g className="ds-rays" fill="url(#dsRay)">
        <polygon points="60,0 170,0 560,900 250,900" opacity="0.26" />
        <polygon points="420,0 500,0 880,900 650,900" opacity="0.2" />
        <polygon points="830,0 930,0 1330,900 1010,900" opacity="0.24" />
        <polygon points="1180,0 1270,0 1600,900 1390,900" opacity="0.18" />
      </g>

      {/* 海面波光 */}
      <g className="ds-surface" fill="none" stroke="rgba(255,255,255,0.38)" strokeWidth="2">
        <path d="M0,58 C220,22 430,88 720,52 C1010,18 1240,84 1440,48" />
        <path d="M0,92 C260,58 480,116 760,84 C1040,52 1250,108 1440,76" opacity="0.5" />
      </g>

      {/* 远处光晕 */}
      <circle cx="1140" cy="300" r="260" fill="url(#dsGlow)" opacity="0.55" />
      <circle cx="210" cy="520" r="220" fill="url(#dsGlow)" opacity="0.35" />

      {/* 小丑鱼般的暖色小鱼 */}
      <g className="ds-fish f1">
        <g transform="translate(190 310)">
          <ellipse cx="0" cy="0" rx="22" ry="11" fill="rgba(255,170,120,0.7)" />
          <path d="M20,0 L36,-11 L36,11 Z" fill="rgba(255,150,110,0.7)" />
          <circle cx="-11" cy="-3" r="2" fill="#07305f" />
        </g>
      </g>
      <g className="ds-fish f2">
        <g transform="translate(840 470) scale(-1 1)">
          <ellipse cx="0" cy="0" rx="16" ry="8" fill="rgba(125,225,255,0.72)" />
          <path d="M14,0 L26,-8 L26,8 Z" fill="rgba(125,225,255,0.72)" />
          <circle cx="-8" cy="-2" r="1.6" fill="#07305f" />
        </g>
      </g>
      <g className="ds-fish f3">
        <g transform="translate(520 210)">
          <ellipse cx="0" cy="0" rx="13" ry="6" fill="rgba(255,170,215,0.7)" />
          <path d="M11,0 L21,-6 L21,6 Z" fill="rgba(255,170,215,0.7)" />
          <circle cx="-6" cy="-1.5" r="1.3" fill="#07305f" />
        </g>
      </g>

      {/* 水母 */}
      <g className="ds-jelly j1">
        <path d="M1040,286 a34 26 0 0 1 68 0 Z" fill="rgba(255,170,225,0.5)" />
        <path d="M1052,288 q-6 26 4 42 M1066,288 q5 24 0 46 M1082,288 q-4 28 5 44 M1096,288 q6 22 0 40"
          fill="none" stroke="rgba(255,190,235,0.55)" strokeWidth="2.4" strokeLinecap="round" />
      </g>
      <g className="ds-jelly j2">
        <path d="M276,392 a24 18 0 0 1 48 0 Z" fill="rgba(160,230,255,0.52)" />
        <path d="M286,394 q-4 18 3 30 M300,394 q4 18 0 32 M313,394 q-3 20 4 30"
          fill="none" stroke="rgba(170,235,255,0.55)" strokeWidth="2" strokeLinecap="round" />
      </g>

      {/* 上升的气泡 */}
      <g className="ds-bubbles" fill="rgba(255,255,255,0.42)">
        <circle className="ds-bub b1" cx="210" cy="700" r="5" />
        <circle className="ds-bub b2" cx="238" cy="740" r="3" />
        <circle className="ds-bub b3" cx="520" cy="640" r="4" />
        <circle className="ds-bub b4" cx="900" cy="690" r="5" />
        <circle className="ds-bub b5" cx="1220" cy="620" r="3.5" />
        <circle className="ds-bub b6" cx="1280" cy="700" r="5" />
        <circle className="ds-bub b7" cx="680" cy="760" r="3" />
        <circle className="ds-bub b8" cx="80" cy="600" r="4" />
      </g>

      {/* 海床、海草与珊瑚 */}
      <path className="ds-bed" d="M0,862 C180,820 360,846 560,832 C780,816 960,850 1160,830 C1290,818 1380,834 1440,822 L1440,900 L0,900 Z" fill="url(#dsBed)" opacity="0.62" />
      <g className="ds-kelp" fill="none" strokeLinecap="round">
        <path d="M70,866 C54,800 96,758 76,700" stroke="rgba(48,160,150,0.5)" strokeWidth="7" />
        <path d="M96,868 C110,802 74,756 100,704" stroke="rgba(64,190,160,0.42)" strokeWidth="5" />
        <path d="M1310,842 C1294,780 1330,736 1312,680" stroke="rgba(48,160,150,0.48)" strokeWidth="6" />
        <path d="M1340,846 C1354,786 1322,742 1346,694" stroke="rgba(64,190,160,0.4)" strokeWidth="5" />
        <path d="M560,836 C548,786 578,744 562,700" stroke="rgba(48,160,150,0.36)" strokeWidth="5" />
      </g>
      <g className="ds-coral">
        <path d="M1190,830 q-8 -38 -34 -52 M1190,830 q4 -44 26 -66 M1190,830 q-22 -22 -18 -60"
          fill="none" stroke="rgba(255,150,190,0.55)" strokeWidth="5" strokeLinecap="round" />
        <path d="M160,856 q10 -32 32 -44 M160,856 q-6 -34 -24 -52"
          fill="none" stroke="rgba(255,170,200,0.42)" strokeWidth="4.5" strokeLinecap="round" />
      </g>
      <g className="ds-stars" fill="rgba(255,214,150,0.75)">
        <path d="M340,852 l4,8 9,1 -7,6 2,9 -8,-4 -8,4 2,-9 -7,-6 9,-1 Z" />
        <path d="M990,846 l3,6 7,1 -5,5 2,7 -7,-3 -6,3 1,-7 -5,-5 7,-1 Z" />
      </g>
    </svg>
  )
}
