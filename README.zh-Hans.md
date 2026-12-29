# battle

**小拖延，别拖大。**

battle是一个Mac原生App，让多个编程智能体各自在真正的终端里运行。如果你也觉得按时把事情做完很难，它就是为你做的：一次只给你看一件要回答的事，回来时还会告诉你之前交代了什么。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/waiting-zh-Hans-dark.webp">
  <img alt="battle列表中的演示会话，旁边是终端。只有“结账流程”那一行是黄色：它需要批准。" src="docs/pictures/waiting-zh-Hans-light.webp">
</picture>

- **只有一行是黄色。** 按⌘J前往，回答之后再回到刚才的地方。
- **随时接着做。** 你交代过什么、之后做了什么、现在在问什么，都在那里。
- **关掉窗口也不会停。** 退出或更新battle后，智能体仍在继续工作。
- **也能在手机上回答。** 通过你自己的Tailscale网络，打开同一个终端。

## 安装

```sh
brew install --cask midagedev/tap/battle
```

**[下载Mac版](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)**（Apple芯片，macOS 15或更高版本）· **[Windows 11测试版](https://apps.microsoft.com/detail/9PHC78HS7F56)**（x64，Microsoft Store）。battle会启动你已安装的`claude`、`codex`等程序，不自带智能体。

## 会发送什么

什么都不发送：没有遥测，没有崩溃报告，也不检查更新。只有你自己打开的三项功能例外：通过你的`ssh`连接你添加的电脑；经由Apple向iPhone推送不含内容的通知；在手机上轻点“绘制”时，从cdn.jsdelivr.net下载一次Mermaid。智能体、`git`和`tailscale`是独立的程序，照常与它们各自的服务通信。如果你装有`agy`，battle会运行`agy usage`来显示用量，由`agy`向Google查询。

## 登录与权限

登录由各个智能体自行保管，battle不会读取，也不会自动更换会话的账户。智能体照常询问，battle从不替你回答。**完全访问**默认关闭；打开后，智能体会以你的全部权限运行命令、更改和删除文件，而**不会先问你**。终端不是沙盒。

## 更多

[battle.midagedev.com](https://battle.midagedev.com/zh-hans.html) · [完整说明（英文）](README.md) · [报告问题](https://github.com/midagedev/battle/issues)
