# battle

**Que un “ya voy” no dure todo el día.**

Una app nativa de Mac para usar varios agentes de programación a la vez, cada uno en una terminal de verdad. Muestra una sola cosa que
responder cada vez y, al volver a una sesión, lo que habías pedido. Está hecha para personas a las que les cuesta hacer las cosas a tiempo.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-es-dark.webp">
  <img alt="Una lista de sesiones junto a una terminal. Una fila es amarilla: esa sesión pide permiso." src="docs/pictures/waiting-es-light.webp">
</picture>

## Instalar

```sh
brew install --cask midagedev/tap/battle
```

También puedes [descargar la imagen de disco](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg) y arrastrar battle a Aplicaciones antes de abrirlo. Necesita un Mac con Apple silicon y macOS 15 o posterior. Para Windows 11 hay una [beta en Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56).

battle no incluye ningún agente: abre el `claude`, el `codex` u otro que ya tengas, sin modificarlo.

## Cuentas y permisos

- Cada programa guarda sus propias credenciales. battle no las lee ni las mueve, y nunca cambia de cuenta por sí solo.
- La primera vez, battle pregunta si los agentes tienen acceso total. Si no lo activas, cada agente pregunta como en cualquier otra terminal.
- Un teléfono autorizado puede hacer lo mismo que tú en ese Mac. Le puedes quitar el permiso cuando quieras.

## Qué envía

Nada: no hay telemetría, informes de fallos, cuenta de battle ni búsqueda de actualizaciones. Solo hay tres excepciones, y las activas tú:

- **Otros equipos:** se conecta con los que añadas a través de tu propio `ssh`.
- **Avisos en el iPhone:** pasan por el servidor de Apple, sin contenido.
- **Dibujar un diagrama en el teléfono:** el teléfono descarga Mermaid de cdn.jsdelivr.net una sola vez.

Los agentes, `git` y `tailscale` son programas aparte y se conectan con quien siempre lo hacen.

[Sitio web](https://battle.midagedev.com/es.html) · [README completo, en inglés](README.md) · [Informar de un problema](https://github.com/midagedev/battle/issues)
