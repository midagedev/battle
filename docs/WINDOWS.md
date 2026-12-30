# Windows 판

2026-12-25에 시작했다. 여기 적힌 것은 진짜 Windows 11(x64) 기계에서 해 본 것이고, 안 해 본 것은 그렇게 적는다.

## 지금 되는 것

**`battle.exe` 하나가 창·데몬·keeper·CLI다**(`src/win/main.rt`). 왼쪽에 세션의 목록, 오른쪽에 고른 세션이 있다. 창을 닫거나 죽여도 세션은
타래의 데몬에 남고, 다시 열면 화면과 지난 줄이 그대로 있다. 데몬이 죽으면 창이 다음 데몬을 띄워 다시 잇는다.

- **목록**: 이름, 폴더나 가지, 상태(Mac과 같은 말과 색), 묻는 글, 새 소식. 순서와 상태의 규칙은 Mac의 `list.rt`와 `sidebar/said.rt` 그대로다.
- **새 세션**: 폴더(쓰거나, 전에 쓴 곳에서 고르거나, 찾아보기)와 프로그램. 깔린 에이전트 가운데 최근에 쓴 셋과 셸이 나란히 서고, 나머지와 없는 것의 설치 방법은 "더 보기"(F2)에 있다(`docs/WHY.md` W191).
- **프로젝트의 +**: 누르면 거기서 마지막에 쓴 에이전트로 묻지 않고 연다. git 저장소면 새 worktree다. 터미널 아래의 띠가 무엇으로 열었는지 말하고, 첫 말이 가면 사라진다. 오른쪽 클릭이나 Alt+클릭은 고르는 카드다. 말 없이 닫으면 worktree와 가지까지 남지 않는다. 정하는 것과 글은 Mac의 `src/draft.rt`·`src/fresh.rt`·`src/start/plus.rt` 그대로이고, 화면은 `src/win/window/plus.rt`다(`docs/WHY.md` 281~284, W200).
- **찾기**(Ctrl+Shift+K): 이름·저장소·브랜치·묻는 말, 닫은 대화, 주고받은 말. 줄인 이름과 잘못 둔 자판, 오타도 Mac과 같은 파일로 찾는다(`src/find/plain.rt`, `docs/WHY.md` W196~W198). 화면은 `src/win/card/find.rt`, 키는 `src/win/window/find.rt`다.
- **에이전트**: Claude Code, Codex, agy, OpenCode, pi. 아래 "에이전트마다"에 무엇이 되는지 있다.
- **프로바이더**: pi와 OpenCode는 서버(F3)와 모델(F4)을 골라 연다. 서버는 설정의 "관리…"나 `battle provider add`로 적는다(`docs/WHY.md` W193, W195).
- **처음 켰을 때**: 에이전트가 그때마다 물을지, 묻지 않고 다 할지(풀 액세스)를 한 번 묻는다. 건너뛰면 묻는다(`docs/WHY.md` W150).
- **에이전트가 하나도 없으면**: 새 세션 카드가 그렇다고 하고, 어디를 찾아봤는지와 설치 방법(F1, 브라우저)을 보인다. PATH, `~\.local\bin`, npm, winget의 자리를 보고, battle을 켠 뒤에 바뀐 PATH도 읽는다(`docs/WHY.md` W151). 시작하지 못한 까닭은 카드에, 끝난 프로그램의 코드는 터미널 위의 줄에 적는다.
- **Claude Code의 상태**: 그 세션에만 주는 `--settings`의 훅으로 듣는다(`src/win/hook.rt`, `docs/WHY.md` W149).
- **세션끼리 편지**: 세션 안에서 `battle who`·`brief`·`read`·`tell`·`ask`·`reply`·`mail`·`start`·`close`·`watch`. 규칙과 파일은 Mac의 것 그대로다(`docs/TALK.md`). 다른 것은 누가 쓰는지 알아내는 법(W181), 쉬는 세션을 깨우는 법(W182), 데몬이 쉬는 법(W183)이다. `start --branch`는 Git for Windows가 있을 때 되고, 없으면 그렇다고 한다. `close`는 잃을 것이 없는 워크트리만 치운다(W184).

