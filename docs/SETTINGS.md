# 설정과 테마

글자, 테마, 화면, 단축키, 알림을 사람도 에이전트도 바꿀 수 있다. 사람은 설정 화면(⌘,)에서, 에이전트는 `battle config`와 `battle theme`으로 바꾼다. 파일을 고쳐도 된다.

## 원칙

1. **표 하나에서 모두 나온다.** 설정마다 이름, 종류, 기본값, 범위, 묶음, 한 줄 설명, 누가 바꿀 수 있나가 `src/options.rt`의 표 한 줄이다. 설정 화면, `battle config`, 오류 문장, 스킬 안내가
   이 표에서 나온다. 표에 없는 이름은 코드가 읽을 수 없다.
2. **파일이 정본이다.** `settings.txt`와 `themes/*.theme`. 화면도 CLI도 사람의 편집기도 같은 파일을 고치고, 켜진 앱은 바로 따라 바뀐다. 다시 켜야 하는 설정을 만들지 않는다.
3. **바꾼 것이 보이고 되돌아온다.** 기본값과 다른 줄은 굵고 "기본값으로"가 붙는다. 누가 언제 바꿨는지 남고, 한 번에 되돌린다. `claude`가 바꾸면 화면이 그렇게 말한다.
4. **보면서 고친다.** 설정은 따로 뜨는 창이 아니라 터미널 자리에 열린다. 왼쪽의 진짜 목록과 위의 견본이 고치는 대로 바뀐다. "저장"과 "적용"은 없다.
5. **설정은 늘리기 쉽고 줄이기 어렵다.** 더하려면 누가 왜 바꾸는지 한 줄로 적는다. 못 적으면 기본값을 잘 고르는 쪽이 답이다.

## 범위

| 묶음 | 설정 |
|---|---|
| 글자 | `font.name` 글꼴 · `font.korean` 한글 글꼴 · `font.size` · `font.weight` 굵기 · `font.leading` 줄 간격(%) · `font.tracking` 자간(pt) · `font.korean.width` 한글이 두 칸을 채우는 만큼 · `font.ligatures` 합자 |
| 색과 테마 | `theme.mode` Mac을 따라·밝게·어둡게 · `theme.light` · `theme.dark` · `theme.contrast` · `theme.ask` 기다림의 색 |
| 화면 | `language` 언어(system·en·ko) · `screen.pad` 여백(8) · `cursor.shape` · `cursor.blink` · `sidebar.width` 목록의 너비(280) · `sidebar.resting` 쉬는 세션을 맨 아래 한 줄로, 또는 저장소마다 · `sidebar.bars` 일한 양 막대 · `tiles.dim` 뒤의 타일을 가라앉히는 정도(0~0.6, 기본 0.35) · `tiles.motion` 뒤의 타일 흐름/멈춤 · `copy.tidy` 복사할 때 다듬기(기본 켬) · `screen.motion` 새로 기다릴 때의 움직임 |
| 키보드 | `option.left` · `option.right` · `key.*` 단축키(겹치면 말한다). 타일은 `key.tiles`(⌘\) · `key.tiles.go`(`cmd+alt+arrow`) · `key.tiles.move`(`cmd+alt+shift+arrow`) · `key.tiles.undo`(⌥⌘Z)이고, `arrow`는 화살표 넷을 뜻한다. 집중은 `key.focus`(⇧⌘F) · `hints` ⌘를 누르고 있으면 단축키 보기(기본 켬) |
| 알림 | `notify.question` 물음 · `notify.done` 끝남 · `notify.bell` 벨 · `notify.badge` 배지 · `notify.phone.done` 폰에 끝남도(기본 끔) · `notify.phone.quiet` Mac 앞에서는 폰 조용히 |
| 세션 | `worktree.folder` worktree 자리 · `worktree.disposable` 지워도 되는 폴더 · `session.limits` 내 상태줄과 함께 한도 보기(기본 끔. 직접 만든 상태줄이 없으면 꺼져 있어도 목록 맨 아래에 한도가 보인다) · `session.full-access` 풀 액세스(기본 끔. 켜면 새 세션·되살린 세션·폰·리드가 묻지 않고 돈다) |
| 리소스 · 폰 · 리드 | `load.slow` · `phone.on` · `meta.model` · `meta.account` · `lead.wake`. 저절로 하는 것은 모두 기본이 꺼짐 |

이름만 있고 아직 듣지 않는 것: `font.list` · `key.new` · `key.find` · `key.next` · `key.lead` · `key.past` · `key.terminal` · `key.terminal.keep` · `notify.sound` · `session.program` · `session.model` ·
`session.folder` · `session.rest`. `battle config --all`이 지금 것을 모두 보인다.

글자의 범위와 기본값은 `src/letters.rt`에 있다: 크기 6~72(13), 굵기 100~900(400, 그 글꼴에 있는 것 가운데 가까운 것), 줄 간격 90~200%(124, 글꼴 자신의 높이에 대한 값), 자간 -2~8pt(0, 장치 픽셀로 맞춘다),
한글 폭 70~100%(기본 90). 줄이 낮으면 한글은 잘리지 않는 데까지만 커진다. 고정폭이 아닌 글꼴은 `font.name`에 쓸 수 없다. `font.ligatures`는 기본이 꺼짐이고 자간이 0일 때만 된다.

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
                                       show <이름> · import <파일> [이름]. 되돌리기는 battle config undo
