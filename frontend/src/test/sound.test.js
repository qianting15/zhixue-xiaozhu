import { beforeEach, describe, expect, it, vi } from 'vitest'

class FakeAudio {
  static instances = []
  constructor(src) {
    this.src = src
    this.volume = 1
    this.currentTime = 99
    this.plays = 0
    FakeAudio.instances.push(this)
  }
  play() {
    this.plays += 1
    return Promise.resolve()
  }
}

let sound

beforeEach(async () => {
  vi.resetModules()
  localStorage.clear()
  FakeAudio.instances = []
  vi.stubGlobal('Audio', FakeAudio)
  sound = await import('../sound.js')
})

describe('点击音效', () => {
  it('默认开启，播放内置 click-duck.wav，音量 0.5', () => {
    expect(sound.isClickSoundEnabled()).toBe(true)
    expect(sound.playClickSound(1000)).toBe(true)
    expect(FakeAudio.instances).toHaveLength(1)
    expect(FakeAudio.instances[0].src).toBe('/sounds/click-duck.wav')
    expect(FakeAudio.instances[0].volume).toBe(0.5)
    expect(FakeAudio.instances[0].currentTime).toBe(0)
    expect(FakeAudio.instances[0].plays).toBe(1)
  })

  it('100ms 内只响一次，复用同一个 Audio 实例', () => {
    expect(sound.playClickSound(1000)).toBe(true)
    expect(sound.playClickSound(1050)).toBe(false)
    expect(sound.playClickSound(1099)).toBe(false)
    expect(sound.playClickSound(1100)).toBe(true)
    expect(FakeAudio.instances).toHaveLength(1)
    expect(FakeAudio.instances[0].plays).toBe(2)
  })

  it('关闭后静音并写入 localStorage', () => {
    sound.setClickSoundEnabled(false)
    expect(sound.isClickSoundEnabled()).toBe(false)
    expect(localStorage.getItem('zhixue_click_sound')).toBe('off')
    expect(sound.playClickSound(5000)).toBe(false)
    expect(FakeAudio.instances).toHaveLength(0)
  })

  it('重新打开会播放一声试听', () => {
    sound.setClickSoundEnabled(false)
    sound.setClickSoundEnabled(true)
    expect(localStorage.getItem('zhixue_click_sound')).toBe('on')
    expect(FakeAudio.instances[0].plays).toBe(1)
  })

  it('记住上次关闭的选择', async () => {
    localStorage.setItem('zhixue_click_sound', 'off')
    vi.resetModules()
    const fresh = await import('../sound.js')
    expect(fresh.isClickSoundEnabled()).toBe(false)
    expect(fresh.playClickSound(1000)).toBe(false)
  })

  it('播放被浏览器拒绝时静默忽略', async () => {
    vi.stubGlobal('Audio', class extends FakeAudio {
      play() { return Promise.reject(new Error('NotAllowedError')) }
    })
    vi.resetModules()
    const fresh = await import('../sound.js')
    expect(() => fresh.playClickSound(1000)).not.toThrow()
    await Promise.resolve()
  })
})
