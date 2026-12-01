"""Baut die Installationsdatei für Anki: downloads/m3-coach-mithoeren.ankiaddon

Eine .ankiaddon-Datei ist ein Zip mit den Add-on-Dateien direkt im Wurzelverzeichnis.
Aufruf aus dem Projektordner: python anki-addon/build.py
"""
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "m3coach_mithoeren")
TARGET = os.path.join(HERE, "..", "downloads", "m3-coach-mithoeren.ankiaddon")
FILES = ["__init__.py", "relay.py", "config.json", "config.md", "manifest.json"]

os.makedirs(os.path.dirname(TARGET), exist_ok=True)
with zipfile.ZipFile(TARGET, "w", zipfile.ZIP_DEFLATED) as zf:
    for name in FILES:
        # Fester Zeitstempel, damit die Datei nur bei echten Änderungen anders aussieht
        info = zipfile.ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        with open(os.path.join(SOURCE, name), "rb") as fh:
            zf.writestr(info, fh.read())
print("gebaut:", os.path.normpath(TARGET))
