# 설정과 테마

글자, 테마, 화면, 단축키, 알림을 사람도 에이전트도 바꿀 수 있다. 사람은 설정 화면(⌘,)에서, 에이전트는 `battle config`와 `battle theme`으로 바꾼다. 파일을 고쳐도 된다.

## 원칙

1. **표 하나에서 모두 나온다.** 설정마다 이름, 종류, 기본값, 범위, 묶음, 한 줄 설명, 누가 바꿀 수 있나가 `src/options.rt`의 표 한 줄이다. 설정 화면, `battle config`, 오류 문장, 스킬 안내가
   이 표에서 나온다. 표에 없는 이름은 코드가 읽을 수 없다.
2. **파일이 정본이다.** `settings.txt`와 `themes/*.theme`. 화면도 CLI도 사람의 편집기도 같은 파일을 고치고, 켜진 앱은 바로 따라 바뀐다. 다시 켜야 하는 설정을 만들지 않는다.
3. **바꾼 것이 보이고 되돌아온다.** 기본값과 다른 줄에는 "기본값으로"가 붙는다(포인터나 키보드가 그 줄에 있을 때. 단축키는 늘). 누가 언제 바꿨는지 남고, 한 번에 되돌린다. `claude`가 바꾸면 화면이 그렇게 말한다.
4. **보면서 고친다.** 설정은 따로 뜨는 창이 아니라 터미널 자리에 열린다. 왼쪽의 진짜 목록과 위의 견본이 고치는 대로 바뀐다. "저장"과 "적용"은 없다.
5. **설정은 늘리기 쉽고 줄이기 어렵다.** 더하려면 누가 왜 바꾸는지 한 줄로 적는다. 못 적으면 기본값을 잘 고르는 쪽이 답이다.

## 범위

| 묶음 | 설정 |
|---|---|
| 글자 | `font.name` 글꼴(여럿이면 쉼표로, 차례대로) · `font.korean` 0.2.0까지의 한글 글꼴 · `font.size` · `font.weight` 굵기 · `font.leading` 줄 간격(%) · `font.tracking` 자간(pt) · `font.korean.width` 한글이 두 칸을 채우는 만큼 · `font.ligatures` 합자 |
| 색과 테마 | `theme.mode` Mac을 따라·밝게·어둡게 · `theme.light` · `theme.dark` · `theme.contrast` · `theme.ask` 기다림의 색 |
| 화면 | `language` 언어(system과 아홉 언어의 코드. 그 아래 줄이 번역을 고치자는 양식을 연다) · `screen.pad` 여백(8) · `cursor.shape` · `cursor.blink` · `sidebar.width` 목록의 너비(280) · `sidebar.resting` 쉬는 세션을 맨 아래 한 줄로, 또는 저장소마다 · `sidebar.bars` 일한 양 막대 · `chat.side` 대화의 자리(above·left·right) · `chat.terminal` 지난 대화를 읽을 때 터미널을 제자리에(stays) 또는 함께 내려가게(goes) · `copy.tidy` 복사할 때 다듬기(기본 켬) · `terminal.tells` 눌러서 돌린 명령의 결과를 부탁한 에이전트에게 알리기(기본 켬) · `screen.motion` 새로 기다릴 때의 움직임 |
| 키보드 | `option.left` · `option.right` · `key.*` 단축키(아래) · `hints` ⌘를 누르고 있으면 단축키 보기(기본 켬) · `typing.ahead` 다른 기계의 세션에서 줄이 느리면 친 글자를 답이 오기 전에 보이기(기본 켬. `docs/WHY.md` 189) |
| 알림 | `notify.question` 물음 · `notify.done` 끝남 · `notify.bell` 벨 · `notify.badge` 배지 · `notify.phone.done` 폰에 끝남도(기본 끔) · `notify.phone.quiet` Mac 앞에서는 폰 조용히 |
| 세션 | `session.most` 세션 최대 수(기본 8, 0이면 제한 없음. 이만큼 열려 있으면 하나 더 시작할 때 묻고, 에이전트는 열지 못한다. 사람만 바꾼다) · `worktree.folder` worktree 자리 · `worktree.disposable` 지워도 되는 폴더 · `session.limits` 내 상태줄과 함께 한도 보기(기본 끔. 직접 만든 상태줄이 없으면 꺼져 있어도 목록 맨 아래에 한도가 보인다) · `session.full-access` 풀 액세스(기본 끔. 켜면 새 세션·되살린 세션·폰·리드가 묻지 않고 돈다) |
| 계정 | `account.claude` · `account.codex` 새 세션의 기본 계정(비우면 원래 로그인. 별칭이나 이메일로 적어도 된다. 사람만) |
| 리소스 · 폰 · 리드 | `load.slow` · `phone.on` · `voice.send` · `voice.again` · `voice.stop` 폰에서 말로 쓸 때 보내기·지우기·멈추기가 되는 말(쉼표로 여럿. 그 말만 따로 했을 때만 듣는다. 비우면 없다. 사람만) · `meta.agent` 리드의 에이전트(`claude` · `pi` · `opencode`. 사람만) · `meta.model` Claude일 때의 모델 · `meta.model.pi` · `meta.model.opencode`(`프로바이더/모델`. 비우면 그 프로그램의 설정대로) · `meta.account`(비우면 Claude의 기본 계정) · `lead.wake`. 저절로 하는 것은 모두 기본이 꺼짐 |

