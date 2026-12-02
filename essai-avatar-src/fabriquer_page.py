"""Fabrique la page d'essai (essai-avatar-src/index.html) à partir de la page en ligne (index.html).

La page en ligne n'est pas modifiée. On relance ce script puis `npm run build` après chaque nouvelle version.
"""
import pathlib, sys

ici = pathlib.Path(__file__).resolve().parent
src = (ici.parent / "index.html").read_text(encoding="utf-8")


def remplace(old, new, count=1):
    global src
    n = src.count(old)
    if n != count:
        sys.exit(f"Motif trouvé {n} fois au lieu de {count} : {old[:80]!r}")
    src = src.replace(old, new)


# 1. Titre et bandeau « version d'essai »
remplace("<title>Storytell – Racontez-moi</title>",
         "<title>Storytell – Essai visage réaliste</title>")
remplace("""<!--
  Prototype Storytell v1.4""", """<!--
  VERSION D'ESSAI « visage réaliste » (SpatialReal), fabriquée à partir de la v1.4 par essai-avatar-src/fabriquer_page.py.
  L'entretien et le livre de cette page sont gardés à part de la version en ligne (autres clés localStorage) ;
  les clés Claude et de voix sont partagées.
  Prototype Storytell v1.4""")
remplace("""  <h1>Racontez-moi votre vie</h1>""",
         """  <div class="essai">Version d'essai : visage réaliste (SpatialReal). <a href="../">Version habituelle</a></div>
  <h1>Racontez-moi votre vie</h1>""")

# 2. Entretien et livre séparés de la version en ligne
remplace('const KEY = "storytell-proto-v1";', 'const KEY = "storytell-essai-avatar-v1";')
remplace('const BKEY = "storytell-livre-v1";', 'const BKEY = "storytell-essai-avatar-livre-v1";')

# 3. Styles et zone du visage réaliste
remplace("""  .avatar.hidden{display:none}""", """  .avatar.hidden{display:none}
  .essai{background:#e7f0ff;color:#1d3b6b;border-radius:12px;padding:10px 14px;font-size:17px;margin-bottom:14px}
  .essai a{color:inherit}
  /* v1.4 : le visage réaliste remplit la scène, les boutons sont en surimpression en bas */
  #srBox{display:none;position:absolute;inset:0}
  #srBox.on{display:block}
  #srAvatar{width:100%;height:100%;overflow:hidden;position:relative}
  #srBox.on + .avatar{display:none}""")
remplace("""  <div class="avatar" id="avatar" aria-hidden="true">""",
         """  <div id="srBox" aria-hidden="true"><div id="srAvatar"></div></div>
  <div class="avatar" id="avatar" aria-hidden="true">""")

# 4. Réglages SpatialReal
remplace("""    <label style="display:block;font-size:19px;margin-top:10px"><input type="checkbox" id="avatarOn" checked> Afficher le visage animé</label>""",
         """    <label style="display:block;font-size:19px;margin-top:10px"><input type="checkbox" id="avatarOn" checked> Afficher le visage animé</label>
    <p style="font-size:19px;margin-bottom:4px"><b>Visage réaliste (essai SpatialReal)</b></p>
    <p style="font-size:18px;color:var(--soft);margin-top:0">Demande une voix ElevenLabs ou OpenAI. Dans le studio SpatialReal (app.spatialreal.ai) : « Apps » donne l'App ID et la clé API (« Create API Key »), ou un jeton temporaire de 24 h (bouton de détails de l'app, puis « Generate Temporary Token »). L'un ou l'autre suffit ; la bibliothèque d'avatars donne l'identifiant de l'avatar (icône copier sur la carte). Ces réglages restent dans ce navigateur.</p>
    <input id="srApp" class="small" style="width:100%" placeholder="App ID" autocomplete="off">
    <input id="srAv" class="small" style="width:100%;margin-top:10px" placeholder="Identifiant de l'avatar" autocomplete="off">
    <input id="srTok" type="password" class="small" style="width:100%;margin-top:10px" placeholder="Jeton temporaire (24 h) ou clé API" autocomplete="off">
    <label style="display:block;font-size:19px;margin-top:10px"><input type="checkbox" id="srOn"> Utiliser le visage réaliste</label>
    <div class="row"><button class="small" id="srSave">Enregistrer et essayer le visage</button></div>
    <p id="srStatus" style="font-size:18px;color:var(--soft)"></p>""")

