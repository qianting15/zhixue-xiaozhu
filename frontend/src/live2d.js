/*
 * 大肥鱼 · 鲸鱼娘 Live2D 单例渲染器
 * 全页只创建一个 PIXI 应用与一个 Live2D 模型；各大小的展示位（首页立绘 / 右下角悬浮）按优先级“借走”同一个画布，
 * 避免多个 WebGL 上下文重复加载同一模型导致的后绘制画布空白问题。
 *
 * 模型来源：B站@氵六青《DS鲸鱼娘》；角色形象：上善无形「溟月」→ ZipZipPipe 女仆鲸鱼娘
 * 经 Andersen216/dsh-whale-girl-live2d 采用（代码 MIT / 模型素材 CC BY-NC-SA 4.0，非商业使用）
 * 运行时：Live2D Cubism Core（Live2D Inc.）、PIXI.js 6.5.10（MIT）、pixi-live2d-display 0.4.0（MIT）
 */
const BASE = '/live2d'

/* 心情 → 表情（manifest.json 中的表情名）。同一时刻只叠加一个表情，避免参数冲突 */
const MOOD_EXPR = {
  idle: null,
  thinking: '问号',
  happy: '开心兴奋',
  encourage: '星星眼',
  oops: '流汗',
}
/* 仅使用不驱动脸部参数的动作（喷水），其它动作会覆盖表情参数 */
const MOOD_MOTION = { happy: 'splash' }

let runtime = null
let runtimePromise = null
let app = null
let model = null
let rig = null
let initPromise = null
let initError = null
let current = null
let status = 'loading'
const slots = []
const listeners = new Set()

function setStatus(next) {
  if (status === next) return
  status = next
  listeners.forEach((fn) => fn(status))
}

export function getMascotStatus() {
  return status
}

export function subscribeMascot(fn) {
  listeners.add(fn)
  fn(status)
  return () => listeners.delete(fn)
}

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script')
    s.src = src
    s.async = false
    s.onload = resolve
    s.onerror = () => reject(new Error(`加载失败：${src}`))
    document.head.appendChild(s)
  })
}

async function loadRuntime() {
  if (runtime) return runtime
  if (!runtimePromise) {
    runtimePromise = (async () => {
      if (!window.Live2DCubismCore) await loadScript(`${BASE}/vendor/live2dcubismcore.min.js`)
      if (!window.PIXI) await loadScript(`${BASE}/vendor/pixi.min.js`)
      if (!window.PIXI || !window.PIXI.live2d) await loadScript(`${BASE}/vendor/cubism4.min.js`)
      if (!window.Live2DCubismCore || !window.PIXI || !window.PIXI.live2d) {
        throw new Error('Live2D 运行时不可用')
      }
      const manifest = await fetch(`${BASE}/model/manifest.json`).then((r) => r.json())
      const { Live2DModel } = window.PIXI.live2d
      Live2DModel.registerTicker(window.PIXI.Ticker)
      runtime = { manifest, Live2DModel, PIXI: window.PIXI }
      return runtime
    })().catch((err) => {
      runtimePromise = null
      throw err
    })
  }
  return runtimePromise
}

/* 每帧在动作/眨眼/物理之后叠加当前表情参数（Cubism 表情全部为 Add 混合） */
function applyRig() {
  if (!rig) return
  /* 口型同步：说话时按音节节奏张合，待机时保持轻微呼吸幅度 */
  const t = performance.now() / 1000
  const wantMouth = rig.talking
    ? 0.18 + 0.62 * Math.pow(Math.abs(Math.sin(t * 9.5 + 0.4 * Math.sin(t * 2.3))), 0.7)
    : 0.04 + 0.04 * Math.sin(t * 1.6)
  rig.mouth += (wantMouth - rig.mouth) * (rig.talking ? 0.5 : 0.12)
  try { rig.core.addParameterValueById('ParamMouthOpenY', rig.mouth) } catch { /* 模型无此参数时忽略 */ }
  const names = new Set(rig.weights.keys())
  if (rig.target) names.add(rig.target)
  for (const name of names) {
    const target = name === rig.target ? 1 : 0
    let w = rig.weights.get(name) || 0
    w += (target - w) * 0.16
    if (target === 0 && w < 0.02) {
      rig.weights.delete(name)
      continue
    }
    rig.weights.set(name, w)
    const params = rig.manifest.expressions?.[name]?.params || []
    for (const p of params) {
      const v = p.value * w
      if (Math.abs(v) < 0.0005) continue
      try { rig.core.addParameterValueById(p.id, v) } catch { /* ignore */ }
    }
  }
}

