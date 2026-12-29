# battle

**小さな後回しが、積もる前に。**

複数のコーディングエージェントを、それぞれ本物のターミナルで動かすネイティブのMacアプリです。やることをつい後回しにしてしまう人のために、今答えることを1つずつ見せます。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-ja-dark.webp">
  <img alt="架空のセッションが並ぶbattleのリストとターミナル。「決済フロー」の行だけが黄色く、許可を求めている。" src="docs/pictures/waiting-ja-light.webp">
</picture>

- **対応待ちの行のうち、1つだけが黄色になります**。<kbd>⌘J</kbd>で移動し、用が済めば元の場所に戻れます。
- **戻ってきたら、すぐ続けられます**。自分が頼んだことと、今聞かれていることがターミナルの下に出ます。
- **ウインドウを閉じても、アプリを終了しても**、エージェントは動き続けます。
- **スマホからも、別のMacからも**、同じセッションに答えられます。

## インストール

```sh
brew install --cask midagedev/tap/battle
```

または[Mac版をダウンロード](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)（Appleシリコン、macOS 15以降）。Windows 11（x64）の[ベータ版](https://apps.microsoft.com/detail/9PHC78HS7F56)はMicrosoft Storeにあります。Claude CodeやCodexなどのエージェントは含まれないので、別にインストールしてください。

## 外に送るもの

ありません。テレメトリも、エラー報告も、アカウントも、更新の確認もありません。例外は、自分でオンにした次の3つだけです。追加した別のマシンとは自分の`ssh`で通信します。iPhoneの通知を許可すると、中身のないプッシュ通知がAppleを経由します。スマホで図を描画すると、Mermaidをcdn.jsdelivr.netから1回だけ読み込みます。エージェント、`git`、`tailscale`は別のプログラムなので、ふだんどおりに通信します。`agy`があれば、使用量を表示するためにbattleが`agy usage`を実行し、`agy`がGoogleに問い合わせます。

## サインインと許可

エージェントには、マシンごとに自分でサインインします。battleがサインイン情報やキーを読んだり、別のマシンにコピーしたりすることはありません。エージェントはいつもどおり許可を求め、battleが代わりに答えることはありません。確認なしで動かすフルアクセスは、自分でオンにするまでオフです。ただし、ターミナルはサンドボックスではありません。中で動くプログラムは、自分にできることをすべて実行できます。

[サイト](https://battle.midagedev.com/ja.html) · [詳しい説明（英語）](README.md) · [한국어](README.ko.md) · [問題を報告](https://github.com/midagedev/battle/issues)