# 5. Voix : passe par l'avatar réaliste quand il est actif
remplace("""async function speak(text){
  if (currentAudio){ currentAudio.pause(); currentAudio = null; avatarTalk(null); }
  if (vcfg.provider && vcfg.provider !== "browser" && vcfg.key){""",
         """/* ---------- Essai : visage réaliste SpatialReal ---------- */
const SRKEY = "storytell-essai-spatialreal-v1";
let srcfg = (() => { try { return JSON.parse(localStorage.getItem(SRKEY)) || {}; } catch(e){ return {}; } })();
function srWanted(){ return !!(srcfg.on && srcfg.appId && srcfg.avatarId && srcfg.token && vcfg.provider && vcfg.provider !== "browser" && vcfg.key); }
function srStatus(m){ const el = document.getElementById("srStatus"); if (el) el.textContent = m; }
function srShow(on){ document.getElementById("srBox").classList.toggle("on", !!on && vcfg.avatar !== false); }
let srStarting = null, srTokCache = null;
// Un jeton commence par « eyJ ». Sinon c'est la clé API : on demande un jeton de 24 h à SpatialReal.
// [HYPOTHÈSE] SpatialReal accepte cet appel depuis le navigateur (sa documentation le réserve à un serveur).
async function srCredential(){
  const v = srcfg.token || "";
  if (v.startsWith("eyJ")) return v;
  if (srTokCache && srTokCache.exp > Date.now() / 1000 + 600) return srTokCache.tok;
  const exp = Math.floor(Date.now() / 1000) + 23 * 3600;
  let r;
  try {
    r = await fetch("https://api.spatialreal.com/v1/auth/session-token", {
      method: "POST", headers: { "X-API-KEY": v, "Content-Type": "application/json" }, body: JSON.stringify({ expire_at: exp }) });
  } catch(e){ throw new Error("SpatialReal ne répond pas à la clé API depuis ce navigateur (il bloque peut-être cet usage) : utilisez un jeton temporaire"); }
  if (!r.ok) throw new Error("clé API refusée (" + r.status + ")");
  const j = await r.json();
  srTokCache = { tok: j.session_token, exp: j.expire_at || exp };
  return srTokCache.tok;
}
// Appelée dans un clic : le navigateur n'autorise le son qu'après un geste de la personne.
function srEnsure(){
  if (!srWanted() || !window.StorytellSR) return Promise.resolve(false);
  if (window.StorytellSR.live()) return Promise.resolve(true);
  if (srStarting) return srStarting;
  srStatus("Connexion du visage réaliste…"); srShow(true);
  srStarting = srCredential()
    .then(tok => window.StorytellSR.start({ appId: srcfg.appId, avatarId: srcfg.avatarId, token: tok }, document.getElementById("srAvatar")))
    .then(() => { srStatus("Visage réaliste connecté."); return true; })
    .catch(e => { console.warn(e); srShow(false); srStatus("Le visage réaliste ne répond pas (" + (e.code ? e.code + " : " + e.message : e.message) + "). Le visage dessiné prend le relais."); return false; })
    .finally(() => { srStarting = null; });
  return srStarting;
}
window.addEventListener("sr-error", e => {
  const err = e.detail || {};
  const why = err.reason === "credits_exhausted" ? "crédits SpatialReal épuisés"
    : err.reason === "session_timeout" ? "durée maximale de session atteinte, elle se reconnecte au prochain clic"
    : (err.code === "credential-expired" || err.code === "credential-invalid") ? "jeton expiré ou refusé : générez-en un nouveau dans le studio, ou collez la clé API"
    : (err.code || err.message);
  srStatus("Visage réaliste interrompu (" + why + ").");
});
async function fetchNaturalPCM(text){
  // Même voix que d'habitude, mais en son brut (PCM 16 bits, 24 kHz) envoyé au fur et à mesure.
  let r;
  if (vcfg.provider === "elevenlabs"){
    const id = vcfg.voiceId || vcfg.elDefault || DEFAULT_EL_VOICE;
    r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${encodeURIComponent(id)}/stream?output_format=pcm_24000`, {
      method: "POST",
      headers: { "xi-api-key": vcfg.key, "Content-Type": "application/json" },
      body: JSON.stringify({ text, model_id: "eleven_multilingual_v2", language_code: "fr",
        voice_settings: elSettings() })
    });
    if (r.status === 402) throw new Error("ElevenLabs : cette voix demande un abonnement payant. Choisissez une voix marquée « gratuite » dans la liste");
    if (!r.ok) throw new Error("ElevenLabs " + r.status + " " + (await r.text()).slice(0, 200));
  } else if (vcfg.provider === "openai"){
    r = await fetch("https://api.openai.com/v1/audio/speech", {
      method: "POST",
      headers: { "Authorization": "Bearer " + vcfg.key, "Content-Type": "application/json" },
      body: JSON.stringify({ model: "gpt-4o-mini-tts", voice: /^[a-z]+$/.test(vcfg.voiceId || "") ? vcfg.voiceId : DEFAULT_OAI_VOICE,
        input: text, instructions: oaiInstructions(), response_format: "pcm" })
    });
    if (!r.ok) throw new Error("OpenAI " + r.status + " " + (await r.text()).slice(0, 200));
  } else throw new Error("pas de service");
  return r.body;
}

async function speak(text){
  if (currentAudio){ currentAudio.pause(); currentAudio = null; avatarTalk(null); }
  if (window.StorytellSR) window.StorytellSR.interrupt();
  if (srWanted() && window.StorytellSR && window.StorytellSR.live()){
    try { srShow(true); return await window.StorytellSR.speakStream(await fetchNaturalPCM(text)); }
    catch(e){
      console.warn(e);
      srShow(false);
      srStatus("Le visage réaliste n'a pas pu parler (" + e.message + "). Le visage dessiné prend le relais.");
    }
  }
  if (vcfg.provider && vcfg.provider !== "browser" && vcfg.key){""")

