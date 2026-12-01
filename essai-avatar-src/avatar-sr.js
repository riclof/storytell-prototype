// Essai Storytell : visage réaliste SpatialReal, animé par la voix naturelle (ElevenLabs ou OpenAI).
// Le SDK affiche l'avatar dans la page (rendu local) et joue lui-même le son : la page ne doit pas le rejouer.
import { SpatialReal, createUnlockedAudioContext } from '@spatialreal/web-sdk'

const RATE = 24000            // PCM16 mono 24 kHz, demandé à ElevenLabs (pcm_24000) ou OpenAI (pcm)
let sr = null, session = null, ctx = null, cfgKey = '', container = null
let endAt = 0                 // fin estimée de la parole en cours, sur l'horloge de ctx
let speakId = 0

function onState(e){ window.dispatchEvent(new CustomEvent('sr-state', { detail: e.current })) }
function onError(e){
  const err = e.error || e
  console.warn('[SpatialReal]', err.code, err.message, err.reason || '')
  window.dispatchEvent(new CustomEvent('sr-error', { detail: err }))
}

async function dispose(){
  const s = session; session = null
  if (s){ try { await s.dispose() } catch(e){} }
}

// À appeler dans un clic : débloque le son, prépare l'avatar puis ouvre la session (facturée à partir d'ici).
async function start(cfg, el){
  if (!ctx) ctx = createUnlockedAudioContext()
  if (ctx.state === 'suspended') { try { await ctx.resume() } catch(e){} }
  const key = [cfg.appId, cfg.avatarId, cfg.token].join('|')
  if (session && key === cfgKey && el === container){
    if (session.state === 'live') return
    if (session.state === 'idle'){ await session.start({ credential: cfg.token }); return }
  }
  await dispose()
  cfgKey = key; container = el
  sr = new SpatialReal({ appId: cfg.appId })
  session = await sr.createSession({
    avatarId: cfg.avatarId, credential: cfg.token, container: el,
    audioFormat: { codec: 'pcm16', sampleRate: RATE }, audioContext: ctx
  })
  session.on('state', onState)
  session.on('error', onError)
  await session.start()
}

function live(){ return !!session && session.state === 'live' }

// Joue un flux PCM16 (ReadableStream d'une réponse fetch) sur l'avatar.
// La promesse se termine quand la parole est finie (estimée d'après la durée du son envoyé).
async function speakStream(body){
  if (!live()) throw new Error('avatar non connecté')
  const id = ++speakId
  const reader = body.getReader()
  let carry = null, samples = 0
  const t0 = Math.max(ctx.currentTime, endAt)
  for (;;){
    const { done, value } = await reader.read()
    if (id !== speakId){ try { reader.cancel() } catch(e){} ; return }
    if (done) break
    let bytes = value
    if (carry){ const b = new Uint8Array(carry.length + bytes.length); b.set(carry); b.set(bytes, carry.length); bytes = b; carry = null }
    if (bytes.length % 2){ carry = bytes.slice(bytes.length - 1); bytes = bytes.slice(0, bytes.length - 1) }
    if (!bytes.length) continue
    samples += bytes.length / 2
    session.send(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), false)
  }
  session.send(new ArrayBuffer(0), true)
  // [HYPOTHÈSE] le SDK ne signale pas la fin de la parole : on l'estime (début + durée + marge pour le réseau).
  endAt = t0 + samples / RATE
  const margin = 0.9
  await new Promise(res => {
    const tick = () => {
      if (id !== speakId) return res()
      if (ctx.currentTime >= endAt + margin) return res()
      setTimeout(tick, 100)
    }
    tick()
  })
}

function interrupt(){
  speakId++
  endAt = 0
  if (live()){ try { session.interrupt() } catch(e){} }
}

async function stop(){ interrupt(); if (session){ try { await session.end() } catch(e){} } }

window.StorytellSR = { start, live, speakStream, interrupt, stop, dispose }
window.dispatchEvent(new Event('sr-ready'))
