# Dreamer

Prozedurale Musikvideos aus einem Szenenplan. Die Bilder entstehen aus mathematischen Funktionen, die Musik aus Synthesizern und Rauschen. Alle Berechnungen laufen lokal auf der CPU.

![Tunnel, Polarlicht und Orbit](preview.jpg)

## Start

Python 3.10–3.13 und FFmpeg mit libx264, AAC und ffprobe im PATH vorausgesetzt. Unter Windows gibt es FFmpeg über Chocolatey, unter macOS über Homebrew und unter Ubuntu über apt. Im entpackten Projektordner ausführen:

```sh
python -m pip install -r requirements.txt
python dreamer.py --prompt "12 Sekunden Neon Tunnel Polarlicht Orbit 120 BPM" --output demo.mp4
```

Je nach Installation heißt Python unter Linux und macOS python3 und unter Windows py. Bestehende Videos bleiben erhalten. Für weitere Exporte jeweils einen neuen Dateinamen wählen.

## Mit einem KI-Agenten

Öffne das Repository in einem Coding-Agenten mit lokalem Terminalzugriff. Beispielauftrag:

> Lies AGENTS.md. Erstelle 24 Sekunden in Eisfarben mit 100 BPM. Beginne mit einem Planeten, fahre zweimal durch den Tunnel und ende mit einem Polarlicht. Speichere den Plan und rendere eis.mp4 in Full HD.

Der Agent übernimmt die Sprachinterpretation. Die eigenständige Option --prompt erkennt lediglich Stichwörter wie Tunnel, Polarlicht/Aurora, Orbit/Planet, Feuer/Gold, Eis/Cyan, ganzzahlige Sekunden und BPM. Ohne Treffer laufen alle drei Effekte in Neon. Der Prompt bestimmt auch den Seed. Der Renderer benötigt keinen API-Schlüssel. Ein externer Agent kann eine Internetverbindung benötigen.

## Szenenplan und Python-API

```sh
python dreamer.py --prompt "8 Sekunden Feuer Tunnel 135 BPM" --plan > fire.json
python dreamer.py --spec fire.json --width 1920 --height 1080 --fps 60 --output fire.mp4
python -m unittest
```

```python
from dreamer import plan, render
demo = plan("Polarlicht 90 BPM")
demo["scenes"] += ["orbit"]
render(demo, "nacht.mp4", width=1280, height=720, fps=30)
```

NumPy berechnet Bildstreifen vektorisiert. Mehrere Threads erzeugen unabhängige Frames, FFmpeg kodiert parallel. Die Automatik begrenzt die Anzahl der Renderthreads anhand der CPU-Anzahl und der Bildgröße. Mit --workers 2 lässt sich der Speicherbedarf auf kleineren Rechnern reduzieren. Hohe Auflösungen und Bildraten erhöhen die Renderzeit. Die Ausgabe ist ein vorgerendertes MP4. Es gibt bisher keinen Echtzeitplayer oder grafischen Editor.