| 키 | 하는 일 |
|---|---|
| Ctrl+Tab, Ctrl+Shift+Tab | 아래 세션, 위 세션 |
| Ctrl+Shift+J | 기다리는 세션으로, 없으면 처음 자리로 |
| Ctrl+Shift+L | 리드로, 리드에서는 있던 곳으로. 없으면 시작한다 |
| Ctrl+Shift+K | 찾기: 도는 세션, 닫은 대화, 대화 속의 말. ↑↓, Enter로 가기, Esc나 같은 키로 닫기 |
| Ctrl+Shift+N | 새 세션. ↑↓ 폴더, Tab 프로그램, F2 더 보기, F3 프로바이더, F4 모델, F5 새 worktree인지(+에서 온 카드에만), Ctrl+O 찾아보기, Enter 시작 |
| Ctrl+Shift+R, Ctrl+Shift+W | 이름 바꾸기, 닫기(하던 일이 있으면 묻는다) |
| Ctrl+Shift+O | 끝났거나 끊긴 대화를 다시 열기 |
| Ctrl+, | 설정과 도움말. ↑↓ 줄, ←→ 바꾸기, Enter 누르기, Esc 닫기 |
| Ctrl+\+, Ctrl+-, Ctrl+0 | 터미널 글자를 크게, 작게, 처음 크기로. 다음에 켤 때도 그대로다 |
| Ctrl+Shift+C, Ctrl+Shift+V, Ctrl+Shift+A | 복사, 붙여넣기, 모두 고르기 |

줄에서 오른쪽 단추를 누르면 메뉴다. 나머지 키는 모두 프로그램의 것이다.

battle의 것은 `%LOCALAPPDATA%\battle`(`BATTLE_HOME`), 세션은 `%USERPROFILE%\.tarae`(`TARAE_HOME`)에 있다.

## 에이전트마다

2026-12-27에 만든 곳의 문서와 공개된 소스로 확인했다. **진짜로 돌려 본 것은 agy뿐이다.** Codex·OpenCode·pi는
로그인이 있어야 하고 남의 PC에 깔아야 해서 대역(`tools/win/stand-in/`)이 진짜와 같은 인자·환경·신호로 해 본 것이다.

진짜 agy 1.6.4로 Windows에서 본 것(2026-12-27, 최적화 빌드):

- 된다: 폴더를 믿느냐는 물음이 "기다림"으로 온다. 쉼에서 일하는 중, 끝으로 바뀐다(보낸 지 0.3초 안). 한글로 준 일. 편지(붙여넣기와 턴의 시작). `agy --continue`로 이어 가기.
- 못 보았다: 명령마다 허락을 묻는 물음(그 agy가 auto 모드였다), 새 세션 카드와 Ctrl+Shift+O의 창 쪽, 같은 폴더에 agy가 둘일 때의 거절. 이 셋은 대역으로만 보았다.

| | 찾는 곳(PATH 다음) | 상태 | 다시 열기 | 풀 액세스 |
|---|---|---|---|---|
| Codex | `%LOCALAPPDATA%\Programs\OpenAI\Codex\bin`, npm, winget | 스스로 말한다 | `codex resume`. 어느 대화인지는 사람이 고른다 | `--dangerously-bypass-approvals-and-sandbox` |
| agy | `%LOCALAPPDATA%\agy\bin`, winget | `AGY_CLI_OSC7501=on`을 주면 말한다 | `agy --continue`. 그 폴더의 마지막 대화다 | `--dangerously-skip-permissions` |
| OpenCode 2 | `~\.opencode\bin`, npm, winget | 스스로 말한다 | `--session 번호` | `--auto` |
| pi | `~\.pi\agent\bin`, npm, winget | `PI_PROGRAM_STATUS=1`을 주면 말한다 | `--session 번호` | 늘 묻지 않는다 |
| tongs | 없다 | | | |

