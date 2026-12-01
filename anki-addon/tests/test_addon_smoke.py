"""Lädt das Add-on mit einem nachgebauten Anki und prüft, ob es sich richtig einhängt.

Echtes Anki ist dafür nicht nötig. Ausführen: python -m unittest discover -s anki-addon/tests
"""
import importlib
import json
import os
import sys
import types
import unittest


class FakeSignal:
    def __init__(self):
        self.slots = []

    def connect(self, fn):
        self.slots.append(fn)


class FakeAction:
    def __init__(self, text, parent=None):
        self.text = text
        self.checked = False
        self.triggered = FakeSignal()

    def setCheckable(self, value):
        pass

    def setChecked(self, value):
        self.checked = bool(value)

    def isChecked(self):
        return self.checked


class FakeHook(list):
    pass


def install_fake_anki(config):
    calls = {"menu": [], "tooltips": [], "info": [], "saved": []}
    mw = types.SimpleNamespace(
        addonManager=types.SimpleNamespace(
            getConfig=lambda name: dict(config),
            writeConfig=lambda name, cfg: (calls["saved"].append(cfg), config.update(cfg)),
        ),
        form=types.SimpleNamespace(menuTools=types.SimpleNamespace(addAction=lambda a: calls["menu"].append(a.text))),
        taskman=types.SimpleNamespace(run_on_main=lambda fn: fn()),
    )
    aqt = types.ModuleType("aqt")
    aqt.mw = mw
    qt = types.ModuleType("aqt.qt")
    qt.QAction = FakeAction
    qt.QInputDialog = types.SimpleNamespace(getText=lambda *a, **k: ("M3C-TEST-CODE-1234", True))
    utils = types.ModuleType("aqt.utils")
    utils.showInfo = lambda text: calls["info"].append(text)
    utils.tooltip = lambda text, period=0: calls["tooltips"].append(text)
    hooks = types.ModuleType("aqt.gui_hooks")
    hooks.reviewer_did_show_question = FakeHook()
    hooks.reviewer_did_show_answer = FakeHook()
    hooks.main_window_did_init = FakeHook()
    aqt.gui_hooks = hooks
    sys.modules.update({"aqt": aqt, "aqt.qt": qt, "aqt.utils": utils, "aqt.gui_hooks": hooks})
    return hooks, calls


class FakeCard:
    id = 4711

    def question(self):
        return "<div>Was ist die Virchow-Trias?</div>"

    def answer(self):
        return "<div>Was ist die Virchow-Trias?</div><hr id=answer><div>Stase, Endothelschaden, Hyperkoagulabilität</div>"


class AddonSmoke(unittest.TestCase):
    def load(self, config):
        hooks, calls = install_fake_anki(config)
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
        for name in [m for m in sys.modules if m.startswith("m3coach_mithoeren")]:
            del sys.modules[name]
        addon = importlib.import_module("m3coach_mithoeren")
        sent = []
        addon.publish = lambda channel, body: sent.append((channel, json.loads(body))) or 200
        # Senden läuft im Hintergrund-Thread; im Test direkt ausführen
        addon.threading = types.SimpleNamespace(Thread=lambda target, daemon: types.SimpleNamespace(start=target))
        return addon, hooks, calls, sent

    def test_registers_hooks_and_menu(self):
        addon, hooks, calls, _ = self.load({"kanal": "m3c-abcd-efgh-jkmn", "aktiv": True})
        self.assertIn(addon.on_question, hooks.reviewer_did_show_question)
        self.assertIn(addon.on_answer, hooks.reviewer_did_show_answer)
        self.assertEqual(len(calls["menu"]), 3)

    def test_sends_question_then_flip(self):
        addon, hooks, _, sent = self.load({"kanal": "m3c-abcd-efgh-jkmn", "aktiv": True})
        hooks.reviewer_did_show_question[0](FakeCard())
        hooks.reviewer_did_show_answer[0](FakeCard())
        self.assertEqual(sent[0], ("m3c-abcd-efgh-jkmn", {"v": 1, "t": "q", "id": 4711, "q": "Was ist die Virchow-Trias?", "a": "Stase, Endothelschaden, Hyperkoagulabilität"}))
        self.assertEqual(sent[1], ("m3c-abcd-efgh-jkmn", {"v": 1, "t": "a", "id": 4711}))

    def test_silent_when_off_or_without_code(self):
        addon, hooks, _, sent = self.load({"kanal": "m3c-abcd-efgh-jkmn", "aktiv": False})
        hooks.reviewer_did_show_question[0](FakeCard())
        addon2, hooks2, _, sent2 = self.load({"kanal": "", "aktiv": True})
        hooks2.reviewer_did_show_question[0](FakeCard())
        self.assertEqual(sent, [])
        self.assertEqual(sent2, [])

    def test_code_dialog_saves_normalized_code_and_sends_test(self):
        config = {"kanal": "", "aktiv": True}
        addon, hooks, calls, sent = self.load(config)
        hooks.main_window_did_init[0]()  # erster Start ohne Code fragt nach
        self.assertEqual(config["kanal"], "m3c-test-code-1234")
        self.assertEqual(sent[-1][1], {"v": 1, "t": "test"})
        self.assertTrue(any("Test gesendet" in t for t in calls["tooltips"]))


if __name__ == "__main__":
    unittest.main()
