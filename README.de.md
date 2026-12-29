# battle

**Kleiner Aufschub bleibt klein.**

Für alle, denen es schwerfällt, Dinge rechtzeitig zu erledigen: eine native Mac-App, die mehrere Coding-Agenten laufen lässt, jeden in einem
echten Terminal, und dir immer nur eine Frage auf einmal zeigt.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-de-dark.webp">
  <img alt="Erfundene Sessions in der Liste von battle neben einem Terminal. Nur die Zeile „Checkout-Ablauf“ ist gelb: Sie fragt um Erlaubnis." src="docs/pictures/waiting-de-light.webp">
</picture>

## Installieren

```sh
brew install --cask midagedev/tap/battle
```

Oder [das Disk-Image laden](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg) und battle in den Ordner „Programme“ ziehen, bevor du es dort öffnest. Nötig ist ein Mac mit Apple-Chip und macOS 15 oder neuer. Für Windows 11 (x64) gibt es [eine Beta im Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56).

battle bringt keinen Agenten mit. Es startet das `claude` oder `codex`, das du schon hast, unverändert.

## Was gesendet wird

Nichts: keine Telemetrie, keine Absturzberichte, kein Konto, keine Suche nach Updates. Drei Ausnahmen schaltest du selbst ein: Mit Rechnern, die du hinzufügst, spricht battle über dein eigenes `ssh`. Mitteilungen aufs iPhone laufen über Apple, ohne Inhalt. Und wenn du auf dem Handy ein Diagramm zeichnen lässt, lädt es einmal Mermaid von cdn.jsdelivr.net. Die Agenten, `git` und `tailscale` sind eigene Programme und sprechen, mit wem sie immer sprechen.

## Login und Erlaubnis

- Jedes Programm verwahrt seinen Login selbst. battle liest und überträgt ihn nicht.
- battle beantwortet nie eine Frage für dich. **Vollzugriff** ist aus, bis du ihn einschaltest. Dann führen Agenten Befehle aus und löschen Dateien, ohne zu fragen.
- Ein Terminal ist keine Sandbox: Was ein Programm darin darf, ist das, was du darfst.

## Mehr

[battle.midagedev.com](https://battle.midagedev.com) · [README auf Englisch](README.md), ausführlich · [Fragen und Probleme](https://github.com/midagedev/battle/issues)

<sub>Kein Kampf: 베틀 (*beteul*) ist Koreanisch für Webstuhl.</sub>