- **tongs는 Windows 판이 없다.** 만든 곳이 "`shell` 도구와 MCP 서버가 Windows에서 되지 않는다"고 적었다. 나오면 `start.rt`의 `AGENTS`에 한 줄이다.
- 편지는 OpenCode와 pi에서는 battle의 플러그인으로 턴 사이에 가고, 쉴 때는 깨운다. Codex와 agy에는 붙여넣는다. Mac과 같다.
- 만든 곳이 아는 문제: agy는 신뢰 물음 뒤에 `-i`로 준 첫 일의 시작과 끝을 말하지 않는다(antigravity-cli #2317). pi는 옛 콘솔에서 전체 화면을 끝낼 때 죽는 일이 있다(`--tui-mode regular`).
- OpenCode 1은 battle이 줄 것이 없어서 아무것도 보태지 않고 연다. 상태도 모른다.
- npm이 까는 것은 `.cmd`라 cmd.exe가 줄을 한 번 더 읽는다. 타래가 인자마다 따옴표로 싸서 `& | < > ^ % " !`가 그대로 가고, 줄바꿈이 든 인자는 시작하지 않고 까닭을 말한다(`letters`의 `script`가 본다).
- 설치 문서: [Codex](https://learn.chatgpt.com/docs/codex/cli), [agy](https://antigravity.google/docs/getting-started), [OpenCode](https://opencode.ai/docs/).

## 다른 기계에서 부를 때

Mac의 battle은 `ssh`로 `battle bridge`(세션)와 `battle far WORD`(이 PC의 battle만 아는 것, `src/win/far.rt`)를 부른다. 2026-12-26에 이 Windows의
OpenSSH 9.5(기본 셸 PowerShell)를 우리 폴더의 설정으로 따로 띄워, 관만 있고 콘솔이 없는 채로 해 보았다.

- `about`·`folders`·`start`·`places`. 묻는 것은 표준 입력의 JSON, 답은 `BATTLE-FAR 1` 다음 줄의 JSON이다. UTF-8이고 줄 끝은 `\n` 그대로다.
  잘못이면 `{"error": …}`과 끝 코드 1. 저장소가 아닌 폴더의 `repo`는 null이고, `root`는 이름이 같은 저장소를 가르라고 덧붙인 칸이다.
  `folders`의 맨 위 `is_repo`는 거기서 워크트리를 만들 수 있는지다.
- `start`는 세션 안의 `battle start`와 같은 길(`launch.rt`)이다. 풀 액세스는 저쪽이 그렇다고 말할 때만이고(W185), 훅과 최근 폴더는 새 세션 카드와 같고, 열려 있는 창의 목록에도 저절로 보인다. ssh가 넣은
  환경 변수(`SSH_…`, `SHELL`, `HOME`, `USER`, `LOGNAME`, `PROMPT`)는 세션에 주지 않는다. 사람이 Windows에 정해 둔 것이면 준다.
  계정은 아직 없다고 말하고 거절한다. 목록에 보일 브랜치는 `git`을 띄우지 않고 `.git`을 읽는다.
- `post`·`open`·`brief`·`branch`·`pack ID`. Mac의 리드와 에이전트가 이 PC에 일을 맡기고(`battle start --on`), 편지를 주고받고, 브랜치를 가져가는
  (`battle fetch`) 길이다. 규칙과 칸은 `src/hosts/post.rt`와 `src/hosts/branch/plain.rt`가 정본이고 Mac과 같은 파일이다. `pack`은 git의 말을 그대로
  나르기만 한다. `about`의 `id`는 이 PC와 이 홈을 알아보는 16글자다. 여기서 다른 기계로 거는 것은 아직 없다(`docs/WHY.md` W189).
- ssh에서 그냥 `battle`을 치면 창을 열지 않고 그렇다고 말한다. 아무도 못 보는 창이 남기 때문이다.
- **데몬은 ssh가 끊겨도 산다.** ssh 서버는 띄운 것을 job에 묶고 끊길 때 끝내지만, 데몬은 그 job에서 나온다.
- **관리자 계정**: ssh가 처음 띄운 데몬은 보통 권한으로 낮춰서 띄운다(타래 0.1.1 뒤). 그래서 사람의 창도 붙는다. 다만 화면 없는 세션 0에
  남아서, 그 데몬의 세션에서 연 창(브라우저 따위)은 PC 화면에 보이지 않는다. PC에서 battle의 창을 먼저 열면 그렇지 않다.

## 확인하기

```bash
export WIN_HOST=<WSL의 ssh 주소> WIN_FOLDER=/mnt/c/<우리 폴더>     # 기계의 이름은 레포에 적지 않는다
BUILD=1 tools/win/run.sh src/win/main.rt      # 보내고, 거기서 b/battle.exe를 빌드한다
tools/win/window-check.sh                     # 시험과 그림. 1분 남짓. 그림은 out/window/
tools/win/tarae-check.sh                      # 데몬·keeper·CLI. 30초쯤
powershell -File tools\win\cost.ps1 -Seconds 60  # 그 PC에서 떠 있는 battle.exe들이 쓰는 CPU와 메모리. 창은 앞에 두고 가만히 둔다
tools/win/break-check.sh                      # 망가뜨리기: 상한 홈, 이상한 요청과 출력, 죽은 keeper, 새는 것. 1분 남짓
```

- Mac에서 먼저 알 수 있는 것: 베껴 쓰는 파일이 Windows에 없는 이름을 부르면 `tools/test.sh`가 진다(`tools/names.py windows`, `docs/WHY.md` W199). 타입과 메서드는 여기서 지어야 안다.
- `window-check.sh`의 `sessions`는 창에서 세션 둘을 열어 치고, 오가고, 데몬을 죽이고, 창을 죽인 뒤 다음 창에서 그대로인지 본다. 그사이 콘솔 창이
  뜨지 않았는지, 끝난 뒤 남은 프로그램이 없는지도 본다. `claude`는 대신하는 것(`tools/win/stand-in/`)이고 진짜는 부르지 않는다.
- `letters`의 `agents`는 다른 에이전트 넷의 대역으로 시작하는 인자와 환경, 상태, 플러그인이 부르는 훅, 프로바이더(키가 명령에도 파일에도 없는지)를 본다. 다시 열기는 `sessions`가 본다. `script`는 npm이 만드는 꼴의 `.cmd`에 명령처럼 생긴 인자를 준다.
- `letters`는 세션끼리의 편지를 본다(`tools/win/letters-check.py`): cmd·Git Bash·PowerShell 5에서 보내기, 붙여넣기, 훅으로 받기, 사람이 치거나 묻는 중일 때 기다리기,
  데몬이 다시 떠도 한 번만 가기, 세션을 열고 지켜보고 닫기, 워크트리, 리드(`lead`), 다른 기계가 맡긴 일과 그 편지, 브랜치 가져가기(`reached`).
- `far`는 다른 기계가 부르듯 관으로만 `battle far`를 부른다(`tools/win/far-check.py`). 열린 창에 그 세션이 보이는지는 `sessions`가 본다.
- `find`는 찾기를 본다: 키와 마우스, 닫은 대화와 그 말, 잘못 둔 자판, 기록 80MB를 읽는 동안의 글자 하나. 닫은 세션을 찾아 다시 여는 것은 `sessions`가 진짜 데몬과 `claude`의 대역으로 본다.
- 시험은 저마다 제 `TARAE_HOME`과 `BATTLE_HOME`을 준다. 안 주면 그 기계를 쓰는 사람의 세션을 건드린다.

**사람이 봐야 하는 것**: ssh로 들어가면 화면이 없는 세션이라 Direct2D가 창에 바로 그려 주지 않는다. 그래서 시험은 모두 메모리에 그려
창에 옮기는 길로 돌았고, 창은 포커스를 받은 적이 없다. 아직 아무도 보지 못한 것:
- 찾기의 칸에서 진짜 입력기로 한글을 조합하기. 시험의 창에는 입력기가 붙지 않아, 글자가 Enter보다 늦게 오는 것까지만 흉내 냈다. 볼 것: 조합 중인 음절로도 줄이 바뀌는가, 조합 중에 Enter 한 번으로 가는가, 칸이 비었을 때의 흐린 글.
- +를 누르고 진짜 입력기로 치던 음절이 새 세션에서 이어지는 것. 시험은 입력기의 알림만 흉내 냈다. 진짜 Claude Code의 화면이 띠 위로 올라간 모습도 보지 못했다.
- 제목 막대 없는 창(`docs/WHY.md` W157): 띠를 끌어 옮기기와 스냅, 최대화 단추에 올렸을 때의 스냅 배치, 띠의 오른쪽 단추 메뉴, 위쪽 끝을 끌어 키우기, 둥근 모서리와 그림자,
  숨는 작업 표시줄, 작업 표시줄과 Alt+Tab의 아이콘. 시험은 Windows에 무엇이라고 답하는지와 최대화한 자리까지만 본다.
- 그래픽 카드로 그리기, 크기를 바꿀 때의 깜빡임, 배율이 다른 화면 사이로 옮기기. 글자 칸(Windows의 EDIT)이 우리가 그린 것 위에 제대로 놓이는지.
- 진짜 입력기로 치는 한글, 후보 창의 자리, 한자 키, AltGr 자판, 진짜 클립보드, 글자 칸과 터미널 사이로 오가는 포커스.
- 오른쪽 단추의 메뉴, 찾아보기 창, 작업 표시줄의 깜빡임, `battle`을 두 번 열었을 때 먼저 연 창이 앞으로 오는 것.
- **진짜 Claude Code**: 훅이 불리는지, 상태가 맞는지, 쉬는 동안 온 편지로 차례가 시작되는지(`asyncRewake`), Esc 뒤에 "작업 중"이 남지 않는지.

## 아직 없는 것과 다른 것

- **설정**: 목록 위의 톱니나 Ctrl+,. 에이전트의 권한, 밝기, 글자 크기, 언어, 알림, 도움말(버그·바라는 것·메일·X)이 카드 하나에 있다. 누르는 대로 적용되고 저장된다. 도움말은 브라우저를 열 뿐이고 battle이 보내는 것은 없다. 버그 양식에는 battle의 판과 Windows의 빌드 번호가 미리 적힌다(`docs/WHY.md` W152).
- **프로바이더**: 설정의 [관리…]. 목록에서 ↑↓로 고르고 Enter로 고친다. F2 더하기, Ctrl+↑↓ 순서, Del 빼기(묻는다). 적는 카드에서는 Tab이 다음 칸, F2가 아는 서버, F3이 API다. 키는 변수의 이름만 적는다. 에이전트의 설정에 있는 서버도 보이고, battle은 그것을 고치지 않는다(`docs/WHY.md` W195).
- **알림**: 다른 창을 보는 동안 세션이 묻거나, 끝나거나, 벨이 울리면 작업 표시줄의 단추가 깜박이고 시스템 알림이 뜬다. 기다리는 세션의 수는 단추 위에 노란 표로 늘 있다. 알림을 누르면 그 세션으로 간다. 넷 다 설정에서 끈다(`docs/WHY.md` W153). 시험은 무엇을 부를지까지만 본다. 진짜 알림이 뜨는 모습은 화면 앞에서 사람이 봐야 한다.
- **링크**: 터미널의 주소나 링크에 마우스를 올리면 밑줄이 서고, 가장자리에 어디로 가는지 적힌다. Ctrl+클릭이 브라우저로 연다. http와 https만 연다(`docs/WHY.md` W155).
- **다시 열기**: 끝난 에이전트 세션의 줄, 행의 메뉴, Ctrl+Shift+O로 그 대화를 잇는다. 에이전트마다 잇는 말은 위의 표에 있다(`docs/WHY.md` W192). Windows를 다시 시작해서 끊긴 대화는 다음에 켤 때 "끊김" 행으로 돌아온다. 누르기 전에는 아무것도 시작하지 않는다(`docs/WHY.md` W154). PowerShell과 명령 프롬프트의 세션은 돌아오지 않는다.
- **기계와 일한 양, 한도**: 값은 `src/win/foot.rt`가 준다. CPU·메모리·디스크와 많이 쓰는 셋(`docs/WHY.md` W170), 세션마다 일한 양의 막대와 마지막 말(W171), Claude가 상태줄로 말한 한도(W172)다. 한도는 대역으로만 보았고 진짜 Claude Code로는 보지 않았다. 사람이 제 상태줄을 두었으면 한도에 닿았을 때만 안다.
- **찾기에 없는 것**: 그림·링크·파일, 말이 나온 자리로 가기(대화 화면이 없다), Codex·agy·OpenCode의 대화 속의 말, 스크린 리더에 고른 줄을 말하기. 이 판 전에 닫은 세션은 기록이 지워져서 나오지 않는다.
- 없다: 세션의 주소(`battle://session/62`, `docs/WHY.md` 214), 대화 화면, 폰, 계정 여럿, 업데이트, 할 일 목록(`battle task`), `battle config`.
- `docs/DESIGN.md`와 다른 곳: 끝난 세션이 지난 세션으로 가지 않고 닫을 때까지 목록에 남는다.
  닫을 때의 물음은 줄 옆이 아니라 터미널 가운데 위에 뜬다. 리드의 줄은 Mac과 같다(W186). 줄 옆의 카드에 맡긴 세션의 목록은 아직 없다.
  줄 옆의 카드에 한 일·커밋·쓰는 양이 없고, 맨 아래를 눌러도 자세한 창이 열리지 않는다(`docs/WHY.md` W161).
- **exe를 바꿔 넣기**: 데몬과 keeper가 같은 파일이라 세션이 하나라도 있으면 덮어쓸 수 없다. 이름을 바꾼 뒤 새 것을 넣으면 된다(Windows가
  막지 않는다). 돌던 세션은 옛 것으로 끝까지 간다.
- **가장 오래된 Windows**: 10의 1809. `CreatePseudoConsole`이 거기서 생겼다(Microsoft의 문서). 그보다 오래되면 battle이 그렇게 말하고 끝난다. 1809에서
  돌려 보지는 않았고, 이름을 바꿔 그 함수가 없는 것처럼 만들어 확인했다.
- **닿지 않는 네트워크 드라이브**: 새 세션 카드를 열 때와 목록에 브랜치를 적을 때 창의 스레드가 폴더를 본다. 끊긴 드라이브의 폴더가 있으면 창이
  잠깐 멈출 수 있다. 코드로 읽은 것이고 재지 않았다.
- **콘솔 창**: Windows 11 24H2부터는 뜨지 않는다. 그 전에는 처음 열 때 잠깐 보일 것이다(`docs/WHY.md` W148). 해 보지 않았다.

## 크기

2026-12-25, `OPT=1`(`-O3`, 2분), 세션 둘과 창 하나. 쓰는 메모리는 작업 집합이고, 잡은 것은 Windows가 약속한 양이다.

| | 쓰는 메모리 | 잡은 것 | 가만히 있을 때 |
|---|---|---|---|
| 창 | 47~50MB(메모리에 그릴 때) | 275MB | 30초에 0.08초 |
| 데몬 | 8~26MB(두 번 잼) | 116MB | 30초에 0.17~0.27초 |
| keeper 하나 | 7~9MB | 58~70MB | 없음 |

2026-12-26에 세션 여섯으로 다시 쟀다(`tools/win/window-check.sh idle`, `OPT=1`, NVIDIA 카드가 있는 기계, 화면 없는 ssh 세션이라 보이는 척한 창). 작업 집합은 51MB, 잡은 것은 177MB에서 150~161MB로 줄었다.

| 1분에 쓰는 프로세서 | battle의 몫 | 그래픽 드라이버의 몫 |
|---|---|---|
| 모두 쉴 때 | 57ms | 97ms |
| 하나가 일할 때 | 68ms | 97ms |
| 커서가 깜박일 때 | 139ms | 97ms |

- 몫은 스레드마다 쓴 사이클을 2.1GHz로 나눈 어림이다. 드라이버(`nvwgf2umx.dll`)는 우리가 아무것도 그리지 않아도 제 스레드 하나로 이만큼 쓴다. 카드 없이 그리면 없겠지만 해 보지 않았다.
- 잡은 것의 큰 몫은 스레드의 스택이다. 스물몇 개 가운데 열셋이 드라이버의 것이고, exe가 정한 만큼을 저마다 한꺼번에 잡는다. 8MB와 4MB짜리 덩어리 60MB쯤은 창을 만들 때 대부분 생기는데, 누구의 것인지는 가리지 않았다.

2026-12-30에 프로젝트의 +를 넣어 `battle.exe`(`OPT=1`)는 5,541,888바이트에서 5,812,224바이트가 됐다(+0.26MB). 초안의 규칙과 글, 띠, 카드의 worktree 줄의 값이다. 대역으로 누른 뒤 첫 그림까지 7~11ms, worktree를 만들고 세션이 설 때까지 0.6초다(시험의 `sessions`, 최적화하지 않은 판).

2026-12-30에 찾기(Ctrl+Shift+K)를 넣어 `battle.exe`(`OPT=1`)는 5,263,360바이트에서 5,537,792바이트가 됐다(+0.26MB). 찾는 규칙, 대화 기록을 읽는 것, 화면의 값이다. 줄 212개와 기록 80MB에서 글자 하나는 1.2ms, 가장 길 때 2.7ms다(시험의 `find`).

2026-12-27에 다른 에이전트와 프로바이더를 넣어 `battle.exe`(`OPT=1`)는 4,632,576바이트에서 5,033,984바이트가 됐다(+0.40MB). 프로바이더의 화면과 그사이 합친 것까지 넣으면 5,193,728바이트다. 그 앞의 것은 zip으로 2.05MB다. 편지·리드·워크트리·스킬이 들어오기 전에는 3,457,024바이트에 1.55MB였다. 쉬는 데몬과 keeper의 프로세서와 메모리는 앞뒤가 같다(세션 둘, 1분).

`battle.exe`는 2.5MB였고, 2026-12-26에는 2.97MB에 `far`가 0.04MB를 더해 3.01MB다. 창의 틀, 목록, 카드, 메뉴, 맨 아래를 넣어 3.04MB에서 3.44MB가 됐다. 그 앞뒤로 세션 하나를 띄우고 가만히 둔 창은 48.5MB에서 49.5MB, 30초에 프로세서 0에서 0.03~0.13초다(기계의 값을 읽는다. `breaker.exe rests`가 잰다). 기계의 값을 재는 것만 창 없이 3분 돌리면 프로세서 0.09초, 메모리 0.6MB였다. 데몬이 가만히 있을 때 쓰는 것은 1초에 한 번 모든 프로세스를 훑기 때문이다. job 하나에만 물으면 줄 것이다.

## 컴파일러

- Windows용은 [rattle-foundation/rattle](https://github.com/rattle-foundation/rattle) v0.1.0-preview.2의
  `rattle-x86_64-windows.zip`이다(sha256 `3322bc40…ec1a`, 소스 `af85f4ed9`). `tools/win/compiler.sh`가 받고, 해시가 다르면 거절한다.
  Mac용과 다른 배포라서 같은 소스를 둘 다 통과시켜야 한다.
- **점검한 것**(2026-12-25). 문제를 찾지 못했다. **다른 배포로 바꾸면 다시 한다.**
  - 우리 exe에 들어가는 라이브러리(`std` 폴더의 파일 28개)를 공개된 소스에서 다시 지었더니 한 바이트도 다르지 않았다. 다만 짓는 데 쓴 것이 바로
    그 컴파일러라, 컴파일러가 스스로 무엇을 숨겨 넣는지는 이것으로 알 수 없다.
  - `rattle.exe`와 `rattle_host.dll`이 들여오는 함수에 접속(`connect`·`WSASocketW`)도, 프로그램을 띄우는 것(`CreateProcess`)도, 레지스트리도 없다.
    `rattle_host.dll`은 `LoadLibraryA`와 `GetProcAddress`를 부르므로 목록에 없는 것을 부를 길은 있다. `ws2_32`에서는 이미 열린 소켓을 읽고 쓰는 것만 있다. 주소(`http…`)도 들어 있지 않다.
    `rattle.exe`에 글로 있는 `WSASocketW`는 링크할 수 있는 함수의 목록(`known_imports.rt`)이다. `rattle_host.dll`의 `advapi32`는 C 런타임이 이름으로 찾는 DLL의 목록으로 보이지만 확인하지는 않았다.
  - `battle.exe`가 들여오는 것은 `kernel32`·`ws2_32`·`bcryptprimitives`·`api-ms-win-core-synch`와 `KernelBase`의 둘이다. `ws2_32`는 타래의 AF_UNIX
    소켓 때문이다. 들어 있는 주소는 매니페스트의 이름(`schemas.microsoft.com`)과 버그를 알릴 곳뿐이어야 한다.
  - 짓는 스크립트(`windows.sh`, `build.ps1`)를 읽었다. `rattle_host.dll`은 고정된 `Cargo.lock`으로 Rust에서 짓는다. 배포를 짓는 CI와 증명(attestation)은 없고
    한 사람이 올린다. 컴파일러 자신은 더 앞선 컴파일러를 믿고 지은 것이라고 `BUILD-INFO.md`에 적혀 있다.
  - Windows Defender로 셋을 훑었고 나온 것이 없다.
  - 보지 않은 것: 53MB인 `rattle.exe`의 기계어 전체, 컴파일러를 처음부터 다시 짓기.
- x64만 만든다. `hello`는 131KB(`-O3`는 86KB). `-O3`는 `hello`도 30초, battle은 2분 걸린다.
- 링커는 정해진 목록의 Windows 함수만 받고, 거기에는 창·글자·ConPTY가 없다. 그래서 `GetProcAddress`와 `LoadLibraryExW` 둘만
  `--image`로 들여오고 나머지는 실행할 때 찾는다(`src/win/sys.rt`). 컴파일러를 고치지 않아도 된다.
  - `--image`에 진짜 `KernelBase.dll`을 주면 거절한다(데이터도 내보내서). 링커는 내보내기 표만 읽으므로
    `tools/win/implib.py`가 이름만 적힌 파일을 만들어 준다. **그 파일을 exe 옆에 두면 안 된다.** Windows가 진짜 대신 그것을 읽는다.
- `extern "win64" fn`은 Windows가 불러도 된다(창 프로시저로 확인). `extern "C"` 함수의 포인터는 안 된다.
- `NAME.windows.rt`가 `NAME.rt`를 대신한다. 뿌리 파일과 `#[path]`는 대신하지 않는다.
- Rattle은 표에 쓸 자리 256MB를 잡아 두고 Windows는 그것을 쓴 메모리로 센다. 그래서 `--table-space` 4MiB로
  링크한다. 넘치면 말없이 죽는다.
- **`--stack-size`는 Windows에서 아무 일도 하지 않는다**(2026-12-25, 1·2·4MiB로 링크해 머리말을 봤다). 머리말은 늘 8MiB를 통째로 잡으라고 하고, 본
  스레드와 Windows가 스스로 만드는 스레드가 그만큼 잡는다. 표준 라이브러리의 스레드도 크기를 말하지 않으면 8MiB다. 타래의 데몬은 1MiB라고 말한다.
  그래서 `tools/win/resources.py`가 머리말을 2MiB로 고친다. keeper가 59MB에서 26MB로, 창이 334MB에서 251MB로 줄었다(16MiB 표로 잰 것).
- 실제로 쓰는 것(가장 많았을 때): 창 108KB, 데몬의 스레드 448KB(127겹 JSON, `-O3`는 44KB), 표 424KB.
- `.rs`에서는 `target_os`가 어디서나 `linux`다. 그래서 타래는 `windows`라는 기능으로 가른다.
- `std::process::Command`는 아직 없다. 프로그램을 띄우는 것은 타래의 `sys::start`와 세션이다.
- 구조 해제 정보가 없다. 패닉은 `0xC000001D`로 끝난다.

## 남은 양

| 층 | 통과 | 남은 것 |
|---|---|---|
| 여울 | 고치지 않고 컴파일되고 돈다 | 없음 |
| 타래 | 데몬·keeper·CLI가 돈다. 데몬을 죽여도 세션이 산다. `tools/win/tarae-check.sh`가 확인한다 | 진짜 Claude Code, Windows 10, 다른 사용자 계정 |
| battle의 논리 | 목록·상태·세션에 붙기·데몬에 묻기는 Mac의 파일 그대로다(`tools/win/build.sh`가 복사한다) | `Command`를 부르는 것들: 워크트리, 계정, 되살리기 |
| battle의 화면(55파일, 4만 줄) | 창, 목록, 새 세션, 물음은 `src/win/`에 새로 썼다. 치수·색·말은 Mac의 것 | 대화 화면, 설정, 폰. 아래 "화면" |

줄 수는 파일에 AppKit을 부르는 줄이 하나라도 있는지로 나눈 어림이다.

## 순서

1. **타래의 `sys`** (끝남, 2026-12-25): 데몬과 keeper가 Windows에서 돌고, `battle run`·`ls`·`send`·`read`가 된다. 데몬을 죽여도 세션이 산다.
2. **창 하나** (끝남): Direct2D 창, 키보드, 한글 조합(IMM32), 스크롤, 고르기, 복사·붙여넣기.
3. **본체** (만들었고, 사람이 하루 써 보는 것이 남음): 1과 2를 이어 창에 진짜 세션이 보인다. 목록, 새 세션, 상태.
4. **나머지 화면**: 대화 화면, 폰 서버.
5. **베타**: `tools/win/release.sh`가 zip을 만들고 받은 사람처럼 써 본다. 판은 `VERSION.windows`. 올리는 것은 묻는다(`docs/WHY.md` W156).
6. **묶음**: 설치 파일, 서명, 업데이트.

## 화면

AppKit 호출을 Windows에서 흉내 내지 않는다. 그리기(`Canvas`)와 창의 사건을 두 쪽에 같은 모양으로 두고, 화면 파일에서 셈하는 부분을
떼어 낸다. 글자 칸, 메뉴, 파일 고르기는 저마다 그 시스템의 것을 쓴다. 치수와 색은 지금처럼 `src/theme.rt`에서만 온다.

## 기계에서 지킬 것

사용자가 쓰는 기계다. 우리 폴더 밖에 쓰지 않는다. 창을 띄우는 시험은 포커스를 뺏지 않는다(`WS_EX_NOACTIVATE`, 되도록 그림으로).
클립보드와 입력 언어를 바꾸지 않는다. 띄운 프로그램은 끝까지 정리한다.