이름만 있고 아직 듣지 않는 것: `font.list` · `notify.sound`. `battle config --all`이 지금 것을 모두 보인다.

없앤 이름: `session.program` · `session.model` · `session.folder` · `session.rest`(0.1.2까지 이름만 있고 한 일이 없다), `tiles.*` · `key.tiles*`(타일을 뺐다). 파일에 있어도 오류가 아니고 그대로 남는다. `battle config`가 예전 설정이라고 말한다(`options::GONE`).

**단축키**: `key.new`(⌘N) · `key.close`(⌘W) · `key.past`(⇧⌘T) · `key.terminal`(⌘T) · `key.terminal.keep`(⌃⇧`) · `key.next`(⌘J) · `key.find`(⌘K) · `key.lead`(⇧⌘L) · `key.back`(⌘Y) · `key.up`(⌘↑) · `key.down`(⌘↓) ·
`key.move`(⌥⇧⌘↑↓) · `key.focus`(⇧⌘F) · `key.chat`(⇧⌘C) · `key.chat.find`(⌘F) · `key.copy.plain`(⌥⌘C) · `key.phone`(⇧⌘P). `cmd+shift+f`처럼 적고, 글자는 미국 자판의 자리다. `none`이면 키가 없다. `key.move`의 `arrow`는 위아래 화살표다.
⌘가 꼭 들고, ⌘C나 ⌘Q처럼 굳은 키는 받지 않는다. 다른 것이 쓰는 키면 하나도 바꾸지 않고 누가 쓰는지 말한다. 옮기려면 한 번에 적는다: `battle config key.focus cmd+j key.next none`.
규칙은 `docs/design/window.md`의 "단축키", 표는 `src/chords.rt`에 있다.

글자의 범위와 기본값은 `src/letters.rt`에 있다: 크기 6~72(13), 굵기 100~900(400, 그 글꼴에 있는 것 가운데 가까운 것), 줄 간격 90~200%(124, 글꼴 자신의 높이에 대한 값), 자간 -2~8pt(0, 장치 픽셀로 맞춘다),
한글 폭 70~100%(기본 90). 줄이 낮으면 한글은 잘리지 않는 데까지만 커진다. `font.ligatures`는 기본이 꺼짐이고 자간이 0일 때만 된다.

**글꼴의 목록**(`src/fonts.rt`, `letters::fonts`): `font.name = JetBrains Mono, D2Coding, Symbols Nerd Font`. 글자마다 그 글자가 있는 첫 글꼴로 그리고, 없으면 Mac이 고른다. 칸의 크기·줄 높이·기준선은 첫 글꼴의 것이다. 첫 글꼴은 고정폭이어야 하고 아니면 쓰지 않는다. 이름에 쉼표가 있으면 따옴표로 싼다.
두 칸짜리 이모지는 목록의 기호 글꼴이 아니라 Mac의 색 있는 것으로 그린다. 이 Mac에 없는 글꼴은 건너뛰고(맨 앞이면 다음 고정폭이 칸을 정한다) 파일은 그대로 둔다. 새로 적는 이름이 없는 글꼴이면 `battle config`가 어느 것인지 말하고 받지 않는다.
`font.korean`이 있으면 한글·한자·가나만 목록보다 먼저 그 글꼴에 묻는다. 0.2.0과 같은 그림이다. 화면은 그것을 목록의 둘째로 보이고, 다음에 목록을 바꿀 때 `font.name`으로 옮기며 `font.korean`을 지운다(한 번에 되돌아간다). 앞선 글꼴에도 한글이 있으면 차례만으로는 같은 뜻이 안 되므로, 그 글꼴을 직접 옮길 때까지 `font.korean`을 남긴다.

**바꾸지 못하게 두는 것**: 상태마다의 뜻(노랑 = 기다림), 간격 하나하나, 창의 배치. 바꿀 수 있으면 가이드가 무너지고 물어보는 화면마다 달라진다.

## 테마

- **글 파일 하나**: `themes/<이름>.theme`. 줄은 `background = #1a1c1c`, `foreground = …`, `palette = 0=#…`으로 Ghostty와 같은 이름을 쓴다. 이미 나와 있는 Ghostty 테마 파일을 그대로 넣을 수 있다.
- **껍데기의 색은 적지 않아도 된다.** 터미널의 바탕과 대비에서 계산한다(`docs/DESIGN.md` 4장). 적으면 그 값을 쓴다: `battle.list`, `battle.ask` 등.
- **처음 담는 것 일곱**: 먹(기본 어두움) · 쪽 · 솔 · 팥 · 종이(기본 밝음) · 안개 · 또렷(대비 최고). 색은 OKLCH에서 계산해 모두 같은 밝기와 대비다. 파일과 설정의 이름은 ink · indigo · pine · adzuki · paper · mist · sharp이고 한국어 이름도 받는다. 값은 `src/themes.rt`(먹과 종이는 `src/theme.rt`)에 있고, `docs/themes/first.json`은 옛 초안이다.
  담긴 것은 고칠 수 없고, 고치면 베낀 것이 생긴다.
- `theme.mode`가 Mac을 따르면 테마가 둘이다. 화면은 "어두울 때"와 "밝을 때" 두 묶음으로 보여 각각 고른다.
- 대비가 모자란 테마도 쓸 수 있다. 껍데기의 글자는 battle이 대비를 지키고, 테마의 색은 손대지 않고 어디가 모자란지만 말한다(`battle theme check`).
- **`theme.contrast`**(기본 3)는 그릴 때 글자를 바탕에서 적어도 이만큼 띄운다. 프로그램이 스스로 고른 색에도 듣는다. 상자와 블록 문자는 그림이라 그대로다. 1이면 끈다.
- 틀린 줄은 줄 번호와 까닭을 말하고 나머지는 쓴다. `background`나 `foreground`가 없으면 못 쓰고, 그때는 먹이나 종이로 보인다. 파일이 바뀌면 켜진 앱이 따라간다.
- **`theme.ask`**는 부르는 띠, "기다림" 글자, 그 위의 글자까지 바꾼다. 비우면 테마의 색이다. 어느 색을 골라도 글자가 4.5:1을 넘게 계산한다.
- 프로그램이 배경색을 물으면(OSC 10·11) 지금 테마로 답하고, 바뀌면 알린다(DEC 2031). 밝은 테마에서 에이전트가 어두운 색을 쓰지 않게. 답도 알림도 타래가 한다: 앱은 켜질 때와 바뀔 때 색을 넘길 뿐이다(`docs/WHY.md` 25).

## CLI

```
battle config                          바꾼 것만. --all 이면 전부, --json
battle config font.leading             지금 값, 기본값, 범위, 설명
battle config font.leading 112 font.tracking -0.2     여럿을 한 번에. 하나라도 틀리면 하나도 안 바뀐다
battle config --unset font.leading
battle config undo [번호]              마지막에 바꾼 묶음을. 그 뒤에 또 바뀐 것이 있으면 덮지 않고 말한다
battle config log                      언제 누가(화면·CLI·세션 번호) 무엇을. 50묶음까지, settings.history에
battle theme                           목록 · use <이름> · new <이름> [--from <이름>] · set <이름> background=#101f1a · check <이름>
battle theme roll [dark|light [번호]]    아무도 만들지 않은 테마를 굴린다. 같은 번호는 늘 같은 테마다. 남기려면 battle theme new <이름> --from dice-dark
                                       show <이름> · import <파일> [이름]. 되돌리기는 battle config undo
battle look out.png [--theme …] [font.size=14 …]      견본을 그림으로. 저장하지 않고 본다
```

- **`battle look`이 핵심이다.** Claude가 바꾼 결과를 눈으로 보고 고칠 수 있다. "좀 더 촘촘하게"를 숫자로 옮긴 뒤 그림으로 확인한다. 앱이 꺼져 있어도 된다. 세션의 내용은 그림에 넣지 않는다(견본 글만). 진짜 화면을 뜨는 길은 두지 않았고, 청하면 사람이 직접 찍으라고 말한다.
- 틀리면 다음에 칠 것을 말한다: 비슷한 이름, 받는 범위, 이 Mac에 있는 글꼴.
- **에이전트가 바꿀 수 없는 것**: 표에 `사람만`으로 적힌 것. 폰 켜기, 저절로 깨우기·늦추기, 계정, 실행할 프로그램과 인자, 풀 액세스, 말로 보내는 낱말. 세션 안에서 치면 거절하고, 설정 화면의 어디인지 말한다.
  `worktree.disposable`(물어보지 않고 지워도 되는 폴더)도 사람만이다. `phone.on`은 켜는 데 할 일이 더 있어 화면에서만 바꾼다.
  이것은 실수를 막는 것이지 보안의 벽이 아니다. 파일은 여전히 그 사용자의 것이다.
- 끝나는 코드: 0 됨 · 1 파일 · 3 그 뒤에 바뀌어 되돌리지 않음 · 4 사람만 · 5 아직 안 됨 · 64 잘못 씀 · 65 없는 이름이나 틀린 값.

## 코드에서

- 읽기: `options::FONT_SIZE.get()`, `NOTIFY_BELL.is_on()`. 화면에서 바꾸기: `.set(…)`, 기본값으로: `.reset()`. 화면의 이어진 조작은 1분 안이면 한 묶음이 된다.
- 새 설정은 `src/options.rt`의 표에 한 줄. 표에 이름만 있고 효과가 아직 없으면 `ready: false`이고 CLI가 `not in this version of battle yet`이라며 받지 않는다. 효과를 만들면 그것을 지우고
  `app.rt`의 `follow`에 바뀌었을 때 할 일을 더한다.
- 제목·설명·묶음·고르는 말은 `word!("영어")`다. 화면은 `it.title.said()`로 읽는다. 받는 값과 틀린 까닭(`accepts`, `check`)도 앱에서는 앱의 언어로 나온다.
  `battle config`가 내는 글은 늘 영어다. 설정을 찾는 것은 두 언어 모두로 된다.
- 앱만 기억하는 것(최근 폴더와 거기서 worktree를 껐는지, 리드의 세션, 폰의 포트)은 같은 파일의 `Memory`다. `battle config`에도 되돌리기에도 없다.
- 켜진 앱은 kqueue로 파일과 폴더, 링크가 가리키는 곳을 본다. 읽기는 메모리에서 한다. 앱이 아닌 프로세스는 읽을 때마다 파일이 그대로인지만 묻는다.

## 설정 화면

`src/settings_view.rt`. ⌘,나 메뉴 battle → 설정…으로 연다. esc나 ⌘,로 닫으면 보던 세션에 키보드가 돌아가고, 목록에서 세션을 고르거나 ⌘J로 가도 닫힌다.
열려 있는 동안 뒤의 프로그램은 아무것도 듣지 못한다.

- **탭 여덟**: 모양 · 단축키 · 알림 · 세션 · 계정 · 프로바이더 · 기계 · 폰. 마지막에 보던 탭에서 열린다. 접힌 묶음은 없다.
- 무엇이 어느 탭의 어느 묶음에 있고 어느 줄이 설명을 갖는지는 `content()` 한 곳에 있다. 이름과 글은 표에서 온다. **표에 줄을 더하면 `content()`에도 넣는다.** 빠지면 시험이 말한다
  (일부러 뺀 것은 시험의 `FILE_ONLY`: `sidebar.width`는 끌어서 정하고, `screen.motion`은 Mac의 "동작 줄이기"가 먼저다. 파일과 `battle config`에서는 듣는다). `ready: false`는 나오지 않고, `notify.phone.*`은 폰이 켜져 있을 때만 나온다.
- **폰 탭은 `src/phone_tab.rt`가 만든다.** 쪽은 자리만 준다: `open(settled)`이 뷰를, `lay(x, 폭)`이 높이를, `keys()`가 Tab의 차례를 준다. ⇧⌘P와 메뉴의 "폰 연결…"은 이 탭을 연다.
- **계정 탭은 `src/account_tab.rt`가 같은 길로 만든다**(`settings_view.rt`의 `OWN`). 메뉴의 "계정…"은 이 탭을 연다. `account.claude`와 `account.codex`는 거기서 "기본으로"가 정하고, 이름으로 찾으면 메뉴로도 고른다.
- **프로바이더 탭은 `src/provider_tab.rt`가 같은 길로 만든다.** 읽고 쓰는 것은 모두 그 파일의 표 `Ways`를 거친다. drive는 거기에 가짜를 넣는다(`pretend`).
- **기계 탭은 `src/host_tab.rt`가 같은 길로 만든다.** 등록은 `hosts.txt`에 있고 `hosts.rt`가 읽고 쓴다. "에이전트가 여기에 일을 맡겨도 됨"은 거기의 `lead = yes`이고, 사람만 켠다. 찾은 기계는 `hosts/found.rt`(Tailscale)와 `hosts/ssh.rt`(ssh 설정)가 말한다. 기계마다의 계정·프로바이더·숫자는 `hosts/whose.rt`가 메모리에만 두고 파일에 적지 않는다. 무엇이 막았는지 가르는 곳은 `hosts/ssh.rt`의 `trouble` 하나이고, 할 일의 말은 `host_tab::trouble_words`다. drive는 `Ways`에 가짜를 넣는다(`host_tab`, `new_page_far`). `host_hands`는 넣지 않고 등록부터 세션까지 진짜로 간다.
- macOS가 알림을 막았는지는 알림 탭을 열 때와 앱으로 돌아올 때 묻는다(`notify::look_up`). 허락을 청하지는 않는다. 시스템 설정에서 풀고 돌아오면 다시 켜지 않아도 알림이 간다.
- 위의 견본에는 한글·영문·숫자, diff, 헷갈리는 글자(0O 1lI)가 있고, 굴려도 그 자리에 있다(모양 탭). 진짜 세션의 글은 넣지 않는다.
- 수는 − 칸 + 이다. 칸에서 화살표로 한 칸씩, 숫자를 쳐서 Enter. 안 되는 값이면 까닭이 그 아래에 뜨고 설정은 그대로다. esc는 치던 것을 먼저 버린다.
- 테마는 그 테마의 색으로 그린 작은 그림이다. 사람이 만든 것도 함께 나온다. 글꼴의 목록은 처음 펼 때 읽는다(이 Mac의 글꼴을 모두 열어 보아 0.2~0.5초).
- 설정의 이름(`font.size`)은 포인터나 키보드가 그 줄에 있을 때 "기본값으로"와 함께 보여서, 화면에서 본 것을 그대로 Claude에게 말할 수 있다.
- 에이전트나 명령줄이 준 값이면 "세션 7번이 바꿈 · 3분 전"과 "되돌리기"가 붙는다. 그때 함께 바꾼 것을 모두 되돌리고, 그 뒤에 또 바뀐 것이 있으면 이 줄만 되돌린다.
- 어디서든 글자를 치면 찾는 칸으로 간다. 모든 탭에서 찾는다: 두 언어의 제목과 설명, 묶음과 탭의 이름, 파일에 쓰는 이름. 한글은 조합하는 동안에도 찾는다(`find::has`).
- Tab이 모든 것을 차례로 지나고, 가려진 것은 굴러 나온다. 컨트롤은 AppKit의 것에 그림만 입힌 것이고(`src/knob.rt`) 저마다 설정의 제목이 이름으로 붙어 있다.
