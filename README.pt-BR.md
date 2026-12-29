# battle

**Para o atraso não virar bola de neve.**

Um app nativo para Mac, feito para quem tem dificuldade de fazer as coisas na hora certa. Ele roda vários agentes de programação, cada um em um
terminal de verdade, e mostra uma coisa para responder de cada vez.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-pt-BR-dark.webp">
  <img alt="Sessões fictícias na lista do battle, ao lado de um terminal. Só a linha “checkout” está amarela: ela pede permissão." src="docs/pictures/waiting-pt-BR-light.webp">
</picture>

- **Uma linha amarela mostra qual agente precisa de você.** ⌘J leva até ela e depois de volta para onde você estava.
- **Ao voltar para uma sessão, tudo está ali:** o que você pediu, o que foi feito desde então e o que ela pergunta agora.
- **Feche a janela ou encerre o app.** Os agentes continuam. Do celular, você responde no mesmo terminal, pela sua própria rede Tailscale.
- **Seus agentes, como eles são:** Claude Code, Codex, OpenCode, pi, tongs, `agy` ou qualquer outro programa de terminal.

## Instalar

```sh
brew install --cask midagedev/tap/battle
```

Ou baixe a [imagem de disco](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg) e arraste o battle para Aplicativos
antes de abri-lo. É preciso ter um Mac com Apple silicon e macOS 15 ou posterior. O beta para Windows 11 (x64) está na
[Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56).

## Login e permissões

O battle inicia o `claude` ou o `codex` que você já tem, sem modificá-lo. Cada programa guarda o próprio login, e o battle não o lê. Na primeira
vez, você escolhe se os agentes perguntam antes de agir. Um celular que você autorizar pode fazer tudo o que você faz nesse Mac, até ser removido.

## O que é enviado

Nada: não há telemetria, conta nem busca por atualizações. Só há três exceções, que dependem de você ativar: a conexão `ssh` com as máquinas que
você adicionar, as notificações no iPhone (passam pela Apple, sem conteúdo) e o botão *Desenhar* no celular, que baixa o Mermaid uma vez. Os agentes
são programas à parte e se comunicam com seus próprios serviços.

[Site](https://battle.midagedev.com/pt-br.html) · [README completo, em inglês](README.md) · [Relatar um problema](https://github.com/midagedev/battle/issues)