function layout() {
  if (!app || !model || !rig || !current) return
  const { W, H } = current
  app.renderer.resize(W, H)
  app.view.style.width = `${W}px`
  app.view.style.height = `${H}px`
  /* Live2DModel 不支持 anchor：按缩放后的包围盒手动居中 */
  const scale = Math.max(W / rig.baseW, H / rig.baseH) * 1.02
  model.scale.set(scale)
  const lb = model.getLocalBounds()
  model.position.set(
    W / 2 - (lb.x + lb.width / 2) * scale,
    H / 2 - (lb.y + lb.height / 2) * scale,
  )
}

function syncMood() {
  if (!rig || !current) return
  rig.talking = !!current.talking
  const mood = current.mood || 'idle'
  const next = MOOD_EXPR[mood] || null
  rig.target = next
  if (next) rig.weights.set(next, rig.weights.get(next) || 0)
  if (mood !== rig.lastMood) {
    rig.lastMood = mood
    const motion = MOOD_MOTION[mood]
    if (motion) {
      try { rig.model.motion(motion, 0, 3) } catch { /* ignore */ }
    }
  }
}

function activateBest() {
  if (!app) return
  const sorted = [...slots].sort((a, b) => (b.priority || 0) - (a.priority || 0))
  const best = sorted[0] || null
  if (best === current) {
    layout()
    return
  }
  current = best
  if (!current) {
    if (app.view.parentNode) app.view.parentNode.removeChild(app.view)
    return
  }
  current.el.appendChild(app.view)
  layout()
  syncMood()
}

function ensureInit() {
  if (initPromise) return initPromise
  initPromise = (async () => {
    const { manifest, Live2DModel, PIXI } = await loadRuntime()
    app = new PIXI.Application({
      width: 10,
      height: 10,
      backgroundAlpha: 0,
      antialias: true,
      autoDensity: true,
      resolution: Math.min(window.devicePixelRatio || 1, 1.5),
      powerPreference: 'low-power',
    })
    app.ticker.maxFPS = 30
    app.view.style.display = 'block'
    app.view.style.pointerEvents = 'none'

    model = await Live2DModel.from(`${BASE}/model/c_0120.model3.json`, {
      autoInteract: false,
      autoUpdate: true,
    })

    /* 必须等贴图加载完成后再加入舞台：提前渲染未就绪的贴图会导致画面空白 */
    const textures = model.textures || []
    const deadline = performance.now() + 8000
    while (!textures.every((t) => t.baseTexture.valid) && performance.now() < deadline) {
      await new Promise((r) => setTimeout(r, 50))
    }

    app.stage.addChild(model)
    const im = model.internalModel
    rig = {
      manifest,
      core: im.coreModel,
      model,
      target: null,
      weights: new Map(),
      lastMood: 'idle',
      talking: false,
      mouth: 0,
      baseW: im.width || im.originalWidth || 1,
      baseH: im.height || im.originalHeight || 1,
    }
    im.on('beforeModelUpdate', applyRig)
    /* 从容的待机节奏：每隔约 24 秒偶尔吐个泡泡，不打断思考/说话状态 */
    setInterval(() => {
      if (!rig || !current || current.mood !== 'idle' || current.talking) return
      if (Math.random() < 0.65) {
        try { rig.model.motion('bubble', 0, 2) } catch { /* ignore */ }
      }
    }, 24000)
    document.addEventListener('visibilitychange', () => {
      if (!app) return
      if (document.hidden) app.ticker.stop()
      else app.ticker.start()
    })

    setStatus('ready')
    activateBest()
  })().catch((err) => {
    initError = err
    console.warn('[鲸鱼娘] Live2D 加载失败：', err)
    setStatus('failed')
  })
  return initPromise
}

/**
 * 注册一个展示位。priority 越大越优先获得画布（首页立绘 2 > 右下角悬浮 1）。
 * 返回 { setMood, unregister }。
 */
export function registerMascot({ el, W, H, priority = 1, mood = 'idle' }) {
  const slot = { el, W, H, priority, mood, talking: false }
  slots.push(slot)
  ensureInit()
  if (app && status === 'ready') activateBest()
  return {
    setMood(next) {
      slot.mood = next
      if (current === slot) syncMood()
    },
    setTalking(next) {
      slot.talking = !!next
      if (current === slot && rig) rig.talking = slot.talking
    },
    unregister() {
      const i = slots.indexOf(slot)
      if (i >= 0) slots.splice(i, 1)
      if (current === slot) {
        current = null
        if (app && app.view.parentNode) app.view.parentNode.removeChild(app.view)
        activateBest()
      }
    },
  }
}

export function mascotError() {
  return initError
}
