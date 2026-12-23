# battle

**에이전트는 여럿, 볼 곳은 하나.**

코딩 에이전트 여럿과 함께 일하기 위한 네이티브 Mac 앱입니다. 에이전트는 저마다 진짜 터미널에서 돌고, 목록은 누가 나를 기다리는지
말해 줍니다.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/pictures/waiting-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/waiting-light.png">
  <img alt="꾸며 낸 세션이 있는 battle의 목록. “checkout” 줄이 노래진다. 권한을 묻는 중이다. 눌러서 그 터미널로 가 1로 답하면 일을 잇는다." src="docs/pictures/film.webp">
</picture>

```sh
brew install --cask midagedev/tap/battle
```

**[Mac용 내려받기](https://github.com/midagedev/battle/releases/download/v0.1.0/battle-0.1.0-arm64.dmg)** · Apple silicon, macOS 15 이상 · [English](README.md)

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
- **어느 세션이든 돌아와 바로 잇습니다.** 내가 시킨 말, 그 뒤에 한 일, 지금 묻는 말이 거기 있습니다.
- **창을 닫아도, 앱을 꺼도, 새 판으로 바꿔도** 에이전트는 계속 돕니다.
- **폰에서 답합니다.** 같은 터미널을, 내 Tailscale 안에서 엽니다.
- **쓰던 에이전트 그대로.** Claude Code, Codex, 터미널에서 도는 무엇이든 제 화면으로 돕니다.
- **작고 조용합니다.** 8.7MB. 웹뷰도, 텔레메트리도, 계정도 없습니다.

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

5분 넘게 떠났던 세션에 가면 터미널 아래에도 같은 것이 나왔다가 접힙니다. Claude Code와 Codex가 이 Mac에 남긴 기록에서 모델 없이
읽습니다. 다른 프로그램에는 나오지 않습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-dark.png">
  <img alt="터미널 아래에 내가 한 말, 고친 파일, 실패한 시험, 성공한 시험, 지금 묻는 말." src="docs/pictures/back-light.png">
</picture>

## 나란히

<kbd>⌘&#92;</kbd>로 목록과 타일을 오갑니다. 터미널을 여섯까지 놓고, 나머지는 위에 한 줄로 서며 기다리는 것이 앞에 옵니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/tiles-dark.png">
  <img alt="나란히 놓인 터미널 여섯. 글자를 받는 것이 밝고, 방금 물은 것의 제목이 노랗다." src="docs/pictures/tiles-light.png">
</picture>

## 폰에서

답하고, 새 일을 시키고, 터미널을 열고 닫습니다. 세션과 로그인과 파일은 Mac에 그대로 있고, battle의 서버는 인터넷에 없습니다.
**두 기기에 [Tailscale](https://tailscale.com)이 있어야 하고** HTTPS를 켜 두어야 합니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/phone-dark.png">
  <img alt="폰의 화면 둘. 기다리는 세션이 위에 있는 목록과, 묻고 있는 세션의 터미널과 답 단추." src="docs/pictures/phone-light.png" width="560">
</picture>

메뉴 *battle → 폰 연결…* 에서 폰의 카메라로 코드를 비추고, Mac에서 그 기기를 허락합니다. 홈 화면에 추가하면 앱처럼 열립니다. 허락한 기기는
터미널에 글자를 넣을 수 있으니, 그 Mac에서 내가 할 수 있는 일은 다 할 수 있습니다. 같은 자리에서 뺄 수 있습니다.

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
battle은 릴리스 조금 전의 판이고, 릴리스한 판은 담은 것이 더 많은 [자체 시험](docs/SIZE.md)에서 146MB입니다.

앱은 디스크에서 8.7MB, 내려받을 때 3.4MB입니다. AppKit과 CoreText로 그리고, 웹뷰도 외부 패키지도 없습니다. 터미널 엔진은
[여울](https://github.com/midagedev/yeoul), 세션을 쥐는 것은 [타래](https://github.com/midagedev/tarae)입니다.

## 설치

```sh
brew install --cask midagedev/tap/battle
```

[디스크 이미지를 받아](<https://github.com/midagedev/battle/releases/download/v0.1.0/battle-0.1.0-arm64.dmg>) battle을 응용 프로그램 폴더로 끌어 옮긴 뒤 거기서 열어도 됩니다. 서명하고 Apple의 공증을 거친 앱입니다.
[직접 빌드](CONTRIBUTING.md#build)할 수도 있습니다.

Apple silicon Mac과 macOS 15 이상이 필요합니다. **지금까지 써 본 것은 macOS 27뿐입니다.** Claude Code는
[`claude`](https://code.claude.com/docs/en/setup)를 깔고 평소처럼 로그인합니다. battle은 깔려 있는 것을 고치지 않고 그대로 띄웁니다. worktree를
쓰려면 `git`이 필요합니다(`xcode-select --install`).

[새 판으로 바꾸기와 지우기](docs/INSTALL.md)에 남는 파일이 모두 적혀 있습니다.

## 처음 5분

1. battle을 열고 <kbd>⌘N</kbd>. 일의 이름을 적고 Return. 어느 폴더에서 무엇으로 어떤 권한으로 시작하는지는 아래 두 줄에 있고,
   **바꾸기…** 나 <kbd>↓</kbd>를 누르면 모두 고칠 수 있습니다.
2. 다른 일로 한 번 더 합니다. *바꾸기…* 에서 그 세션만의 브랜치와 worktree를 줄 수 있습니다.
3. 다른 일을 봅니다. 에이전트가 물으면 그 줄이 노래지고, Dock에 기다리는 수가 뜹니다.
4. <kbd>⌘J</kbd>로 다음 기다리는 세션에 갑니다. 그 터미널에서 답합니다. 기다리는 것이 없으면 하던 자리로 돌아갑니다.
5. <kbd>⌃&#96;</kbd>를 누르면 같은 폴더에서 셸이 내려옵니다. 같은 키로 치웁니다.
6. <kbd>⌘K</kbd>로 이름, 폴더, 묻는 말에서 세션을 찾습니다. <kbd>⌘</kbd>를 누르고 있으면 다른 단축키가 보입니다.
7. <kbd>⌘Q</kbd>로 끄고 다시 엽니다. 모두 그대로 있습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/new-dark.png">
  <img alt="새 세션을 묻는 창. 이름 칸에 “coupon codes”, 아래에 폴더와 “Claude, asks before it acts”, 단추 셋." src="docs/pictures/new-light.png" width="520">
</picture>

세션과 프로젝트의 순서는 끌어서 바꾸기 전에는 그대로입니다.

터미널의 링크는 클릭하면 열립니다. <kbd>⇧⌘T</kbd>에는 끝난 세션이 있습니다. <kbd>⇧⌘L</kbd>은 *리드*를 엽니다. 다른 세션에 일을 나눠 주고 흐름을
기억하는 `claude` 세션입니다. 처음에는 없어도 됩니다.

설정은 나도, 앱도, 에이전트도 고칠 수 있는 글 파일입니다: `battle config`, `battle theme`.
Ghostty의 테마도 읽습니다.

## 함께 일하는 에이전트

`battle`은 명령이기도 합니다. 한 세션이 다른 세션에 묻고, 따로 만든 worktree에서 일을 맡기고, 끝나면 듣습니다. worktree는 잃을 것이 없을
때만 지웁니다.

그리고 battle은 짐작하지 않습니다. 세션의 상태는 화면을 읽어 맞힌 것이 아니라 프로그램이 스스로 말한 것입니다. 아무 말도 하지 않는
프로그램에는 아닐지도 모르는 상태를 붙이지 않습니다.

## 권한

에이전트는 다른 곳에서와 똑같이 묻습니다. battle은 대신 답하지 않고, 시키지 않으면 물음을 건너뛰는 플래그를 붙이지 않습니다.
다만 터미널은 울타리가 아닙니다. 그 안의 프로그램은 내가 할 수 있는 일을 다 할 수 있습니다.

**풀 액세스**는 직접 켜기 전에는 꺼져 있습니다. 세션 하나는 *바꾸기…* 에서, 새 세션 모두는
battle 밖의 터미널에서 `/Applications/battle.app/Contents/MacOS/battle config session.full-access on`으로 켭니다. battle 안에서는
에이전트가 쳤을 수도 있어서 거절합니다. 켜면 battle이 에이전트를 그 에이전트의 "묻지 않기" 플래그와 함께 띄웁니다.
에이전트는 **먼저 묻지 않고** 명령을 돌리고, 파일을 고치고 지우고, 네트워크를 씁니다. 내 권한 전부로 합니다. 실수도, 읽은 글에 적힌
나쁜 지시도 곧바로 일이 됩니다.

## 밖으로 보내는 것

없습니다. 텔레메트리도, 오류 보고도, 계정도, 새 판 확인도 없습니다.

**하나만 예외이고, 직접 켜야 합니다.** iPhone에서 알림을 허락하면, 세션이 기다릴 때 battle이 Apple의 서버로 푸시를 보냅니다.
내용은 없습니다. 에이전트와 `git`과 `tailscale`은 다른 프로그램이라, 늘 하던 대로 통신합니다.

새 판은 GitHub에서 이 저장소의 릴리스를 구독하면 압니다(*Watch → Custom → Releases*). `brew upgrade --cask battle`도 됩니다.

## 아직 안 되는 것

- 갓 만든 앱입니다. 한 사람이 만들고 macOS 27.2인 Mac 한 대에서 써 봤습니다.
- 폰에서 세션으로 그림을 보낼 수 없습니다.
- 설정 창이 없습니다.
- diff 보기, 파일 편집기, 브라우저가 없습니다. 원격 호스트도 더할 수 없습니다. 에이전트가 도는 Mac에서 씁니다.
- Claude Code가 아닌 에이전트도 돌지만, 무엇을 하는지는 덜 압니다.
- 앱은 영어와 한국어로 나옵니다. 문서는 대부분 한국어뿐입니다.
- VoiceOver로는 써 보지 않았습니다.

## 어떻게 만드나

[Rattle](https://github.com/anthropics/rattle)과 그 [Mac용 포트](https://github.com/punnerud/rattle-macos)로, 대부분 코딩 에이전트가
썼습니다. 몇 군데는 증명되어 있고, 정확히 어디인지는 [docs/PROOF.md](docs/PROOF.md)에 있습니다. 함께 만드는 길은
[CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다. 사람도 에이전트도 환영합니다.

battle은 Anthropic이 만들거나 보증한 것이 아닙니다. Claude와 Claude Code는 Anthropic의 것입니다.

[MIT](LICENSE). 앱 안에 든 것들의 고지는 [resources/THIRD_PARTY.txt](resources/THIRD_PARTY.txt)에 있습니다.