remplace("""function stopSilently(){ if (currentAudio){ currentAudio.pause(); currentAudio = null; }""",
         """function stopSilently(){ if (window.StorytellSR) window.StorytellSR.interrupt(); if (currentAudio){ currentAudio.pause(); currentAudio = null; }""")

# 6. Connexion du visage au clic (le premier « Commencer », puis chaque appui si la session s'est arrêtée)
remplace("""$("main").onclick = () => {
  if (paused && st.started) return setPause(false);""",
         """$("main").onclick = async () => {
  if (srWanted() && !(window.StorytellSR && window.StorytellSR.live())) await srEnsure();
  if (paused && st.started) return setPause(false);""")
remplace("""$("repeat").onclick = () => { unlockAudio(); if (paused) setPause(false, true); stopSilently(); ask(""",
         """$("repeat").onclick = async () => { unlockAudio(); if (paused) setPause(false, true); stopSilently(); await srEnsure(); ask(""")
remplace("""$("vTest").onclick = () => { unlockAudio(); $("vSave").onclick(); speak(""",
         """$("vTest").onclick = async () => { unlockAudio(); $("vSave").onclick(); await srEnsure(); speak(""")

# 7. Réglages SpatialReal : lecture, enregistrement, essai
remplace("""$("avatarOn").checked = vcfg.avatar !== false;""",
         """$("srApp").value = srcfg.appId || ""; $("srAv").value = srcfg.avatarId || ""; $("srTok").value = srcfg.token || ""; $("srOn").checked = !!srcfg.on;
$("srSave").onclick = async () => {
  srcfg = { appId: $("srApp").value.trim(), avatarId: $("srAv").value.trim(), token: $("srTok").value.trim(), on: $("srOn").checked };
  try { localStorage.setItem(SRKEY, JSON.stringify(srcfg)); } catch(e){}
  srTokCache = null;
  if (window.StorytellSR) await window.StorytellSR.stop();
  if (!srcfg.on){ srShow(false); srStatus("Visage réaliste désactivé."); return; }
  if (!srWanted()){ srStatus("Remplissez les trois champs et choisissez une voix ElevenLabs ou OpenAI avec sa clé."); return; }
  unlockAudio();
  if (await srEnsure()) speak("Bonjour, je suis très heureuse de faire votre connaissance. Racontez-moi votre histoire, à votre rythme.");
};
window.addEventListener("sr-ready", () => srStatus(srWanted() ? "Le visage réaliste se connectera au premier appui sur le bouton." : ""));
if (window.StorytellSR) srStatus(srWanted() ? "Le visage réaliste se connectera au premier appui sur le bouton." : "");
$("avatarOn").checked = vcfg.avatar !== false;""")

# 8. Module SpatialReal (empaqueté par Vite)
remplace("""</script>
</body>""", """</script>
<script type="module" src="./avatar-sr.js"></script>
</body>""")

(ici / "index.html").write_text(src, encoding="utf-8")
print("Page d'essai fabriquée :", ici / "index.html")
