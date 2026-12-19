/* 点击音效：单例 Audio，连点 100ms 节流，播放失败静默。
 * 音效文件与行为同 DSHpet（PC2005-cloud/dsh-pet，MIT）的 click-duck.wav。 */
const CLICK_SOUND_URL = '/sounds/click-duck.wav'
const CLICK_SOUND_VOLUME = 0.5
const CLICK_SOUND_THROTTLE_MS = 100
const SOUND_PREF = 'zhixue_click_sound'

let clickAudio = null
let lastClickSoundAt = 0
let clickSoundEnabled = true
try {
  if (typeof localStorage !== 'undefined' && localStorage.getItem(SOUND_PREF) === 'off') clickSoundEnabled = false
} catch { /* 隐私模式下拿不到 localStorage，按默认开启 */ }

export function isClickSoundEnabled() {
  return clickSoundEnabled
}

export function setClickSoundEnabled(enabled) {
  clickSoundEnabled = !!enabled
  try { localStorage.setItem(SOUND_PREF, clickSoundEnabled ? 'on' : 'off') } catch { /* ignore */ }
  if (clickSoundEnabled) playClickSound()
}

export function playClickSound(now = Date.now()) {
  if (!clickSoundEnabled) return false
  if (now - lastClickSoundAt < CLICK_SOUND_THROTTLE_MS) return false
  lastClickSoundAt = now
  try {
    if (typeof Audio === 'undefined') return false
    clickAudio ??= new Audio(CLICK_SOUND_URL)
    clickAudio.volume = CLICK_SOUND_VOLUME
    clickAudio.currentTime = 0
    const played = clickAudio.play()
    if (played && typeof played.catch === 'function') played.catch(() => {})
    return true
  } catch {
    return false
  }
}
