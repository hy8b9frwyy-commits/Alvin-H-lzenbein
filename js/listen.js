// Mithören: Maggie lernt mit Anki am Laptop, das Handy liegt daneben und hört zu.
// Ein kleines Anki-Add-on (anki-addon/) meldet über ntfy.sh, welche Karte gerade dran ist
// ("q", mit Frage und Antwort) und wann sie umgedreht wird ("a"). Dazwischen nimmt das Handy auf.
// Die reinen Hilfsfunktionen oben sind DOM-frei und getestet (tests/listen.test.js).

export const RELAY = 'https://ntfy.sh/';
const ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'; // ohne leicht verwechselbare Zeichen (i, l, o, 0, 1)

/** Neuer geheimer Kanal, z. B. „m3c-k7rq-2mxa-p9tf“. Wer ihn kennt, kann mitlesen, deshalb zufällig. */
export function newChannel(random = (n) => crypto.getRandomValues(new Uint8Array(n))) {
  const bytes = random(12);
  const chars = [...bytes].map((b) => ALPHABET[b % ALPHABET.length]).join('');
  return `m3c-${chars.slice(0, 4)}-${chars.slice(4, 8)}-${chars.slice(8, 12)}`;
}

/** Liest ein Ereignis aus dem ntfy-Datenstrom. Gibt { t, id, q, a } zurück oder null. */
export function parseRelayEvent(data) {
  let outer;
  try { outer = JSON.parse(data); } catch { return null; }
  if (!outer || outer.event !== 'message' || typeof outer.message !== 'string') return null;
  let msg;
  try { msg = JSON.parse(outer.message); } catch { return null; }
  if (!msg || msg.v !== 1 || !['q', 'a', 'test'].includes(msg.t)) return null;
  if (msg.t === 'test') return { t: 'test' };
  const id = Number(msg.id);
  if (!Number.isFinite(id)) return null;
  if (msg.t === 'a') return { t: 'a', id };
  return { t: 'q', id, q: String(msg.q || ''), a: String(msg.a || '') };
}

/** Ab wann eine Aufnahme sich lohnt: sehr kurze oder winzige Aufnahmen sind kein Antwortversuch. */
export const worthChecking = (ms, bytes) => ms >= 1200 && bytes >= 3000;

// ---------- Browser-Teil ----------

/**
 * Hört auf den Kanal. Handler: onOpen, onError, onEvent(evt).
 * EventSource verbindet sich nach Abbrüchen von selbst neu.
 */
export function subscribe(channel, { onOpen, onError, onEvent }) {
  const es = new EventSource(`${RELAY}${encodeURIComponent(channel)}/sse`);
  es.onopen = () => onOpen?.();
  es.onerror = () => onError?.();
  es.onmessage = (e) => { const evt = parseRelayEvent(e.data); if (evt) onEvent(evt); };
  return { close: () => es.close() };
}

/** Mikrofon einmal für die ganze Sitzung öffnen (iPhone fragt nur beim ersten Mal). */
export async function openMic() {
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw new Error('Dieses Gerät kann im Browser nicht aufnehmen.');
  try {
    return await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch {
    throw new Error('Kein Zugriff auf das Mikrofon. Bitte in den iPhone-Einstellungen für Safari erlauben.');
  }
}

/** Startet eine Aufnahme auf dem offenen Mikrofon. stop() liefert { blob, ms }. */
export function startRecording(stream) {
  const recorder = new MediaRecorder(stream);
  const chunks = [];
  const started = Date.now();
  recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  const done = new Promise((resolve) => {
    recorder.onstop = () => resolve({ blob: new Blob(chunks, { type: recorder.mimeType || 'audio/mp4' }), ms: Date.now() - started });
  });
  recorder.start();
  return {
    stop: () => { if (recorder.state !== 'inactive') recorder.stop(); return done; },
    cancel: () => { recorder.ondataavailable = null; if (recorder.state !== 'inactive') recorder.stop(); },
  };
}

/** Kurzer Ton: hell und steigend = passt, mittel = teilweise, tief und fallend = fehlt einiges. */
export function beep(ctx, kind) {
  if (!ctx) return;
  const notes = { good: [784, 1047], mid: [659], bad: [440, 330], ready: [880] }[kind] || [660];
  const t0 = ctx.currentTime + 0.02;
  notes.forEach((freq, i) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.value = freq;
    const start = t0 + i * 0.14;
    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(0.35, start + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.18);
    osc.connect(gain).connect(ctx.destination);
    osc.start(start);
    osc.stop(start + 0.2);
  });
}

/** Hält den Bildschirm an, solange die Seite sichtbar ist. Gibt eine Funktion zum Freigeben zurück. */
export async function keepAwake() {
  let lock = null;
  const request = async () => {
    try { lock = await navigator.wakeLock?.request('screen'); } catch { lock = null; }
  };
  const onVisible = () => { if (document.visibilityState === 'visible') request(); };
  await request();
  document.addEventListener('visibilitychange', onVisible);
  return {
    supported: !!navigator.wakeLock,
    release: () => { document.removeEventListener('visibilitychange', onVisible); lock?.release?.().catch(() => {}); },
  };
}
