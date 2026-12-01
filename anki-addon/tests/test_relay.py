"""Tests für relay.py (ohne Anki). Ausführen: python -m unittest discover -s anki-addon/tests"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "m3coach_mithoeren"))
import relay  # noqa: E402


class PlainText(unittest.TestCase):
    def test_strips_tags_styles_and_sounds(self):
        html = "<style>.card{color:red}</style><div>Was ist die <b>Virchow</b>-Trias?</div>[sound:frage.mp3]"
        self.assertEqual(relay.plain(html), "Was ist die Virchow-Trias?")

    def test_images_become_marker(self):
        self.assertEqual(relay.plain('EKG: <img src="ekg.png">'), "EKG: [Bild]")

    def test_line_breaks_and_entities(self):
        self.assertEqual(relay.plain("Stase&nbsp;<br>Endothel&amp;Gerinnung"), "Stase\nEndothel&Gerinnung")

    def test_answer_part_after_hr(self):
        answer = "<div>Frage?</div>\n\n<hr id=answer>\n\n<div>Antwort</div>"
        self.assertEqual(relay.plain(relay.answer_part(answer)), "Antwort")
        self.assertEqual(relay.plain(relay.answer_part('<hr id="answer">Antwort')), "Antwort")

    def test_answer_without_hr_is_kept(self):
        self.assertEqual(relay.answer_part("<div>nur Antwort</div>"), "<div>nur Antwort</div>")


class Messages(unittest.TestCase):
    def test_question_message(self):
        msg = json.loads(relay.build_message("q", 123, "<div>Frage?</div>", "<div>Frage?</div><hr id=answer><div>Antwort</div>"))
        self.assertEqual(msg, {"v": 1, "t": "q", "id": 123, "q": "Frage?", "a": "Antwort"})

    def test_flip_and_test_messages(self):
        self.assertEqual(json.loads(relay.build_message("a", 123)), {"v": 1, "t": "a", "id": 123})
        self.assertEqual(json.loads(relay.build_message("test")), {"v": 1, "t": "test"})

    def test_long_cards_fit_into_one_message(self):
        long_answer = "<hr id=answer>" + "Ödem und Thrombose " * 600
        body = relay.build_message("q", 1, "Frage " * 50, long_answer)
        self.assertLessEqual(len(body.encode("utf-8")), relay.MAX_BYTES)
        msg = json.loads(body)
        self.assertTrue(msg["a"].endswith("…"))
        self.assertTrue(msg["q"].startswith("Frage"))


class Channel(unittest.TestCase):
    def test_normalize_and_validate(self):
        self.assertEqual(relay.normalize_channel(" M3C-K7RQ 2MXA-P9TF "), "m3c-k7rq2mxa-p9tf")
        self.assertTrue(relay.channel_ok("m3c-k7rq-2mxa-p9tf"))
        self.assertFalse(relay.channel_ok(""))
        self.assertFalse(relay.channel_ok("kurz"))
        self.assertFalse(relay.channel_ok("m3c/../etwas"))


if __name__ == "__main__":
    unittest.main()
