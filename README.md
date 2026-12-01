# M3 Coach

Kleine Lern-App fürs M3 (mündlich-praktische Prüfung): fragt Anki-Karten ab, zeigt Tagesziel und Fortschritt und motiviert mit Serien, Erfolgen und persönlichen Nachrichten.

Reine Web-App ohne Server und ohne Build-Schritt. Alle Daten bleiben auf dem Gerät.

## Funktionen

- **Import aus Anki** als Stapelpaket (.apkg) inklusive Bildern, per Text-Export oder per Einfügen
- **Karteikarten**: nur die eigenen Anki-Karten; Antippen dreht die Karte um, danach bewerten (Knöpfe, Wischen rechts/links oder am Laptop Leertaste, Pfeile, 1–3)
- **Mündliche Prüfung**: Frage lesen, laut antworten, Musterantwort vergleichen, selbst bewerten
- **KI-Prüfer**: Antwort tippen oder diktieren, die KI bewertet anhand der Karte
- **Prüfungsgespräch**: Einstiegsfrage von einer Karte, dann Anschlussfragen, die auf den Antworten aufbauen, am Ende eine Note
- **Mithören**: Sie lernt mit Anki am Laptop und spricht laut; das Handy hört zu und gibt nach dem Umdrehen kurz Feedback (Ton, ✓/~/✗, was fehlte). Siehe unten.
- **Fälle**: Die KI stellt einen Patientenfall vor (AINS, Innere, Chirurgie) und führt mit Anschlussfragen durch Anamnese, Diagnostik und Therapie
- **Heute-Seite**: Countdown, Tagesziel, Serie, Fortschritt pro Stapel, Erfolge
- Schwierige Karten kommen häufiger wieder (Stufen mit 1, 3, 7, 14, 30 Tagen Abstand)

## Persönliche Nachrichten anpassen

Texte in [`nachrichten.js`](nachrichten.js) ändern. Zusätzliche Nachrichten gehen auch in der App unter „Mehr“.

## Online stellen (GitHub Pages)

1. Im Repository: **Settings → Pages → Deploy from a branch**, Branch auswählen, Ordner `/ (root)`.
2. Die angezeigte Adresse auf dem Handy öffnen.
3. iPhone: **Teilen → Zum Home-Bildschirm**. Android: **Menü → App installieren**.

Wichtig: Als installierte App bleiben die Daten zuverlässig erhalten. Trotzdem ab und zu unter „Mehr“ ein Backup ziehen.

## KI-Prüfer einrichten

1. Auf https://console.anthropic.com einen API-Schlüssel anlegen und Guthaben aufladen.
2. In der App unter **Mehr → KI-Prüfer** eintragen und „Schlüssel testen“ drücken.

Der Schlüssel liegt nur auf dem Gerät. Am besten in der Konsole ein Ausgabenlimit setzen.

Ist das Guthaben leer, meldet die App „Das KI-Guthaben ist aufgebraucht“. Dann in der Konsole Guthaben aufladen oder einen neuen Schlüssel anlegen und unter **Mehr → KI-Prüfer** eintragen; den alten muss man dafür nicht kennen.

Fürs Mithören braucht es zusätzlich einen OpenAI-Schlüssel (https://platform.openai.com → API keys), ebenfalls unter **Mehr → KI-Prüfer**.

## Lokal ausprobieren

```
python3 -m http.server 8000
```

Dann http://localhost:8000 öffnen. Unter „Karten“ gibt es Beispielkarten zum Testen.

## Mithören (Anki am Laptop)

So läuft es:

1. Das Anki-Add-on (`anki-addon/m3coach_mithoeren`) meldet bei jeder neuen Karte Frage und Antwort und beim Umdrehen ein kurzes Signal.
2. Die Nachrichten laufen über [ntfy.sh](https://ntfy.sh) in einem geheimen Kanal (Code `m3c-…`, wird in der App erzeugt). Die Nachrichten werden dort nicht gespeichert (`Cache: no`).
3. Das Handy nimmt zwischen „neue Karte“ und „umgedreht“ auf, lässt die Aufnahme von OpenAI (`gpt-transcribe`) in Text umwandeln und von Claude (Standard: Sonnet 5.5, änderbar unter „Mehr“) mit der Karte vergleichen.

Grenzen und Kosten:

- ntfy.sh erlaubt ohne Konto 250 Nachrichten pro Tag und Internetanschluss, also rund 125 Karten. Mehr geht mit einem ntfy-Abo oder einem anderen Relay.
- Pro Karte grob 0,3 Cent für Claude (Sonnet 5.5, niedriger Aufwand, Systemtext zwischengespeichert) plus etwa 0,2 Cent Spracherkennung (gpt-transcribe, 0,45 Cent pro Minute). Geschätzt; die echten Zahlen stehen in der Claude Console unter Usage.
- Am iPhone muss die App offen bleiben. Das Mikrofon läuft nur, solange die Seite sichtbar ist.

Add-on bauen (nach Änderungen am Add-on):

```
python anki-addon/build.py
```

Das schreibt `downloads/m3-coach-mithoeren.ankiaddon`; die App verlinkt diese Datei.

## Tests

```
node --test
python -m unittest discover -s anki-addon/tests
```

Prüft die Gestenerkennung der Karteikarten, das Auslesen der Mithör-Nachrichten und das Anki-Add-on (mit nachgebautem Anki). Keine Abhängigkeiten.

## Aufbau

- `index.html`, `css/style.css`: Oberfläche
- `js/app.js`: Ansichten und Lernlogik
- `js/anki.js`: Import (Pakete und Text)
- `js/flip.js`: Tippen und Wischen der Karteikarten
- `js/listen.js`: Mithören (Kanal, Aufnahme, Ton, Bildschirm wach halten)
- `js/ai.js`: Anbindung an die Claude-API
- `js/speech.js`: Spracherkennung über die OpenAI-API (`gpt-transcribe`; die älteren Modelle schaltet OpenAI am 26.02.2027 ab)
- `anki-addon/`: Anki-Add-on fürs Mithören mit Tests und Build-Skript, `downloads/`: fertige Add-on-Datei
- `vendor/`: gebündelte Bibliotheken (Anthropic-SDK, sql.js, fflate, fzstd)