battle look out.png [--theme …] [font.size=14 …]      견본을 그림으로. 저장하지 않고 본다
```

- **`battle look`이 핵심이다.** Claude가 바꾼 결과를 눈으로 보고 고칠 수 있다. "좀 더 촘촘하게"를 숫자로 옮긴 뒤 그림으로 확인한다. 앱이 꺼져 있어도 된다. 세션의 내용은 그림에 넣지 않는다(견본 글만). 진짜 화면을 뜨는 길은 두지 않았고, 청하면 사람이 직접 찍으라고 말한다.
- 틀리면 다음에 칠 것을 말한다: 비슷한 이름, 받는 범위, 이 Mac에 있는 글꼴.
- **에이전트가 바꿀 수 없는 것**: 표에 `사람만`으로 적힌 것. 폰 켜기, 저절로 깨우기·늦추기, 계정, 실행할 프로그램과 인자, 풀 액세스. 세션 안에서 치면 거절하고, 설정 화면의 어디인지 말한다.
  `worktree.disposable`(물어보지 않고 지워도 되는 폴더)도 사람만이다. `phone.on`은 켜는 데 할 일이 더 있어 화면에서만 바꾼다.
  이것은 실수를 막는 것이지 보안의 벽이 아니다. 파일은 여전히 그 사용자의 것이다.

- 끝나는 코드: 0 됨 · 1 파일 · 3 그 뒤에 바뀌어 되돌리지 않음 · 4 사람만 · 5 아직 안 됨 · 64 잘못 씀 · 65 없는 이름이나 틀린 값.

## 코드에서

- 읽기: `options::FONT_SIZE.get()`, `NOTIFY_BELL.is_on()`. 화면에서 바꾸기: `.set(…)`, 기본값으로: `.reset()`. 화면의 이어진 조작은 1분 안이면 한 묶음이 된다.
- 새 설정은 `src/options.rt`의 표에 한 줄. 표에 이름만 있고 효과가 아직 없으면 `ready: false`이고 CLI가 `not in this version of battle yet`이라며 받지 않는다. 효과를 만들면 그것을 지우고
  `app.rt`의 `follow`에 바뀌었을 때 할 일을 더한다.
- 제목·설명·묶음·고르는 말은 `(영어, 한국어)` 쌍이다. 화면은 `options::said(it.title)`로 읽는다. 받는 값과 틀린 까닭(`accepts`, `check`)도 앱에서는 앱의 언어로 나온다.
  `battle config`가 내는 글은 늘 영어다. 설정을 찾는 것은 두 언어 모두로 된다.
- 앱만 기억하는 것(최근 폴더, 리드의 세션, 폰의 포트)은 같은 파일의 `Memory`다. `battle config`에도 되돌리기에도 없다.
- 켜진 앱은 kqueue로 파일과 폴더, 링크가 가리키는 곳을 본다. 읽기는 메모리에서 한다. 앱이 아닌 프로세스는 읽을 때마다 파일이 그대로인지만 묻는다.

## 설정 화면

`src/settings_view.rt`. ⌘,나 메뉴 battle → 설정…으로 터미널 자리에 열린다. 타일을 보고 있으면 맨 윗줄 아래를 모두 덮는다. esc나 ⌘,로 닫으면 보던 세션에 키보드가 돌아가고, 목록에서 세션을 고르거나 ⌘J로 가도 닫힌다.
열려 있는 동안 뒤의 프로그램은 아무것도 듣지 못한다.

- **처음에는 자주 바꾸는 여덟만**: 글자 크기, 글꼴, 밝기, 밝을 때와 어두울 때의 테마, 언어, 물음과 끝남의 알림(`common()`). 그 아래에 풀 액세스, 계정과 폰의 창을 여는 단추, 나머지는 묶음마다 접혀 있고
  몇 개인지(바꾼 것이 있으면 몇 개를 바꿨는지) 적혀 있다. 편 묶음은 앱이 켜져 있는 동안 기억한다.
- **표에서 저절로 나온다.** 표에 줄을 더하면 그 묶음에 나타난다. `ready: false`와 `By::Screen`은 나오지 않고, `notify.phone.*`은 폰이 켜져 있을 때만 나온다.
- 위의 견본에는 한글·영문·숫자, diff, 헷갈리는 글자(0O 1lI)가 있고, 굴려도 그 자리에 있다. 진짜 세션의 글은 넣지 않는다.
- 수는 칸과 위아래 단추다. 칸에서 화살표로 한 칸씩, 숫자를 쳐서 Enter. 안 되는 값이면 까닭이 그 아래에 뜨고 설정은 그대로다. esc는 치던 것을 먼저 버린다.
- 테마는 그 테마의 색으로 그린 작은 그림이다. 사람이 만든 것도 함께 나온다. 글꼴의 목록은 처음 펼 때 읽는다(이 Mac의 글꼴을 모두 열어 보아 0.2~0.5초).
- 기본값과 다른 줄은 제목이 굵고 "기본값: 13 pt"가 붙는다. 누르면 돌아간다. 설정의 이름(`font.size`)이 줄 끝에 옅게 있어 화면에서 본 것을 그대로 Claude에게 말할 수 있다.
- 에이전트나 명령줄이 준 값이면 "세션 7번이 바꿈 · 3분 전"과 "되돌리기"가 붙는다. 그때 함께 바꾼 것을 모두 되돌리고, 그 뒤에 또 바뀐 것이 있으면 이 줄만 되돌린다.
- 찾는 칸은 열 때 키보드를 갖는다. 다른 곳에서도 글자를 치면 그 칸으로 간다. 두 언어의 제목과 설명, 묶음, 파일에 쓰는 이름에서 찾고, 한글은 조합하는 동안에도 찾는다(`find::has`).
- Tab이 모든 것을 차례로 지나고, 가려진 것은 굴러 나온다. 컨트롤은 AppKit의 것이고 저마다 설정의 제목이 이름으로 붙어 있다.
