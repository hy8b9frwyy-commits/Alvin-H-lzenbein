// Bessere Spracherkennung: Die Aufnahme geht an die Transkriptions-API von OpenAI.
// Der Schlüssel dafür liegt wie der Anthropic-Schlüssel nur lokal auf dem Gerät.

// gpt-transcribe ist das aktuelle Modell. whisper-1 und gpt-4o-transcribe schaltet OpenAI
// am 26.02.2027 ab; bis dahin dienen sie nur als Ausweichlösung.
const MODELS = ['gpt-transcribe', 'gpt-4o-transcribe', 'whisper-1'];

// Prüft den OpenAI-Code, ohne etwas zu kosten (Liste der Modelle abrufen)
export async function testOpenAI(key) {
  let res;
  try {
    res = await fetch('https://api.openai.com/v1/models', { headers: { Authorization: `Bearer ${key}` } });
  } catch {
    throw new Error('Keine Verbindung zu OpenAI. Bist du online?');
  }
  if (res.status === 401) throw new Error('Der Code ist ungültig.');
  if (!res.ok) throw new Error(`OpenAI antwortet mit Fehler ${res.status}.`);
}

export async function transcribe(key, blob, hint) {
  const ext = blob.type.includes('mp4') ? 'mp4' : blob.type.includes('ogg') ? 'ogg' : blob.type.includes('wav') ? 'wav' : 'webm';
  let lastError = 'Die Spracherkennung hat nicht geantwortet.';
  for (const model of MODELS) {
    const form = new FormData();
    form.append('file', blob, `antwort.${ext}`);
    form.append('model', model);
    // gpt-transcribe nimmt eine Liste möglicher Sprachen statt des einzelnen Feldes
    if (model === 'gpt-transcribe') form.append('languages[]', 'de');
    else form.append('language', 'de');
    if (hint) form.append('prompt', hint);
    let res;
    try {
      res = await fetch('https://api.openai.com/v1/audio/transcriptions', { method: 'POST', headers: { Authorization: `Bearer ${key}` }, body: form });
    } catch {
      throw new Error('Keine Verbindung zur Spracherkennung. Bist du online?');
    }
    if (res.ok) return ((await res.json()).text || '').trim();
    if (res.status === 401) throw new Error('Der OpenAI-Code ist ungültig. Bitte unter „Mehr → KI-Codes“ prüfen.');
    if (res.status === 429) throw new Error('Spracherkennung: zu viele Anfragen oder OpenAI-Guthaben aufgebraucht.');
    const body = await res.json().catch(() => null);
    lastError = `Spracherkennung fehlgeschlagen (${res.status}): ${body?.error?.message || 'unbekannter Fehler'}`;
    // Modell nicht verfügbar: nächstes versuchen, sonst abbrechen
    if (res.status !== 404 && !/model/i.test(body?.error?.message || '')) break;
  }
  throw new Error(lastError);
}
