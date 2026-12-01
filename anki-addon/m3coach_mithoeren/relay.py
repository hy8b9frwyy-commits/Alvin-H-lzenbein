"""Nachrichten an das Handy: Kartentext aufbereiten und über ntfy.sh senden.

Bewusst ohne Anki-Abhängigkeiten, damit es sich ohne Anki testen lässt
(tests/test_relay.py). Läuft auch mit der Python-Version alter Anki-Versionen (ab 3.7).
"""
import html
import json
import re

RELAY_URL = "https://ntfy.sh/"
MAX_BYTES = 3800  # ntfy.sh nimmt bis 4096 Bytes pro Nachricht, alles darüber wäre ein Anhang
CHANNEL_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{7,63}$")

# Nur an gerade verbundene Handys zustellen, nichts auf dem Server speichern, nicht an Google weiterleiten
HEADERS = {"Cache": "no", "Firebase": "no", "Content-Type": "text/plain; charset=utf-8"}


def normalize_channel(text):
    """Code so, wie sie ihn eintippt: ohne Leerzeichen, klein geschrieben."""
    return re.sub(r"\s+", "", text or "").lower()


def channel_ok(channel):
    return bool(CHANNEL_RE.match(normalize_channel(channel)))


def plain(card_html):
    """Macht aus dem Karten-HTML lesbaren Text. Bilder werden zu [Bild], Töne fallen weg."""
    t = card_html or ""
    t = re.sub(r"(?is)<(style|script)\b.*?</\1\s*>", " ", t)
    t = re.sub(r"(?i)<img\b[^>]*>", " [Bild] ", t)
    t = re.sub(r"\[sound:[^\]]*\]", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(div|p|li|tr|h[1-6])\s*>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", "", t)
    t = html.unescape(t).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" ?\n ?", "\n", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


def answer_part(answer_html):
    """Anki zeigt auf der Rückseite Frage und Antwort; die Antwort steht nach <hr id=answer>."""
    m = re.search(r"(?i)<hr[^>]*\bid\s*=\s*['\"]?answer['\"]?[^>]*>", answer_html or "")
    return answer_html[m.end():] if m else (answer_html or "")


def _size(msg):
    return len(json.dumps(msg, ensure_ascii=False).encode("utf-8"))


def _shorten(text, keep):
    return text if len(text) <= keep else text[:keep].rstrip() + " …"


def build_message(kind, card_id=0, question_html="", answer_html=""):
    """Nachricht als JSON-Text.

    kind "q": neue Karte (mit Frage und Antwort, damit das Handy prüfen kann)
    kind "a": umgedreht
    kind "test": Verbindungstest aus dem Menü
    """
    msg = {"v": 1, "t": kind}
    if kind in ("q", "a"):
        msg["id"] = int(card_id)
    if kind == "q":
        msg["q"] = plain(question_html)
        msg["a"] = plain(answer_part(answer_html))
        # Lange Karten kürzen, bis die Nachricht passt (erst die Antwort, die Frage ist meist kurz)
        while _size(msg) > MAX_BYTES and len(msg["a"]) > 300:
            msg["a"] = _shorten(msg["a"], int(len(msg["a"]) * 0.8))
        while _size(msg) > MAX_BYTES and len(msg["q"]) > 200:
            msg["q"] = _shorten(msg["q"], int(len(msg["q"]) * 0.8))
    return json.dumps(msg, ensure_ascii=False)


def publish(channel, body, timeout=8):
    """Sendet eine Nachricht. Gibt den HTTP-Status zurück (0 = keine Verbindung)."""
    url = RELAY_URL + normalize_channel(channel)
    data = body.encode("utf-8")
    try:
        import requests  # in Anki enthalten und bringt eigene Zertifikate mit (wichtig auf alten Macs)
    except ImportError:
        requests = None
    try:
        if requests is not None:
            return requests.post(url, data=data, headers=HEADERS, timeout=timeout).status_code
        import urllib.error
        import urllib.request
        req = urllib.request.Request(url, data=data, headers=HEADERS, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return res.status
        except urllib.error.HTTPError as err:
            return err.code
    except Exception:
        return 0
