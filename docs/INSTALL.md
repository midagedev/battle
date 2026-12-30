# Installing, updating, removing · 설치, 바꾸기, 지우기

[English](#for-those-who-use-it) · [Windows](#on-windows) · [한국어](#쓰는-사람에게) · [Windows에서](#windows에서) · [battle을 만드는 사람에게](#묶고-설치하기)

## For those who use it

**First start.** Move battle to Applications before you open it. macOS runs a downloaded app that was never moved from a
temporary place (*app translocation*), and that place goes away with the app while your sessions go on. battle sees that, says so and ends.

**A new version.** battle doesn't look for one. On GitHub, *Watch → Custom → Releases* tells you.
With Homebrew it is `brew upgrade --cask battle` with battle closed. Without:

1. Quit battle. The sessions go on.
2. `/Applications/battle.app/Contents/MacOS/battle daemon stop`. The sessions still go on; only what watches them ends.
3. Put the new battle.app in place of the old one with the Finder, and open it. It finds the sessions again.

Don't copy a new executable *into* the old app: macOS then kills what runs from it.

**Removing it.** Under *Connect a Phone…* in the battle menu (the tab *Phone* of the settings), turn that off first, if it is on, so that Tailscale doesn't go on serving that address. End
the sessions or let the first command do it, which ends **every program in them**.

```bash
b=/Applications/battle.app/Contents/MacOS/battle
for it in ~/.tarae/sessions/*/; do "$b" kill "$(basename "$it")"; done
"$b" daemon stop
```

Then put battle.app in the Trash, and delete what is left:

| What | Where |
|---|---|
| Settings, themes, tasks, the allowed phones, the lead's notes, the link `bin/battle` | `~/Library/Application Support/battle` |
| Folders of additional Claude accounts | the same, `accounts/`. Log out first (`claude auth logout` in a session of that account): the login itself is in the Keychain, where `claude` put it |
| Sessions, letters between them, what it takes to bring them back | `~/.tarae` |
| Pictures that you pasted or sent from the phone, and small ones of what is in your conversations | `~/Library/Caches/battle` |
| What macOS notes for any app | `~/Library/Preferences/dev.midagedev.battle.plist`, `~/Library/Saved Application State/dev.midagedev.battle.savedState` |
| Permissions | `tccutil reset All dev.midagedev.battle`, and *System Settings → Notifications* |

**It stays, as it is yours:** worktrees that battle made, beside their repositories unless you chose another place (`git
worktree list` shows them), and your conversations in `~/.claude`. battle writes nothing into `~/.claude`, and has no login
item and nothing in LaunchAgents.

## On Windows

A beta, for Windows 11 on an x64 PC. The easiest is the [Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56): it installs battle, and Windows holds nothing back.

Without the Store, [battle-windows-x64.zip](https://github.com/midagedev/battle/releases/latest/download/battle-windows-x64.zip) has one program in it, and nothing gets installed.

1. Unzip it (right-click, *Extract All…*) and put `battle.exe` into a folder of your own, such as `C:\Users\you\Apps\battle`.
2. Open it. Windows doesn't know it yet, as the program in the zip isn't signed, so most likely it says **Windows protected your PC**, and the
   only button is *Don't run*. Click the words **More info**, and then the button **Run anyway**. It asks once for each version.
3. If the browser holds the file back because it isn't commonly downloaded, choose to keep it in the list of downloads.

To be sure that it is the file we made, compare `Get-FileHash battle-windows-x64.zip` in PowerShell with `SHA256SUMS` on the
[release page](https://github.com/midagedev/battle/releases/latest). Microsoft on [this warning](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

**If there is no *Run anyway*:**

- **Smart App Control is on.** It blocks unsigned apps, and Windows has no exception for a single one
  ([Microsoft on it](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)). *Windows Security → App & browser control → Smart App Control settings* shows whether it is on.
  We don't advise turning it off for battle: wait for the one in the Microsoft Store, which is signed.
- **The PC is managed** by a company or a school. Its rules decide, so ask those who look after it.

**A new version:** close all sessions and replace `battle.exe`. **Removing it:** the same, then delete it and the folders
`%LOCALAPPDATA%\battle` and `%USERPROFILE%\.tarae`.

## 쓰는 사람에게

**처음 열기.** 열기 전에 응용 프로그램 폴더로 옮깁니다. macOS는 받은 뒤 옮기지 않은 앱을 임시 자리에서 돌립니다(*app translocation*).
앱을 끄면 그 자리가 없어지는데 세션은 계속 돕니다. battle은 그런 자리에서 열리면 그렇게 말하고 끝납니다.

**새 판.** battle은 새 판이 있는지 찾아보지 않습니다. GitHub의 *Watch → Custom → Releases*가 알려 줍니다.
Homebrew로 깔았으면 battle을 끄고 `brew upgrade --cask battle`입니다. 아니면:

1. battle을 끕니다. 세션은 계속 돕니다.
2. `/Applications/battle.app/Contents/MacOS/battle daemon stop`. 세션은 여전히 돌고, 지켜보던 것만 끝납니다.
3. Finder에서 새 battle.app으로 바꿔 놓고 엽니다. 세션을 다시 찾습니다.

옛 앱 *안에* 새 실행 파일만 복사해 넣지 않습니다. macOS가 거기서 돌던 것을 죽입니다.

**지우기.** *폰 연결…* 을 켜 두었으면 먼저 battle에서 끕니다. 그래야 Tailscale이 그 주소를 계속 열어 두지 않습니다. 그다음 위의 영어 절에
있는 명령을 돌립니다. **세션에서 도는 프로그램이 모두 끝납니다.** battle.app을 휴지통에 넣고 위 표의 자리를 지웁니다: 설정·테마·일·
허락한 폰·더한 계정의 폴더(`~/Library/Application Support/battle`), 세션과 편지(`~/.tarae`), 붙여 넣은 그림과 대화의 작은 그림(`~/Library/Caches/battle`),
macOS가 적어 둔 것과 권한. 더한 계정은 먼저 그 계정의 세션에서 `claude auth logout`을 합니다. 로그인은 `claude`가 키체인에 둔 것입니다.

**남겨 둡니다. 사용자의 것입니다:** battle이 만든 worktree(따로 정하지 않았으면 저장소 옆)와 `~/.claude`의 대화. battle은 `~/.claude`에
아무것도 쓰지 않고, 로그인 항목도 LaunchAgents도 만들지 않습니다.

## Windows에서

베타입니다. x64 PC의 Windows 11에서 됩니다. [Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56)에서 받는 것이 가장 쉽습니다. 설치까지 되고, Windows가 막지 않습니다.

스토어를 쓰지 않으면 [battle-windows-x64.zip](https://github.com/midagedev/battle/releases/latest/download/battle-windows-x64.zip) 안에 프로그램 하나가 들어 있고, 설치 과정은 없습니다.

1. 압축을 풀고(오른쪽 단추, *압축 풀기*) `battle.exe`를 내 폴더(예: `C:\Users\나\Apps\battle`)에 넣습니다.
2. 엽니다. zip 안의 프로그램에는 서명이 없어서 **Windows의 PC 보호**라는 창이 뜰 수 있고, 단추는 *실행 안 함* 하나만 보입니다.
   글 끝의 **추가 정보**를 누르면 **실행** 단추가 나옵니다. 판마다 한 번 묻습니다.
3. 브라우저가 흔히 받지 않는 파일이라며 붙잡으면, 다운로드 목록에서 그 파일을 유지하도록 고릅니다.

우리가 만든 파일이 맞는지는 PowerShell의 `Get-FileHash battle-windows-x64.zip`과 [릴리스 페이지](https://github.com/midagedev/battle/releases/latest)의
`SHA256SUMS`를 견주면 압니다. [이 경고에 대한 Microsoft의 설명](https://learn.microsoft.com/ko-kr/windows/apps/package-and-deploy/smartscreen-reputation).

***실행* 단추가 없으면:**

- **스마트 앱 컨트롤이 켜져 있습니다.** 서명 없는 앱을 막고, 앱 하나만 예외로 둘 수 없습니다([Microsoft의 설명](https://support.microsoft.com/ko-kr/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)).
  *Windows 보안 → 앱 및 브라우저 컨트롤 → 스마트 앱 컨트롤 설정*에서 켜져 있는지 봅니다. battle 때문에 끄는 것은 권하지 않습니다.
  서명이 붙는 Microsoft Store 판을 기다려 주세요.
- **회사나 학교가 관리하는 PC입니다.** 그곳의 규칙이 정하니 관리하는 사람에게 묻습니다.

**새 판:** 세션을 모두 닫고 `battle.exe`를 바꿔 넣습니다. **지우기:** 세션을 모두 닫고 그 파일과 `%LOCALAPPDATA%\battle`,
`%USERPROFILE%\.tarae` 폴더를 지웁니다.

# 묶고 설치하기

```bash
tools/bundle.sh                       # out/battle.app. 시험용 "battle dev"
OPT=1 tools/bundle.sh --install       # 최적화해서 ~/Applications에 놓는다
OPT=1 tools/bundle.sh --install 폴더  # 다른 자리에
tools/smoke.sh 묶음.app               # 저장소도 컴파일러도 git도 네트워크도 없는 것처럼 하고 써 본다
```

서명은 ad-hoc이다(`SIGN=이름`으로 키체인의 신원을 쓴다). 이 Mac에서 만들어 이 Mac에서 쓰는 용도다. 다른 Mac에 내려받게 하는 것은
`tools/release.sh`이다. 판은 `VERSION`, 어느 커밋인지는 `Info.plist`의
`BattleCommit`·`BattleTaraeCommit`·`BattleYeoulCommit`에 있다(뒤의 `+`는 커밋 안 한 변경이 있었다는 뜻).

설치판과 내놓을 판은 hardened runtime으로 서명한다. 매일 쓰는 것과 남이 받는 것이 같아야 먼저 걸린다. 앱의 코드에는 예외가 필요 없고,
세션 안의 프로그램이 다른 앱·마이크·카메라를 쓰려면 있어야 하는 셋만 `resources/battle.entitlements`에 있다. `out/`의 시험판은 켜지
않는다: `heap`·`vmmap`·`lldb`가 들여다볼 수 없게 된다(`HARDEN=1`이면 켠다).

## battle 안에서 battle을 만들 때

`--install` 없이 만든 묶음은 이름이 "battle dev", 식별자가 `dev.midagedev.battle.dev`이고, `open`이나 Finder로 열면 세션과 설정을
`/tmp/battle-dev-*`에 따로 둔다(`LSEnvironment`). 설치판은 `out/`에 사본을 남기지 않는다. 그래서 저장소에서 `tools/build.sh`,
`tools/test.sh`, `tools/drive.sh`, `tools/bundle.sh`를 돌려도 설치한 판의 데몬·세션·설정에 닿지 않는다.

**battle의 세션 안에서는 `TARAE_HOME`이 이미 설치판의 것이다.** 데몬이 넣는다. 그래서 `out/battle`이나 `out/<예제>`를 스크립트 없이
직접 부르면 설치판의 데몬에 닿는다. 직접 부를 때는 `TARAE_HOME=/tmp/짧은이름 BATTLE_HOME=/tmp/짧은이름/settings`를 앞에 붙인다.

## 새것으로 바꾸기

실행 파일 하나가 앱·데몬·keeper·명령줄을 다 한다. 도는 것들은 자기가 시작한 파일로 끝까지 간다.

1. `tools/bundle.sh --install`. 새 묶음을 같은 디스크의 숨은 폴더에 만들어 서명을 확인한 뒤, 이름을 한 번에 맞바꾼다. 켜져 있는 앱과
   세션은 그대로 돈다.
2. battle을 끈다. 세션은 산다.
3. `~/Applications/battle.app/Contents/MacOS/battle daemon stop`. 옛 데몬이 끝난다. 세션은 keeper가 쥐고 있어서 산다.
4. battle을 연다. 새 데몬이 떠서 세션을 다시 찾는다.

3을 빼도 된다: 판이 다르면 새 앱이 조용한 때에 데몬을 바꾼다(`docs/WHY.md` 292). `VERSION`이 같은 개발 빌드끼리는 타래의 커밋이 같으면 구별하지 못하니 3을 한다. 이미 돌던 세션의 keeper는 그 세션이 끝날 때까지 옛것이다.

**실행 파일을 제자리에서 덮어쓰지 않는다**(`cp 새것 battle.app/Contents/MacOS/battle`). 서명이 맞지 않게 되어 새로 뜨는 것이 죽고,
돌던 것도 죽을 수 있다. 그렇게 됐으면 1을 다시 하면 고쳐진다.

**데몬이 도는 동안 앱을 옮기거나 지우지 않는다.** 돌던 세션은 괜찮지만, 데몬이 keeper를 띄울 파일을 찾지 못해 새 세션이
`No such file or directory`로 실패한다. 옮긴 뒤에는 `daemon stop`을 하고 새 자리의 앱을 연다.

## 2026-12-23에 해 본 것

macOS 27.2에서, 임시 폴더에 설치한 `BACKGROUND=1` 묶음으로 했다. `examples/bundle.rt`가 들어가 앞으로 나오지 않는 것만 다르다.

| 한 일 | 결과 |
|---|---|
| `open -g`로 띄움 | 앞에 있던 앱이 그대로 앞에 있다. 데몬과 keeper는 시스템의 앱 목록에 없다 |
| 앱을 죽이고 다시 염 | 데몬·keeper·세션이 살고, 다시 붙는다 |
| 세션이 도는 중에 최적화한 새 묶음으로 바꿈 | 옛 앱·데몬·keeper가 옛 파일로 계속 돌고, 세션에 글자가 들어간다 |
| 그 뒤 옛 데몬으로 새 세션 | 같은 경로에 있는 새 파일이 keeper로 뜬다. 잘 돈다 |
| `daemon stop` | 새 데몬이 옛 keeper와 새 keeper의 세션을 모두 찾는다 |
| 묶음을 치우고 새 세션 | 실패한다. 제자리에 돌려놓으면 된다 |
| 설치판의 세션 안에서 빌드·시험·`drive.sh`·묶기 | 설치판의 데몬(같은 pid)·세션·설정 파일이 그대로다 |
| 그 세션에서 `out/drive`를 직접 부름 | **설치판에 세션이 생겼다.** 위의 주의가 이것이다 |
| 저장소의 묶음을 설치판 옆에서 염 | 자기 데몬을 따로 띄운다 |
| 제자리에서 덮어씀 | 돌던 것은 몇 초 동안 살아 있었다. 새 keeper는 뜨지 못했다. 다시 설치하니 고쳐졌다 |

해 보지 않은 것: `~/Applications`에 진짜로 설치하기, 문서 폴더 같은 권한 창, macOS 27이 아닌 것(`Info.plist`에는 15.0부터라고
적혀 있다). ad-hoc 서명은 빌드마다 신원이 바뀌므로 새로 설치하면 권한을 다시 물을 수 있다(추측).

## 아이콘

`resources/icon.py`가 크기마다 따로 그린다. 고친 뒤:

```bash
mkdir -p out/battle.iconset && python3 -I resources/icon.py out/battle.iconset
iconutil -c icns out/battle.iconset -o resources/battle.icns
python3 -I resources/pack-icon.py resources/battle.icns    # 점은 그대로, 크기는 291 → 163KB
```
