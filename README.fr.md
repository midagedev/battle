# battle

**Que les petits retards restent petits.**

Pour celles et ceux qui ont du mal à faire les choses à temps : une app Mac native qui fait tourner plusieurs agents de code, chacun dans un vrai terminal, et ne vous demande qu’une réponse à la fois.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-fr-dark.webp">
  <img alt="La liste des sessions de battle. Une seule ligne est jaune : elle demande une autorisation." src="docs/pictures/waiting-fr-light.webp">
</picture>

```sh
brew install --cask midagedev/tap/battle
```

**[Télécharger pour Mac](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)** (puce Apple, macOS 15 ou ultérieur) · **[Bêta pour Windows 11](https://apps.microsoft.com/detail/9PHC78HS7F56)** (x64) · [battle.midagedev.com](https://battle.midagedev.com) · [README complet, en anglais](README.md)

- **Une ligne devient jaune quand un agent a besoin de vous.** ⌘J vous y mène, puis vous ramène où vous étiez.
- **Revenez à une session et reprenez le fil.** Ce que vous aviez demandé, ce qui a été fait depuis et la question en cours sont affichés.
- **Fermez la fenêtre ou quittez l’app :** les agents continuent.
- **Vos agents, tels qu’ils sont.** Claude Code, Codex, OpenCode, pi, tongs, `agy` et tout ce qui tourne dans un terminal, avec leur propre interface.

## Ce qui sort de votre Mac

battle n’envoie rien de lui-même : ni télémétrie, ni rapport de plantage, ni recherche de mises à jour. Trois exceptions, que vous activez vous-même :

- les machines que vous ajoutez, jointes avec votre propre `ssh` ;
- les notifications du téléphone, qui passent par Apple sans le contenu des échanges ;
- les diagrammes Mermaid, dont l’outil de dessin est téléchargé une fois par le téléphone.

Les agents, eux, communiquent avec leurs propres services, comme dans n’importe quel terminal.

## Connexions et autorisations

- Chaque agent conserve lui-même ses identifiants. battle ne les lit pas et ne change jamais de compte de lui-même, même quand une limite est atteinte.
- Au premier lancement, vous choisissez si les agents demandent avant d’agir ou s’ils ont l’accès complet.
- Un téléphone que vous autorisez peut faire tout ce que vous faites sur ce Mac, jusqu’à ce que vous le retiriez.

La plupart des documents sont en anglais ou en coréen. Une phrase vous semble maladroite ? [Dites-le-nous](https://github.com/midagedev/battle/issues). Licence MIT.
