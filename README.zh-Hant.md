# battle

**別讓小拖延變成大拖延。**

為常常沒辦法準時把事情做完的人而做的原生Mac App。多個寫程式的AI代理程式各自在真正的終端機裡執行，一次只給你一件要回答的事。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-zh-Hant-dark.webp">
  <img alt="battle的列表與終端機，裡面是示範用的工作階段。只有「結帳流程」那一列是黃色，表示它需要允許。" src="docs/pictures/waiting-zh-Hant-light.webp">
</picture>

## 安裝

```sh
brew install --cask midagedev/tap/battle
```

**[下載Mac版](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)** · Apple晶片，macOS 15或以上版本 · **[Windows 11測試版](https://apps.microsoft.com/detail/9PHC78HS7F56)**，x64，Microsoft Store（[或zip檔](https://github.com/midagedev/battle/blob/main/docs/INSTALL.md#on-windows)）

battle會直接使用你已安裝的代理程式：Claude Code、Codex、OpenCode、pi、tongs、`agy`。關閉視窗或結束App後，它們仍會繼續工作。

## 會傳送什麼

沒有遙測、當機報告、battle帳號，也不會檢查更新。例外只有你自己開啟的三項：透過你的`ssh`連線到你加入的電腦、經由Apple傳送且不含內容的iPhone通知，以及在手機上按下「繪製」時下載一次Mermaid。代理程式、`git`和`tailscale`是獨立的程式，會照常連線。[完整說明（英文）](README.md#what-it-sends)

## 登入和權限

- 登入資料由各個代理程式自行保管，battle不會讀取，也不會搬移。
- 第一次啟動時，由你選擇代理程式執行指令前要不要先詢問。沒有選擇時，它們會先詢問。
- 獲得允許的手機，能在那部Mac上做到你能做的一切。這項權限隨時可以收回。

## 更多內容

[battle.midagedev.com](https://battle.midagedev.com/zh-hant.html) · [English README](README.md) · [한국어](README.ko.md)

<sub>不是戰鬥：韓文的베틀（*beteul*）是「織布機」。許多線，同在一處。</sub>
