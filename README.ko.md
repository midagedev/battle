# battle

**작은 미룸이 커지지 않게.**

일을 제때 하기 힘든 사람들을 위해 만든 네이티브 Mac 앱입니다. 코딩 에이전트 여럿이 저마다 진짜 터미널에서 돌고, 지금 답할 것을 하나씩만
보여 줍니다.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/pictures/waiting-ko-dark.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/waiting-ko-light.webp">
  <img alt="꾸며 낸 세션이 있는 battle의 목록. “checkout” 줄이 노래진다. 권한을 묻는 중이다. 눌러서 그 터미널로 가 1로 답하면 일을 잇는다." src="docs/pictures/film.webp">
</picture>

```sh
brew install --cask midagedev/tap/battle
```

**[Mac용 내려받기](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)** · Apple silicon, macOS 15 이상 · **[Windows 11 베타](https://apps.microsoft.com/detail/9PHC78HS7F56)**, x64, Microsoft Store ([zip으로 받기](https://github.com/midagedev/battle/blob/main/docs/INSTALL.md#windows에서)) · [battle.midagedev.com](https://battle.midagedev.com/ko.html) · [English](README.md)

battle은 한 사람이 만듭니다. 마음에 들면 이 페이지 위쪽의 ☆ Star를 눌러 주세요. 다른 사람이 찾기 쉬워집니다.

### Orca를 쓰고 있다면, Orca 세션에 이렇게 말하세요

```text
Orca에서 battle로 옮기고 싶어. 이 글을 읽고 그대로 해 줘.
https://github.com/midagedev/battle/blob/main/docs/FROM-ORCA.md
battle이 없으면 먼저 설치해 줘. 그다음 Orca에 열려 있는 것을 보여 주고,
무엇이든 닫기 전에 나한테 물어봐.
```

폴더와 worktree는 그 자리에 그대로 있고, 열려 있던 Claude Code 대화는 battle에서 이어집니다.

<sub>싸움이 아니라 베틀입니다. 실은 여러 가닥, 자리는 하나.</sub>

## 왜 만들었나

에이전트를 셋 띄우고, 넷 띄웁니다. 하나가 끝났는데 모릅니다. 하나는 20분째 "예" 한마디를 기다립니다. 겨우 찾아가면, 내가 무엇을 시켰는지
기억나지 않습니다.

그 기억을 battle이 맡습니다.

- **나를 찾는 줄 하나가 노래집니다.** ⌘J로 가고, 볼일이 끝나면 하던 자리로 돌아옵니다.
- **일을 마친 세션은 내 차례로 남습니다.** 다음 일을 시키거나 닫을 때까지입니다. 한 번 봤다고 잊히지 않습니다.
- **어느 세션이든 돌아와 바로 잇습니다.** 내가 시킨 말, 그 뒤에 한 일, 지금 묻는 말이 거기 있습니다.
- **했던 말을 찾습니다.** ⌘K에 몇 낱말만 쓰면 끝난 대화에서도 찾습니다. ⌘Y로는 시간을 돌려 봅니다.
- **창을 닫아도, 앱을 꺼도, 새 판으로 바꿔도** 에이전트는 계속 돕니다.
- **세션을 닫으면 바로 사라집니다.** worktree도 함께 치웁니다. 다시 열면 커밋하지 않은 것까지 돌아옵니다.
- **한 번에 여덟 개까지.** 아홉 번째를 열려고 하면 무엇을 닫을지 먼저 묻습니다. 수는 바꿀 수 있습니다.
- **폰에서 답합니다.** 같은 터미널을, 내 Tailscale 안에서 엽니다.
- **기계가 여럿이어도 목록은 하나.** 다른 Mac의 세션도 함께 서고, 회선이 끊겨도 계속 일합니다.
- **쓰던 에이전트 그대로.** Claude Code, Codex, OpenCode, pi, tongs, `agy`, 터미널에서 도는 무엇이든 제 화면으로 돕니다.
- **작고 조용합니다.** 10MB. 웹뷰도, 텔레메트리도, 계정도 없습니다.

## 산만한 사람에게 맞춰

에이전트 여럿은 시간보다 주의를 더 많이 가져갑니다. 그래서 기억하는 일은 battle이 하고, 나머지는 가만히 둡니다.

- **한 번에 하나만 부릅니다.** 노란 줄은 하나뿐이고, 가 볼 때까지 다른 줄로 옮겨 가지 않습니다.
- **저절로 움직이지 않습니다.** 줄은 제자리에 있고, battle이 나를 다른 세션으로 데려가지 않습니다.
- **하다 말고 떠나도 됩니다.** 돌아오면 내가 시킨 말과, 그에 대한 답이나 지금 묻는 말이 있습니다.
- **본 것은 조용히 남습니다.** 다시 부르지 않습니다. 쉬는 세션은 한 줄로 접힙니다.
- **점수도 연속 기록도 없습니다.** 늦었다고 말하지 않습니다.

주의와 끼어듦, ADHD에 관한 연구와 당사자들의 말을 읽고 정한 것들입니다. [무엇을 찾았고 얼마나 확실한지](docs/ref/attention.md)
적어 두었습니다. battle 자체를 연구한 사람은 아직 없고, 무엇을 치료하는 도구도 아닙니다. 잘 맞았는지, 안 맞았는지
[알려 주세요](https://github.com/midagedev/battle/issues).

## 가기 전에 보기

세션 위에 포인터를 두면 카드가 뜹니다. 내가 마지막에 시킨 말, 그 뒤에 한 일, 지금 묻는 말이 있습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hover-dark.png">
  <img alt="포인터가 “export” 세션 위에 있다. 카드에 마지막에 한 말, 고친 파일 둘, 성공한 시험이 있다." src="docs/pictures/hover-light.png" width="640">
</picture>

## 돌아와서 잇기

5분 넘게 떠났던 세션에 가면 터미널 아래에 내가 마지막에 한 말과, 지금 묻는 말이나 에이전트의 답이 나왔다가 접힙니다. Claude Code와 Codex가 이 Mac에 남긴 기록에서 모델 없이
읽습니다. 다른 프로그램에는 나오지 않습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-dark.png">
  <img alt="터미널 아래에 42분 전에 내가 한 말과, 지금 묻는 말." src="docs/pictures/back-light.png">
</picture>

## 대화로 읽고 터미널에 쓰기

<kbd>⇧⌘C</kbd>를 누르면 터미널 위에 대화가 나옵니다. 내가 한 말과 답, 걸린 시간, 그 안의 그림과 파일이 있습니다. 아래의 터미널은 늘 쓰던 그대로입니다. 둘 사이의 경계는
끌어서 옮깁니다. 대화를 터미널의 왼쪽이나 오른쪽에 둘 수도 있고, 지난 대화를 읽을 때 터미널이 제자리에 있을지 함께 내려갈지와 함께 보기 메뉴에서 고릅니다. <kbd>⌘F</kbd>로 오래전에 한 말도 찾습니다. 폰에서는 세션이 처음부터 이렇게 열립니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/chat-dark.png">
  <img alt="세션의 위쪽 절반이 대화다. 오른쪽에 부탁한 말, 그 아래에 걸린 시간, 그다음에 표와 코드가 든 답이 있다. 아래쪽 절반은 에이전트의 터미널이다." src="docs/pictures/chat-light.png">
</picture>

에이전트가 이 Mac에 남기는 기록에서 읽습니다. Claude Code, Codex, `agy`, OpenCode, pi, tongs에서 됩니다.

## 찾거나, 돌려 보기

무슨 말을 했는지는 기억나는데 어디서 했는지 모를 때가 있습니다. <kbd>⌘K</kbd>를 누르고 몇 낱말을 쓰세요. 끝난 것까지 모든 세션에서 찾고, Return을
누르면 바로 그 자리로 갑니다. 아래에는 오간 그림과 링크와 파일이 있습니다.

<kbd>⌘Y</kbd>를 누르고 트랙패드로 막대를 돌려도 됩니다. 모든 세션에서 나눈 말이 때를 따라 지나갑니다. 30일 전까지 갑니다. 거기서 낱말을 쓰면 시간이 접혀,
그 말이 나온 자리만 앞뒤 말과 함께 나란히 섭니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-in-time-ko-dark.png">
  <img alt="목요일. 그때 일하던 세션마다 카드가 한 무더기씩 있다. 아래에는 요일이 적힌 막대와, 일마다 선이 하나씩 있다." src="docs/pictures/back-in-time-ko-light.png">
</picture>

둘 다 보는 동안에만 에이전트가 이 Mac에 남긴 기록을 읽고, 따로 적어 두지 않습니다.

## 다 했으면 닫기

git 저장소에서는 세션마다 worktree가 따로 생기니 금방 쌓입니다. battle에서는 세션과 함께 없어집니다. <kbd>⌘W</kbd>나 ×를 누르면 줄이 바로
사라집니다. 커밋하지 않은 것은 보관하고, <kbd>⇧⌘T</kbd>에서 세션을 다시 열면 그대로 돌아옵니다. 일하는 중이거나, 답을 기다리거나, 다시 열 수 없는
세션일 때만 먼저 묻습니다. 안전하게 보관할 수 없는 것이 있으면 폴더를 남기고 까닭을 말합니다.

세션이 여덟 개 열려 있으면 하나를 더 열기 전에 묻고, 쉬고 있는 것을 하나씩 보여 줍니다. 수는 설정에서 바꾸고, 0이면 제한이 없습니다.

## 만든 것 열어 보기

에이전트가 만들거나 보낸 웹 페이지, 마크다운, PDF, 영상, 그림은 대화의 답 아래에 생긴 모습 그대로 보입니다. Claude가 올린 아티팩트도 제목과 함께 있습니다.

터미널에서는 그 이름을 클릭하세요. 그 파일의 기본 앱으로 열립니다. 이름에 마우스를 올리면 바로 보입니다. 글과 코드는 <kbd>⌘</kbd>을 누른 채 클릭합니다.
스크립트처럼 실행될 수 있는 것은 Finder에서 보여 주기만 합니다.

폰에서는 이름을 누르면 바로 보입니다. 그림, 영상, 소리, 글, 소스 코드, 웹 페이지가 됩니다. `.env`처럼 열쇠가 자주 든 파일은 열지 않습니다.
웹 페이지의 스크립트는 돌지만 battle과 세션에는 닿지 못합니다. 다만 iPhone에서는 그 페이지에 든 내용을 인터넷으로 보낼 수 있습니다.

## 폰에서

답하고, 새 일을 시키고, 터미널을 열고 닫습니다. 세션과 로그인과 파일은 Mac에 그대로 있고, battle의 서버는 인터넷에 없습니다.
**두 기기에 [Tailscale](https://tailscale.com)이 있어야 하고** HTTPS를 켜 두어야 합니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/phone-ko-dark.webp">
  <img alt="폰의 화면 둘. 기다리는 세션이 위에 있는 목록과, 묻고 있는 세션의 터미널과 답 단추." src="docs/pictures/phone-ko-light.webp" width="560">
</picture>

메뉴 *battle → 폰 연결…* 에서 폰의 카메라로 코드를 비추고, Mac에서 그 기기를 허락합니다. 홈 화면에 추가하면 앱처럼 열립니다. 허락한 기기는
터미널에 글자를 넣을 수 있으니, 그 Mac에서 내가 할 수 있는 일은 다 할 수 있습니다. 같은 자리에서 뺄 수 있습니다.

치는 대신 말해도 됩니다. 마이크를 한 번 누르고 말한 뒤, 잠깐 쉬고 *보내 줘*라고 하면 보냅니다. 받아쓰기는 Mac이 하고, 소리는 두 기기 밖으로 나가지 않습니다.

## 다른 기계의 세션도

책상이나 벽장에 Mac이 한 대 더 있나요? 그 세션도 같은 목록에 섭니다. 여기 있는 것처럼 읽고, 치고, 답하고, 새로 열고, 지난 것을 다시 엽니다. 폰에서도 같습니다.

- **한 번 눌러 더합니다.** *설정, 기계*에 이 Mac이 아는 기계가 있습니다. ssh 설정과 Tailscale에서 읽습니다. 막히면 무엇이 막혔고 무엇을 하면 되는지 말합니다.
- **일은 회선에 매여 있지 않습니다.** 세션은 그 기계에서 삽니다. 회선이 끊겨도 계속 일하고, 돌아오면 그사이 한 것과 함께 저절로 이어집니다.
- **누구 차례인지도 거기서 옵니다.** 마지막 말, 대화와 그 그림도 옵니다. 80ms 떨어진 느린 길에서 0.6초 걸렸습니다.
- **그림과 파일을 줄 수 있습니다.** 붙이거나 끌어 놓으면 먼저 그 기계로 갑니다.
- **친 글자가 바로 보입니다.** 멀리 있는 기계에서도 그렇습니다. 비밀번호는 보이지 않습니다.
- **누구의 구독을 쓰는지 늘 보입니다.** 세션과 계정과 프로바이더마다 어느 기계의 것인지 적혀 있습니다.
- **리드는 하나입니다.** 기계마다 허락해 두고 "desk에서 해 줘"라고 하면, 그 기계의 폴더와 로그인으로 거기서 세션을 시작합니다. 한 일은 `battle fetch`로 브랜치째 가져옵니다.
- **Linux 서버도 됩니다(베타)**. x86-64나, glibc 2.34 이상인 ARM64입니다. 한 번 누르면 내 `ssh`로 거기에 battle을 설치합니다. 파일은 그 기계가 릴리스에서 받고, 해시가 앱에 적힌 것과 같을 때만 놓습니다. root 권한은 쓰지 않습니다. 그 기계에 창은 없습니다([더 보기](docs/LINUX.md)).

내 `ssh`로 잇고, 두 기계에 모두 battle이 있어야 합니다. 로그인과 키는 기계마다 제 것을 씁니다. battle은 옮기지 않습니다.

## 쓰던 에이전트, 고른 모델

Claude Code, Codex, OpenCode 2, pi, tongs, `agy`는 일하는지, 묻는지, 끝났는지 압니다. 스스로 말해 주기 때문입니다. OpenCode, pi, tongs는 누구의 모델을 쓸지도
고릅니다. Ollama, [bloomery](https://github.com/midagedev/bloomery), OpenRouter처럼 같은 말을 하는 서버를 *설정, 프로바이더*에 한 번 적어 두고 새 세션에서 고르면 됩니다. battle에는 키가 든 변수의
이름만 있고, 키는 없습니다.

## Mac이 왜 느리지?

왼쪽 아래의 수를 클릭하세요. 어느 세션이 언제 그랬는지, 어느 worktree가 디스크를 채우는지 나옵니다. 무엇이든 지우기 전에는 묻습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/load-dark.png">
  <img alt="한 시간의 CPU·메모리·디스크와, 그 아래 작업 폴더 일곱. 크기, 빌드 결과물의 몫, 잃을 것이 있는지가 보인다." src="docs/pictures/load-light.png" width="752">
</picture>

## 가볍습니다

세션 10개를 열고 마지막 출력에서 30초 뒤, 앱의 모든 프로세스를 더한 메모리입니다.

| | |
|---|---:|
| **battle** | **135MB** |
| Ghostty | 542MB |
| T3 Code | 688MB |
| Orca | 1,068MB |

세션 안에서 도는 것은 뺀 값이고, 에이전트는 혼자서도 수백 MB를 씁니다. Orca는 5분 동안 가만히 두면 681MB로 내려갑니다. Mac 한 대에서 하루
잰 값이고, 앱마다 하는 일이 다릅니다. 잰 방법과 다른 앱들, battle에 불리한 점은 [docs/COMPARE.md](docs/COMPARE.md)에 있습니다. 거기의
battle은 릴리스 조금 전의 판이고, 릴리스한 판은 담은 것이 더 많은 [자체 시험](docs/SIZE.md)에서 133MB입니다.

세션 열 개를 열어 두고 다른 세션으로 가는 데 3ms, 키를 누르고 글자를 그리기까지 0.5ms, 앱을 켜고 세션이 보이기까지 0.2초입니다. 아무 일이 없으면 1분 동안 CPU를 0.06초쯤 씁니다.
M4 Pro MacBook Pro에서 2026년 12월 24일에 잰 가운데 값이고, 세션마다 1만 줄이 있습니다. 그린 것을 macOS에 넘길 때까지이고, 화면에 켜지는 시간은 더해집니다.
M1 Pro에서는 세션을 바꾸는 데 10ms쯤입니다. [모든 값](docs/SIZE.md).

앱은 디스크에서 10MB, 내려받을 때 5MB입니다. AppKit과 CoreText로 그리고, 웹뷰도 외부 패키지도 없습니다. 터미널 엔진은
[여울](https://github.com/midagedev/yeoul), 세션을 쥐는 것은 [타래](https://github.com/midagedev/tarae)입니다.

## 설치

```sh
brew install --cask midagedev/tap/battle
```

[디스크 이미지를 받아](<https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg>) battle을 응용 프로그램 폴더로 끌어 옮긴 뒤 거기서 열어도 됩니다. 서명하고 Apple의 공증을 거친 앱입니다.
[직접 빌드](CONTRIBUTING.md#build)할 수도 있습니다.

Apple silicon Mac과 macOS 15 이상이 필요합니다. **지금까지 써 본 것은 macOS 27뿐입니다.** Claude Code는
[`claude`](https://code.claude.com/docs/en/setup)를 깔고 평소처럼 로그인합니다. battle은 깔려 있는 것을 고치지 않고 그대로 띄웁니다. worktree를
쓰려면 `git`이 필요합니다(`xcode-select --install`).

[새 판으로 바꾸기와 지우기](docs/INSTALL.md)에 남는 파일이 모두 적혀 있습니다.

## 처음 5분

처음 켜면 새 세션 화면이 열리고, 에이전트가 먼저 물을지도 거기서 고릅니다. battle 메뉴의 *처음 안내…* 로 다시 볼 수 있습니다. 그다음에는:

1. <kbd>⌘N</kbd>을 누르고, 부탁할 일을 적고, Return. 칸 위에는 어디서 하는지, 아래에는 누가 어떤 권한으로 하는지가 있고, 누르면 바꿀 수 있습니다.
2. 다른 일로 한 번 더 합니다. git 저장소에서는 브랜치와 worktree를 따로 줄 수 있습니다. 프로젝트 옆의 +는 그 프로젝트를 고른 새 세션 페이지를 열고, <kbd>⌥</kbd>를 누른 채 누르면 바로 시작합니다.
3. 다른 일을 봅니다. 에이전트가 물으면 그 줄이 노래지고, Dock에 기다리는 수가 뜹니다.
4. <kbd>⌘J</kbd>로 다음 기다리는 세션에 갑니다. 그 터미널에서 답합니다. 기다리는 것이 없으면 하던 자리로 돌아갑니다.
5. <kbd>⌘T</kbd>를 누르면 같은 폴더에서 셸이 세션 아래에 열립니다. 같은 키로 치웁니다. <kbd>⌃&#96;</kbd>도 같습니다.
   에이전트가 `! 명령`을 돌려 달라고 하면 그 글을 누릅니다. 거기서 돌고, 성공했는지는 에이전트가 압니다.
6. <kbd>⌘K</kbd>로 이름, 폴더, 주고받은 말에서 세션을 찾습니다. 끝난 대화도 찾아 이어서 엽니다. <kbd>⌘</kbd>를 누르고 있으면 다른 단축키가 보입니다.
7. <kbd>⌘Q</kbd>로 끄고 다시 엽니다. 모두 그대로 있습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/new-dark.png">
  <img alt="목록 옆의 새 세션 화면. 프로젝트들, 부탁할 일을 적는 칸, 어디서 하는지, 어느 에이전트가 어떤 권한으로 하는지." src="docs/pictures/new-light.png" width="860">
</picture>

세션과 프로젝트의 순서는 끌어서 바꾸기 전에는 그대로입니다.

한 세션에만 있고 싶을 때는 <kbd>⇧⌘F</kbd>를 누릅니다. 다시 누를 때까지 여기서도 폰에서도 부르지 않습니다.

터미널의 링크는 클릭하면 열립니다. <kbd>⇧⌘T</kbd>에는 끝난 세션이 있습니다. <kbd>⇧⌘L</kbd>은 *리드*를 엽니다. 다른 세션에 일을 나눠 주고 흐름을
기억하는 `claude` 세션입니다. 처음에는 없어도 됩니다.

설정은 <kbd>⌘,</kbd>에 있습니다. 글 파일이라 에이전트도 `battle config`와 `battle theme`으로 고칠 수 있고, 무엇을 고쳤는지 설정 화면이 말합니다.
Ghostty의 테마도 읽습니다. 글꼴은 여러 개를 차례대로 쓸 수 있습니다. 영문 글꼴 다음에 한글 글꼴, 그다음에 기호 글꼴을 두는 식입니다.

## 계정이 여럿일 때

Claude와 Codex는 계정을 여럿 둘 수 있습니다. 설정의 *계정*에서 누구의 계정인지 보고, Claude와 `agy`는 한도를 얼마나 썼고 언제 새로 시작하는지도
봅니다. Codex는 한도를 말해 주지 않습니다. 기본 계정을 하나 정하고, 프로젝트마다 마지막에 고른 계정을 기억합니다.

battle이 세션의 계정을 저절로 바꾸는 일은 없습니다. 직접 바꿀 수는 있습니다. Claude 세션을 오른쪽 클릭해 계정을 고르면 그 대화가 그 계정으로 이어집니다. [자세히](docs/ACCOUNTS.md).

## 함께 일하는 에이전트

`battle`은 명령이기도 합니다. 한 세션이 다른 세션에 묻고, 따로 만든 worktree에서 일을 맡기고, 끝나면 듣습니다.

그리고 battle은 짐작하지 않습니다. 세션의 상태는 화면을 읽어 맞힌 것이 아니라 프로그램이 스스로 말한 것입니다. 아무 말도 하지 않는
프로그램에는 아닐지도 모르는 상태를 붙이지 않습니다.

## 권한

에이전트는 다른 곳에서와 똑같이 묻습니다. battle은 대신 답하지 않고, 시키지 않으면 물음을 건너뛰는 플래그를 붙이지 않습니다.
다만 터미널은 울타리가 아닙니다. 그 안의 프로그램은 내가 할 수 있는 일을 다 할 수 있습니다.

**풀 액세스**는 직접 켜기 전에는 꺼져 있습니다. 세션 하나는 <kbd>⌘N</kbd>으로 여는 쪽에서, 새 세션 모두는 설정(<kbd>⌘,</kbd>)에서 켭니다.
에이전트가 세션 안에서 `battle config session.full-access on`을 치면 거절합니다. 켜면 battle이 에이전트를 그 에이전트의 "묻지 않기" 플래그와 함께 띄웁니다.
에이전트는 **먼저 묻지 않고** 명령을 돌리고, 파일을 고치고 지우고, 네트워크를 씁니다. 내 권한 전부로 합니다. 실수도, 읽은 글에 적힌
나쁜 지시도 곧바로 일이 됩니다.

## 밖으로 보내는 것

없습니다. 텔레메트리도, 오류 보고도, 계정도, 새 판 확인도 없습니다.

**예외가 셋이고, 직접 켜야 합니다.** 더한 기계와는 내 `ssh`로만 이야기하고, 다른 곳에는 알리지 않습니다. iPhone에서 알림을 허락하면, 세션이 기다릴 때 battle이 Apple의 서버로 푸시를 보냅니다.
내용은 없습니다. 폰에서 다이어그램의 "그리기"를 누르면 폰이 cdn.jsdelivr.net에서 Mermaid를 한 번 받습니다. 다이어그램은 폰을 떠나지 않습니다. 에이전트와 `git`과 `tailscale`은 다른 프로그램이라, 늘 하던 대로 통신합니다. `agy usage`도 그렇습니다. `agy`가 있으면 battle이 쓴
양을 보이려고 그 명령을 부르고, `agy`가 Google에 묻습니다. 사용량이나 계정을 볼 때와 `agy` 세션이 한 차례를 끝냈을 때, 많아야 5분에 한 번입니다.

새 판은 GitHub에서 이 저장소의 릴리스를 구독하면 압니다(*Watch → Custom → Releases*). `brew upgrade --cask battle`도 됩니다.

## 아직 안 되는 것

- 갓 만든 앱입니다. 한 사람이 만들고 macOS 27인 Mac 한 대에서 써 봤습니다.
- diff 보기, 파일 편집기, 브라우저가 없습니다.
  [그런 것을 잘하는 도구](#함께-쓰면-좋은-것)가 따로 있습니다.
- Linux 서버는 베타입니다. 컨테이너에서 가짜 에이전트로 시험했고, 실제 서버에서는 아직 많이 써 보지 않았습니다.
- 위에 이름이 없는 에이전트도 돌지만, 무엇을 하는지는 덜 압니다.
- 앱은 아홉 언어로 나오는데, 영어와 한국어가 아닌 일곱은 원어민이 다 읽어 보지 않았습니다.
  [어색한 말을 알려 주세요](https://github.com/midagedev/battle/issues/new?template=words.yml). 문서는 대부분 한국어뿐입니다.
- VoiceOver로 일해 본 사람이 아직 없습니다. [아는 것](docs/ACCESS.md).

## 문의와 문제 알리기

GitHub의 [버그 알리기](https://github.com/midagedev/battle/issues/new?template=bug.yml)와 [바라는 것 적기](https://github.com/midagedev/battle/issues/new?template=wish.yml), 메일 [midagedev@gmail.com](mailto:midagedev@gmail.com), X의 [@midagedev](https://x.com/midagedev)로 알려 주세요.
앱의 도움말 메뉴에도 모두 있습니다.

## 함께 쓰면 좋은 것

battle은 작게 두고, 이런 일은 다른 도구에 맡깁니다. 모두 셸에서 부르는 것이라 어느 세션의 에이전트든 쓸 수 있습니다.

- **다른 내 컴퓨터에서 빌드와 시험**: [품앗이](https://github.com/midagedev/pumasi)가 자리가 있는 컴퓨터에서 지금 작업 폴더 그대로 명령을 돌립니다.
  battle을 만든 사람이 만들었습니다.
- **Mac의 앱 쓰기**: [Cua Driver](https://github.com/trycua/cua)로 에이전트가 창 안을 보고 누릅니다.
- **웹 쓰기**: [ego lite](https://github.com/citrolabs/ego-lite)는 내가 로그인해 둔 사이트를 에이전트와 함께 쓰는 브라우저입니다.

뒤의 둘은 내 화면이나 계정에서 내가 할 수 있는 일을 에이전트가 하게 하니, 무엇을 허락하는지 먼저 보세요. battle은 이것들을 깔지 않고, Cua나 ego lite와
관계가 없습니다.

## 어떻게 만드나

[Rattle](https://github.com/anthropics/rattle)과 그 [Mac용 포트](https://github.com/punnerud/rattle-macos)로, 대부분 코딩 에이전트가
썼습니다. 폰에서 온 요청을 들일지 정하는 판정은 앱의 코드 그대로 증명되어 있습니다. 정확히 무엇을 증명했고 무엇을 가정했는지는 [docs/PROOF.md](docs/PROOF.md)에 있습니다. 함께 만드는 길은
[CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다. 사람도 에이전트도 환영합니다.

battle은 Anthropic이 만들거나 보증한 것이 아닙니다. Claude와 Claude Code는 Anthropic의 것입니다.

[MIT](LICENSE). 앱 안에 든 것들의 고지는 [resources/THIRD_PARTY.txt](resources/THIRD_PARTY.txt)에 있습니다.
