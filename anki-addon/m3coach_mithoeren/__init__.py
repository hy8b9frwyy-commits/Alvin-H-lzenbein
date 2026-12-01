"""M3 Coach – Mithören

Meldet der Lern-App M3 Coach auf dem Handy, welche Anki-Karte gerade dran ist und
wann sie umgedreht wird. Das Handy hört zu und gibt nach dem Umdrehen ein kurzes
Feedback zur gesprochenen Antwort.

Das Add-on ändert nichts an Karten, Lernzeiten oder Einstellungen und nimmt nichts auf.
Menü: Extras → „M3 Coach: …“
"""
import threading

from aqt import mw
from aqt.qt import QAction, QInputDialog
from aqt.utils import showInfo, tooltip

from .relay import build_message, channel_ok, normalize_channel, publish

ADDON = __name__
_warned_limit = [False]


def _config():
    return mw.addonManager.getConfig(ADDON) or {}


def _save(cfg):
    mw.addonManager.writeConfig(ADDON, cfg)


def _channel():
    return normalize_channel(_config().get("kanal", ""))


def _on_main(fn):
    """Rückmeldungen aus dem Hintergrund-Thread im Hauptfenster anzeigen."""
    taskman = getattr(mw, "taskman", None)
    if taskman is not None:
        taskman.run_on_main(fn)


def _send(body, report=False):
    channel = _channel()

    def run():
        status = publish(channel, body)
        if report:
            if 200 <= status < 300:
                text = "M3 Coach: Test gesendet ✓ Am Handy sollte jetzt „Anki ist verbunden“ stehen."
            else:
                text = "M3 Coach: Senden hat nicht geklappt (Status %s). Ist Internet da?" % status
            _on_main(lambda: tooltip(text, period=5000))
        elif status == 429 and not _warned_limit[0]:
            _warned_limit[0] = True
            _on_main(lambda: tooltip("M3 Coach: Tageslimit fürs Mithören erreicht (ca. 125 Karten). Morgen geht es weiter.", period=6000))

    threading.Thread(target=run, daemon=True).start()


def _active():
    cfg = _config()
    return bool(cfg.get("aktiv", True)) and channel_ok(cfg.get("kanal", ""))


def _card_html(card):
    try:
        return card.question(), card.answer()
    except Exception:
        return "", ""


def on_question(card):
    if card is None or not _active():
        return
    question, answer = _card_html(card)
    _send(build_message("q", card.id, question, answer))


def on_answer(card):
    if card is None or not _active():
        return
    _send(build_message("a", card.id))


# ---------- Menü unter Extras ----------

def ask_code():
    current = _config().get("kanal", "")
    text, ok = QInputDialog.getText(
        mw, "M3 Coach – Mithören",
        "Code aus der App M3 Coach (Lernen → Mithören):",
        text=current,
    )
    if not ok:
        return
    code = normalize_channel(text)
    if not channel_ok(code):
        showInfo("Der Code sieht nicht richtig aus. Er beginnt mit „m3c-“ und steht in M3 Coach unter Lernen → Mithören.")
        return
    cfg = _config()
    cfg["kanal"] = code
    cfg["aktiv"] = True
    _save(cfg)
    toggle_action.setChecked(True)
    _send(build_message("test"), report=True)


def test_connection():
    if not channel_ok(_channel()):
        ask_code()
        return
    _send(build_message("test"), report=True)


def toggle(checked=False):
    cfg = _config()
    cfg["aktiv"] = bool(toggle_action.isChecked())
    _save(cfg)
    tooltip("M3 Coach: Mithören ist %s." % ("an" if cfg["aktiv"] else "aus"))


toggle_action = QAction("M3 Coach: Mithören an", mw)
toggle_action.setCheckable(True)
toggle_action.setChecked(bool(_config().get("aktiv", True)))
toggle_action.triggered.connect(toggle)

code_action = QAction("M3 Coach: Code eingeben …", mw)
code_action.triggered.connect(lambda checked=False: ask_code())

test_action = QAction("M3 Coach: Verbindung testen", mw)
test_action.triggered.connect(lambda checked=False: test_connection())

for _action in (toggle_action, code_action, test_action):
    mw.form.menuTools.addAction(_action)


# ---------- Anki-Ereignisse ----------

try:
    from aqt import gui_hooks  # ab Anki 2.1.20 (Ende 2019)
except ImportError:
    gui_hooks = None

if gui_hooks is not None:
    gui_hooks.reviewer_did_show_question.append(on_question)
    gui_hooks.reviewer_did_show_answer.append(on_answer)

    def _first_start():
        # Nach der Installation einmal nach dem Code fragen
        if not channel_ok(_channel()):
            ask_code()

    if hasattr(gui_hooks, "main_window_did_init"):
        gui_hooks.main_window_did_init.append(_first_start)
else:  # noch ältere Anki-Versionen
    from anki.hooks import addHook
    addHook("showQuestion", lambda: on_question(getattr(mw.reviewer, "card", None)))
    addHook("showAnswer", lambda: on_answer(getattr(mw.reviewer, "card", None)))
