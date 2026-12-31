# 왜 이렇게 정했나

battle이 화면과 동작을 정한 까닭. 규칙은 `docs/DESIGN.md`에 있고, 여기에는 **무엇을 믿고 정했고, 무엇이 보이면 바꿀지**를 적는다.
이론은 결정을 꾸미려고 뒤에 붙이지 않는다. 근거가 없으면 없다고 적는다.

## 쓰는 법

- 하나에 다섯 줄: **정한 것 / 까닭 / 근거 / 버린 것 / 바꿀 때**. "바꿀 때"를 못 쓰면 아직 정한 것이 아니다.
- 근거의 세기:

| 표시 | 뜻 |
|---|---|
| **실험** | 되풀이된 실험이나 메타분석. 원문을 열어 봤다 |
| **연구 하나** | 하나뿐이거나 상황이 battle과 다르다 |
| **지침** | W3C, Apple 등이 권하는 것 |
| **앞선 앱** | 다른 앱이 해 보고 남긴 말 |
| **써 봄** | 만드는 동안 날마다 써 보거나, 시안을 눌러 보고 고른 것 |
| **잰 것** | 우리가 잰 값 |
| **추론** | 우리 생각. 아직 확인하지 않았다 |

- 대괄호 번호는 `docs/ref/attention.md` 맨 끝의 출처다. 초록만 읽은 것은 "초록만"이라고 적고, 어긋나는 연구도 함께 적는다.
- 출처는 원문을 연 것만, URL과 함께. 자세한 것은 `docs/ref/`에 두고 여기서는 가리킨다.
- 결정이 뒤집히면 지우지 않고 "바뀜: 날짜, 까닭"을 단다. 그것이 제일 쓸모 있는 기록이다.
- 화면이나 동작의 규칙을 `DESIGN.md`나 `docs/design/`에 더하거나 바꾸는 커밋은 여기도 함께 고친다.
- 본문은 주제마다 `docs/why/`의 파일 하나에 번호 순으로 있고, 여기에는 번호와 지금의 결정 한 줄만 있다. 새 결정은 다음 번호로 본문을 쓰고 아래 표에 한 줄을 더한다. 번호는 바꾸거나 다시 쓰지 않는다. 코드가 번호로 가리킨다.
- 뒤집힌 결정은 가장 나중 번호에 이야기를 두고, 앞의 번호에서는 그것을 가리킨다. 어떻게 만들었는지는 git에 있으니 적지 않는다.

## 주제

- [부르기와 내 차례](why/attention.md): 19개
- [목록과 프로젝트](why/list.md): 17개
- [새 세션](why/new-session.md): 20개
- [대화](why/chat.md): 10개
- [터미널](why/terminal.md): 20개
- [찾기](why/find.md): 12개
- [폰](why/phone.md): 54개
- [다른 기계와 Linux](why/hosts.md): 25개
- [에이전트와 계정](why/agents.md): 23개
- [색, 움직임, 창, 설정, 언어](why/look.md): 26개
- [빌드, 크기, 릴리스](why/work.md): 20개
- [Windows](why/windows.md): 46개

## 찾아보기

| 번호 | 지금의 결정 | 본문 |
|---|---|---|
| 1 | 꽉 찬 노랑은 하나뿐이고, 갈 때까지 옮겨 가지 않는다 | [attention](why/attention.md) |
| 2 | 없앰(88). 뒤의 타일을 가라앉히던 규칙 | [look](why/look.md) |
| 3 | 세션은 저절로 자리를 옮기지 않는다 | [list](why/list.md) |
| 4 | 키보드로 한 일은 0ms, 움직이는 것은 앱이 하는 말뿐 | [look](why/look.md) |
| 5 | 할 일 칸이 없다. 목록에 오른 것은 저절로 내려간다 | [attention](why/attention.md) |
| 6 | 기다리는 세션이 생겨도 화면을 바꾸지 않는다 | [attention](why/attention.md) |
| 7 | 점수·연속 기록·순위가 없다 | [attention](why/attention.md) |
| 8 | 5분 넘게 떠났던 세션은 내 마지막 말을 보인다 | [attention](why/attention.md) |
| 9 | 봐 둔 물음은 "봄 7분"으로 남고 다시 부르지 않는다 | [attention](why/attention.md) |
| 10 | 없앰(88). 뒤의 타일을 멈추던 설정 | [look](why/look.md) |
| 11 | 지난 시간은 거친 숫자로 적고 초를 세지 않는다 | [list](why/list.md) |
| 12 | ⌘T의 셸은 아래에 나누어 열리고, 닫으면 없다 | [terminal](why/terminal.md) |
| 13 | 시트와 따로 뜨는 창 대신 쪽, 치는 칸, 줄 안의 물음 | [look](why/look.md) |
| 14 | 세션의 줄은 모두 두 줄, 같은 높이다 | [list](why/list.md) |
| 15 | 한도는 본 만큼만 말하고, 사용자의 상태줄은 그대로 둔다 | [agents](why/agents.md) |
| 16 | 모르는 되살리는 명령은 읽고 하나씩 돌린다 | [find](why/find.md) |
| 17 | 글은 13pt, 줄 간격 124%, 한글 폭 90%. 여백은 8(29) | [terminal](why/terminal.md) |
| 18 | 글자는 바탕과 적어도 3:1 | [terminal](why/terminal.md) |
| 19 | 커서는 네모, 10초쯤 깜박이고 멈춘다 | [terminal](why/terminal.md) |
| 20 | 없앰(88). 타일을 끌어 옮기던 규칙 | [look](why/look.md) |
| 21 | 제목 막대가 없고, 맨 위 행도 터미널의 것이다 | [look](why/look.md) |
| 22 | 풀 액세스는 사람이 한 번 고른다. 처음 값은 끄기 | [agents](why/agents.md) |
| 23 | 뒤집힘(177). 여러 기계 대신 그 Mac을 어디서나 연다 | [hosts](why/hosts.md) |
| 24 | 마우스가 목록 위에 있으면 줄을 붙들고, 기다림은 끝에서 말한다 | [list](why/list.md) |
| 25 | 배경색을 묻는 프로그램에는 타래가 답한다 | [terminal](why/terminal.md) |
| 26 | 물음은 뜻이 적힌 큰 단추로 답한다 | [phone](why/phone.md) |
| 27 | 쓰는 칸의 Enter는 줄바꿈, 마우스가 있으면 보내기 | [phone](why/phone.md) |
| 28 | 폰 알림은 Apple을 거치는 것만 권한다 | [phone](why/phone.md) |
| 29 | 목록에서 글자까지 20: 띠 8, 사이 12, 여백 8 | [terminal](why/terminal.md) |
| 30 | 방금 고른 뒤 목록 위의 휠은 터미널로 간다 | [list](why/list.md) |
| 31 | 메트릭은 따로 뜨는 창, 빌드 결과 지우기는 늘 한 번 묻는다 | [work](why/work.md) |
| 32 | 뒤집힘(42). 고른 줄의 왼쪽 막대 | [list](why/list.md) |
| 33 | 닫기는 한 번에: 프로그램, worktree, 줄. 지금 규칙은 94 | [list](why/list.md) |
| 34 | 프로젝트의 경계는 선, 시간은 같은 자리에서 끝난다 | [list](why/list.md) |
| 35 | 바뀜(42·43·69). 돌아왔을 때 내 말을 가장 눈에 띄게 | [attention](why/attention.md) |
| 36 | 폰은 여울의 wasm이 그리는 진짜 터미널을 보인다 | [phone](why/phone.md) |
| 37 | 자리가 안 바뀌는 키 줄, 바로 칠 때 마지막 음절은 폰에 남는다 | [phone](why/phone.md) |
| 38 | 바로 친 키는 묻고 있지 않을 때만 들어간다 | [phone](why/phone.md) |
| 39 | 빌드 결과는 git이 무시하고 git의 파일이 없는 폴더뿐이다 | [work](why/work.md) |
| 40 | 튄 것은 양으로 보고, 앱의 창이 가려져도 잰다 | [work](why/work.md) |
| 41 | 메트릭 창의 설명은 떠 있지 않고 시간 줄이 말한다 | [work](why/work.md) |
| 42 | 왼쪽 막대로 강조하지 않고, 돌아왔을 때의 말은 맨 아래에 | [attention](why/attention.md) |
| 43 | 돌아왔을 때의 띠는 15초 뒤에 접히고 고리가 시간을 말한다 | [attention](why/attention.md) |
| 44 | 링크는 그냥 눌러도 열린다 | [terminal](why/terminal.md) |
| 45 | 뒤집힘(301). 새 세션은 이름만 묻는다 | [new-session](why/new-session.md) |
| 46 | 프로그램마다 다른 것은 표 하나에, 모르는 칸은 비운다 | [agents](why/agents.md) |
| 47 | 맡긴 일은 창 없이 `battle task`로만 본다 | [agents](why/agents.md) |
| 48 | 바뀜(226). 영어와 한국어를 코드에 나란히 적던 규칙 | [look](why/look.md) |
| 49 | 매일 쓰는 설치판과 남이 받는 판은 같은 서명을 쓴다 | [work](why/work.md) |
| 50 | 새 판이 있는지 앱이 묻지 않는다 | [work](why/work.md) |
| 51 | 임시 사본에서 열리면 창 대신 옮기라고 말한다 | [work](why/work.md) |
| 52 | 폰은 세션의 크기를 빌리고, 타래가 되돌린다 | [phone](why/phone.md) |
| 53 | 폰의 터미널 엔진은 실행 파일에 있고, 색은 Mac을 따른다 | [phone](why/phone.md) |
| 54 | 폰의 링크는 폰에서만 열린다 | [phone](why/phone.md) |
| 55 | 그림 파일의 이름을 누르면 폰에서 크게 보인다 | [phone](why/phone.md) |
| 56 | 목록의 순서는 사람만 바꾸고 표식으로 기억한다 | [list](why/list.md) |
| 57 | 마우스가 닿으면 면이 반응하고, 0.35초 머물면 카드가 뜬다 | [list](why/list.md) |
| 58 | ⌘를 0.35초 누르고 있으면 단축키가 제자리에 뜬다 | [look](why/look.md) |
| 59 | 폰의 화면은 터미널의 것: 위 30, 아래 44만 남긴다 | [phone](why/phone.md) |
| 60 | 터미널 속 그림은 자리만 먼저 가고, 보일 때 간다 | [phone](why/phone.md) |
| 61 | "마지막 말" 화면이 없다. 대화 화면은 138에서 넣었다 | [phone](why/phone.md) |
| 62 | 폰의 페이지는 어디서 왔든 열리고, 막히면 다시 연다 | [phone](why/phone.md) |
| 63 | 두 손가락은 연 그림만 키우고, 글자 크기는 ⋯ 안에 있다 | [phone](why/phone.md) |
| 64 | 더 갈 곳이 없으면 ⌘J는 하던 세션으로 돌아간다 | [attention](why/attention.md) |
| 65 | 이름만 나온 그림도 빈칸에 작게 먼저 보인다 | [phone](why/phone.md) |
| 66 | 홈 화면의 앱은 브라우저의 연결을 넘겨받는다 | [phone](why/phone.md) |
| 67 | ⌘C는 쓰인 글을 주고, 애매하면 화면 그대로다 | [terminal](why/terminal.md) |
| 68 | 세션의 이름과 Claude 대화의 이름은 하나다 | [agents](why/agents.md) |
| 69 | 돌아왔을 때의 띠에는 사람 말만 나온다 | [attention](why/attention.md) |
| 70 | 맨 위 메뉴는 뜻으로 묶고, 세션은 이름으로 부른다 | [look](why/look.md) |
| 71 | 폰의 누름은 마우스를 듣는 프로그램에 한 번만 간다 | [phone](why/phone.md) |
| 72 | 폰에서도 셸을 연다. 세션 하나로 목록에 남는다 | [phone](why/phone.md) |
| 73 | 목록 맨 아래는 일을 계속할 여유를 말한다. 모양은 125 | [agents](why/agents.md) |
| 74 | 폰에서 닫는다. worktree는 폰에서 지우지 않는다 | [phone](why/phone.md) |
| 75 | 어두운 테마의 바탕은 밝기 0.24다 | [look](why/look.md) |
| 76 | 다시 연 세션은 못 본 첫 줄에서 시작한다 | [phone](why/phone.md) |
| 77 | 폰의 사진은 Mac에 다시 그려 두고 경로로 건넨다 | [phone](why/phone.md) |
| 78 | ⌘,는 터미널 자리에 설정을 연다. 짜임은 115 | [look](why/look.md) |
| 79 | 집중하는 동안 아무것도 부르지 않고, 목록도 없다 | [attention](why/attention.md) |
| 80 | 미루기는 둘뿐: 지금 세션이 끝나면, 30분 뒤 | [attention](why/attention.md) |
| 81 | 벌여 놓은 일은 사람이 열 때만 하나씩 보여 준다 | [attention](why/attention.md) |
| 82 | VoiceOver에 먼저 말하는 것은 기다림뿐이다 | [look](why/look.md) |
| 83 | 쓰는 칸은 iOS가 자판 위에 세우고, 모자란 만큼만 채운다 | [phone](why/phone.md) |
| 84 | 바뀜(125). 도는 계정마다 한도 한 줄 | [agents](why/agents.md) |
| 85 | 사용량의 창은 본 것만 그리고, 옮기는 길을 두지 않는다 | [agents](why/agents.md) |
| 86 | 지난 줄은 브라우저가 굴리고, 페이지는 자리만 듣는다 | [phone](why/phone.md) |
| 87 | 뒤집힘(177). 다른 기계에서 에이전트를 돌리지 않는다 | [hosts](why/hosts.md) |
| 88 | 목록 하나, 터미널 하나. 타일을 없앴다 | [look](why/look.md) |
| 89 | 처음 켜면 진짜 새 세션의 쪽이 열린다 | [new-session](why/new-session.md) |
| 90 | 테마의 맨 끝은 누를 때마다 새로 굴리는 주사위다 | [look](why/look.md) |
| 91 | 최대 8개. 넘길 때 시작 단추 아래에서 사람에게 묻고 에이전트는 거절한다. 다시 여는 것은 묻지 않는다 | [attention](why/attention.md) |
| 92 | 둘째 줄은 마지막에 나온 말이다 | [list](why/list.md) |
| 93 | 왼쪽에는 굵은 세션 이름만, 프로젝트는 오른쪽에 작게 | [list](why/list.md) |
| 94 | 새 worktree에서 시작하고, 닫기는 바로, 남은 것은 맡아 둔다 | [list](why/list.md) |
| 95 | 리드는 일하지 않는다. 무엇을 할지 알아보는 것도 맡긴다 | [agents](why/agents.md) |
| 96 | 계정은 이메일로 부르고 별칭은 원할 때만. 남에게 이메일은 안 말한다 | [agents](why/agents.md) |
| 97 | 프로그램마다 기본 계정 하나. 폴더에서 고른 것이 먼저다 | [agents](why/agents.md) |
| 98 | Codex도 계정을 여럿: 설정은 잇고, 로그인과 대화는 계정마다 | [agents](why/agents.md) |
| 99 | agy의 한도는 agy 자신의 명령에 묻는다. 5분에 한 번까지 | [agents](why/agents.md) |
| 105 | 단축키는 표 하나에 있고 모두 바꿀 수 있다. ⌘가 꼭 든다 | [look](why/look.md) |
| 115 | 설정은 탭이고 접힌 것이 없다. 지금 탭은 여덟이다 | [look](why/look.md) |
| 116 | 아무 일도 하지 않는 설정은 없앤다. 옛 이름은 오류가 아니다 | [look](why/look.md) |
| 117 | 폰은 창이 아니라 설정의 탭이다. 위험은 경고창이 먼저 말한다 | [look](why/look.md) |
| 118 | macOS가 알림을 막고 있으면 알림 탭의 맨 위가 말한다 | [attention](why/attention.md) |
| 119 | 겹치는 단축키는 그 줄에서 옮긴다. 찾는 칸은 단축키도 듣는다 | [look](why/look.md) |
| 120 | 설정의 쪽에서는 글꼴 스무딩을 끈다 | [look](why/look.md) |
| 121 | 계정은 설정의 탭이고, 가끔 하는 것은 줄 끝의 "…"에 있다 | [agents](why/agents.md) |
| 125 | 목록 아래: 보는 계정은 이름과 막대, 다른 계정은 도넛 | [list](why/list.md) |
| 130 | 가지에서는 고친 것이 닿는 시험만, 전체는 합친 뒤와 릴리스 때 | [work](why/work.md) |
| 131 | 도는 대화를 다른 계정으로 잇는 것은 사람이 고를 때만 | [agents](why/agents.md) |
| 132 | 글꼴은 차례가 있는 목록 하나. 글자마다 가진 첫 글꼴이 그린다 | [terminal](why/terminal.md) |
| 133 | 폰에서 영상·글·코드·HTML도 연다. 표 하나에 파일 하나 | [phone](why/phone.md) |
| 134 | 세션이 말한 파일은 ⌘로 누르면 기본 앱으로 연다 | [terminal](why/terminal.md) |
| 135 | 최적화 빌드는 링크 앞뒤로 우리 도구가 줄이고, 증명한 것만 싣는다 | [work](why/work.md) |
| 136 | 목록과 표는 라이브러리 대신 타래의 짧은 것을 쓴다 | [work](why/work.md) |
| 137 | 간 것이 확인되면 ✎ 쓰기가 잠깐 ✓ 보냄이 된다 | [phone](why/phone.md) |
| 138 | 폰에서 세션은 대화로 열리고, 아래 절반은 진짜 터미널이다 | [chat](why/chat.md) |
| 139 | Mac에서도 대화가 터미널 위에 있고, 경계는 사람이 끈다 | [chat](why/chat.md) |
| 140 | 폰의 영상은 "저장"으로 공유 시트를 거쳐 사진 앱에 넣는다 | [phone](why/phone.md) |
| 141 | 소개 사이트는 battle처럼 행동한다: 노란 줄 하나가 옮겨 간다 | [work](why/work.md) |
| 142 | 대화와 터미널을 함께 보이는 30초 세로 영상 | [work](why/work.md) |
| 143 | 폰에서 마크다운은 그려서 열고, Mermaid는 누른 뒤에만 받는다 | [phone](why/phone.md) |
| 144 | 굴릴 때 터미널이 제자리일지 함께 내려갈지는 사람이 고른다 | [chat](why/chat.md) |
| 145 | 밖에서 끊긴 세션은 "끊김"이라 하고 그 줄에서 다시 연다 | [list](why/list.md) |
| 146 | 대화의 그림은 크게, 자르지 않는다. 바탕은 터미널보다 조금 어둡다 | [chat](why/chat.md) |
| 147 | 폰의 목록은 Mac과 같은 말을 하고 같은 때(하루) 접는다 | [phone](why/phone.md) |
| 148 | 폰의 첫 화면은 지금 나를 부르는 것에 답하는 곳이다 | [phone](why/phone.md) |
| 157 | 세션끼리 주고받은 편지는 대화에 카드로 선다 | [chat](why/chat.md) |
| 158 | 물음의 시계가 지난 시간만큼만 움직였으면 같은 화면이다 | [phone](why/phone.md) |
| 159 | 사진은 쓰는 칸 위에 서고, 보낸 뒤에는 대화에 그림으로 나온다 | [phone](why/phone.md) |
| 160 | 폰에서는 도는지 멈췄는지를 글로 말한다 | [phone](why/phone.md) |
| 161 | 폰에서는 터미널이 보이면 거기에 바로 친다 | [phone](why/phone.md) |
| 162 | 바로 칠 때는 지난번 높이로 화면이 자판과 함께 올라간다 | [phone](why/phone.md) |
| 163 | 바로 칠지 칸에 쓸지는 폰마다. 사진 뒤에는 눌러 자판을 부른다 | [phone](why/phone.md) |
| 164 | 맨 위에 그리지 않는 띠를 두어 iOS 26의 흐림을 막는다 | [phone](why/phone.md) |
| 165 | 키 줄: 왼쪽은 battle의 기능, 오른쪽은 자판의 키. 때마다 다르다 | [phone](why/phone.md) |
| 166 | 폰에서 여닫는 데 기다림이 없고, 막대 셋은 빼꼼 내다본다 | [phone](why/phone.md) |
| 167 | 일하는 줄의 마지막 막대 하나만 천천히 오르내린다 | [phone](why/phone.md) |
| 168 | 보낸 파일은 대화에 있고, 이름은 에이전트가 있던 폴더에서도 찾는다 | [chat](why/chat.md) |
| 169 | 세션마다 묶음을 따로 두고, macOS가 끝낸 것은 그렇게 말한다 | [list](why/list.md) |
| 170 | 프로바이더는 battle에 한 번 적고, 키는 변수의 이름만 적는다 | [agents](why/agents.md) |
| 171 | pi는 battle이 주는 작은 확장으로 Claude처럼 편지를 받는다 | [agents](why/agents.md) |
| 172 | OpenCode 2는 제 서버로 띄우고, 대화는 데이터베이스를 읽기만 한다 | [agents](why/agents.md) |
| 173 | tongs의 풀 액세스는 샌드박스까지 끈다. 아니면 답장을 못 한다 | [agents](why/agents.md) |
| 174 | 새 세션의 에이전트·프로바이더·모델은 안 고르면 그 설정대로다 | [new-session](why/new-session.md) |
| 175 | 새 기기의 코드는 터미널에서도, 허락은 연결된 폰에서도 한다 | [phone](why/phone.md) |
| 176 | 첫 글자를 조합하는 동안 커서 뒤의 흐린 안내 글을 안 그린다 | [terminal](why/terminal.md) |
| 177 | 등록한 기계의 세션도 같은 목록에 있다. 길은 사용자의 ssh뿐 | [hosts](why/hosts.md) |
| 178 | 폰에서 말하고, 쉰 뒤 따로 "보내 줘"라고 해야 간다 | [phone](why/phone.md) |
| 179 | 다른 기계는 한 번 눌러 더하고, 막히면 다음에 할 일을 말한다 | [hosts](why/hosts.md) |
| 180 | 여러 기계가 한 대처럼 일하게 한다. 가입도 중계 서버도 없다 | [hosts](why/hosts.md) |
| 181 | 계정은 사람의 것, 로그인과 프로바이더는 기계의 것이다 | [hosts](why/hosts.md) |
| 182 | 리드는 이 Mac에 하나이고, 사람이 허락한 기계마다 일을 맡긴다 | [hosts](why/hosts.md) |
| 183 | 목록 아래의 숫자는 지금 보는 세션이 도는 기계의 것이다 | [hosts](why/hosts.md) |
| 184 | 키를 넣는 명령은 셸 설정 파일에 적고, 글자로 남는다고 말한다 | [hosts](why/hosts.md) |
| 185 | 기계를 넘는 편지는 짝에게만, 번호로 한 번만 간다 | [hosts](why/hosts.md) |
| 186 | 저쪽의 결과는 커밋한 가지만 `desk/가지`로 가져온다 | [hosts](why/hosts.md) |
| 187 | 폰은 한 번 허락하면 등록한 기계를 모두 쓴다 | [phone](why/phone.md) |
| 188 | 사람이 치는 글은 사람이 간 세션에만 들어간다 | [terminal](why/terminal.md) |
| 189 | 느린 줄에서는 친 글자를 먼저 보이고, 틀릴 수 있으면 보이지 않는다 | [terminal](why/terminal.md) |
| 190 | 새 세션에서 사람이 고른 것은 늦게 온 소식이 바꾸지 못한다 | [new-session](why/new-session.md) |
| 191 | 키가 갈 곳, 파일의 글, 어긋난 두 말은 battle이 짐작하지 않는다 | [agents](why/agents.md) |
| 192 | 다른 기계에 맡긴 세션도 맡긴 쪽만 닫고, 묻는 명령은 셸을 안 띄운다 | [hosts](why/hosts.md) |
| 193 | 리드의 에이전트·모델·계정은 카드 한 장에서 바꾼다. 여는 곳은 311 | [agents](why/agents.md) |
| 194 | 리드는 역할과 되새김을 다 받는 Claude Code·pi·OpenCode 2만 된다 | [agents](why/agents.md) |
| 198 | 사이트의 첫 말은 "작은 미룸이 커지지 않게"이고 병 이름은 쓰지 않는다 | [work](why/work.md) |
| 199 | 별은 받는 자리에서 한 번 부탁하고, 앱은 스스로 부탁하지 않는다 | [work](why/work.md) |
| 200 | 스토어의 battle은 제 것을 `%USERPROFILE%\.battle`에 둔다 | [windows](why/windows.md) |
| 201 | 컴퓨터의 브라우저도 바로 치고, 그림이 닿은 뒤에 보낸다 | [phone](why/phone.md) |
| 202 | 늦게라도 간 글은 기록에서 찾아 칸에서 비운다 | [phone](why/phone.md) |
| 203 | 크게 보는 화면에서 주소를 복사하거나 그것으로 말을 잇는다 | [phone](why/phone.md) |
| 204 | 대화는 터미널의 위(출발값)·왼쪽·오른쪽에 둘 수 있다 | [chat](why/chat.md) |
| 205 | 에이전트가 보낸 그림은 처음 볼 때 한 벌 복사해 둔다 | [chat](why/chat.md) |
| 206 | 대화의 미니맵·목차·타임라인은 두지 않는다 | [chat](why/chat.md) |
| 207 | ⌘K는 끝난 대화까지 주고받은 말로 찾고, 색인을 두지 않는다 | [find](why/find.md) |
| 208 | ⌘K에는 마지막 말과 모든 대화의 그림·링크·파일이 있다 | [find](why/find.md) |
| 209 | 터미널의 그림·영상·PDF·웹 페이지 이름은 그냥 눌러 연다 | [terminal](why/terminal.md) |
| 210 | Claude Code가 대화 안에 그림을 그리게 환경 변수를 준다 | [terminal](why/terminal.md) |
| 211 | 이름만 보는 프로그램에는 그 프로그램의 설정으로 말한다 | [terminal](why/terminal.md) |
| 212 | ⌘Y는 모든 세션에서 오간 말을 때에 따라 놓고 손이 때를 돌린다 | [find](why/find.md) |
| 213 | 말을 마친 세션은 말을 걸거나 닫을 때까지 내 차례다 | [attention](why/attention.md) |
| 214 | `battle://session/62`는 그 세션을 고르기만 한다 | [list](why/list.md) |
| 215 | 건넨 문서·그림·아티팩트는 말 아래 카드로 보인다 | [chat](why/chat.md) |
| 216 | 크기는 출력 안의 제자리에서 바뀌고, 어긋나면 데몬의 그림을 받는다 | [terminal](why/terminal.md) |
| 217 | 되돌아보기에서 치면 때가 접혀 찾은 것과 그 앞뒤만 남는다 | [find](why/find.md) |
| 218 | ⌘F로 찾는 동안에만 주고받은 것이 띠로 선다 | [find](why/find.md) |
| 219 | 친 그대로가 없을 때만 오타·띄어쓰기·자판이 다른 것을 찾는다 | [find](why/find.md) |
| 220 | 고르면 나온 자리로 가고, ⌘과 함께면 바로 연다. 어디서나 같다 | [find](why/find.md) |
| 221 | 이름만 적힌 파일은 가까이에 적힌 폴더에서도 찾는다 | [terminal](why/terminal.md) |
| 222 | battle이 연 Claude Code에 `FORCE_HYPERLINK=1`을 준다 | [terminal](why/terminal.md) |
| 223 | 되돌아보기에서 내 말은 오른쪽, 에이전트의 말은 왼쪽이다 | [find](why/find.md) |
| 224 | 사이트는 틀 하나에 언어마다 글 파일 하나이고, 저절로 옮기지 않는다 | [work](why/work.md) |
| 225 | 사이트는 여섯 절이고, 새 것을 넣으려면 하나를 뺀다 | [work](why/work.md) |
| 226 | 코드에는 영어만 있고, 다른 언어는 `words.bin`에서 온다 | [look](why/look.md) |
| 227 | 여는 동안 정말 돌린 명령을 보이고 막대 셋이 아래에서 내다본다 | [new-session](why/new-session.md) |
| 228 | 끝난 세션은 화면을 두고 띠로, 닫은 세션은 남은 것으로 말한다 | [new-session](why/new-session.md) |
| 229 | 35초 동안 말이 없는 폰은 떠난 것으로 보고 알린다 | [phone](why/phone.md) |
| 230 | 폰은 페이지의 파일을 두고 쓰되 열 때마다 같은지 묻는다 | [phone](why/phone.md) |
| 231 | 폰마다 0.5초에 한 번 목록을 새로 짜는 것은 그대로 둔다 | [phone](why/phone.md) |
| 232 | 무엇을 허락하는지 말하는 글은 줄이지 않고 줄을 바꾼다 | [look](why/look.md) |
| 235 | 새 세션의 프로젝트는 쓴 것과 그 옆의 저장소이고, 그때 훑는다 | [new-session](why/new-session.md) |
| 240 | 폰에 하는 말은 gzip으로 보내고 스트림은 조각마다 끝을 낸다 | [phone](why/phone.md) |
| 241 | 폰의 페이지는 빈칸과 주석만 빼고 이름은 줄이지 않는다 | [phone](why/phone.md) |
| 242 | 폰의 터미널 엔진은 Brotli로 싣고, 못 받으면 Mac이 풀어 준다 | [phone](why/phone.md) |
| 243 | 되돌아보기는 지나가거나 읽히거나 둘 중 하나다 | [find](why/find.md) |
| 244 | 받은 만큼을 알리는 요청은 `keepalive`로 보내지 않는다 | [phone](why/phone.md) |
| 245 | 폰의 키 이름은 둘째 줄로 이어지고, 눕힌 폰에서는 여섯 칸 한 줄이다 | [phone](why/phone.md) |
| 246 | drive의 갈래는 코드에서 읽고, 빼는 것만 까닭과 함께 적는다 | [work](why/work.md) |
| 250 | 기계는 에이전트가 살피고, 사람이 한 번 누르면 battle이 더한다 | [hosts](why/hosts.md) |
| 251 | 돌아온 띠는 에이전트가 남긴 물음을 그대로 보인다(69를 바꿈) | [attention](why/attention.md) |
| 252 | 돌아온 띠는 어디에 커밋했는지 말하고, 모르면 말하지 않는다 | [attention](why/attention.md) |
| 261 | 새 세션의 목록은 거기서 부탁한 것으로 프로젝트를 말한다 | [new-session](why/new-session.md) |
| 262 | 새 프로젝트는 찾는 칸에서 이름 하나로 만든다 | [new-session](why/new-session.md) |
| 263 | "직접 쓰기"는 "명령"이고, 셸은 무엇인지 말한다 | [new-session](why/new-session.md) |
| 271 | `en-XA`는 글마다 가장 넓은 언어보다 좁지 않다 | [look](why/look.md) |
| 272 | 글이 자리에 드는지는 그림이 아니라 배치 코드로 셈한다 | [look](why/look.md) |
| 273 | 자리가 정해진 곳에서는 화면이 아니라 그 언어의 말을 바꾼다 | [look](why/look.md) |
| 274 | 화면의 최소 크기는 배치를 좁혀 가며 셈한 값이다 | [look](why/look.md) |
| 281 | 새 세션은 먼저 초안이고, 글과 여는 것이 한곳에서 나온다 | [new-session](why/new-session.md) |
| 282 | +는 그 프로젝트의 새 세션 쪽이고, ⌥와 함께면 바로 연다 | [new-session](why/new-session.md) |
| 283 | 바로 연 세션은 첫 말 전까지 띠가 무엇으로 열었는지 말한다 | [new-session](why/new-session.md) |
| 284 | 말 없이 닫은 세션은 자국이 없다 | [new-session](why/new-session.md) |
| 285 | 첫 부탁은 명령의 인자로 한 번 가고, 일을 시작할 때까지 글을 둔다 | [new-session](why/new-session.md) |
| 291 | 새 판은 옛 판의 세션을 잇고, 진짜 옛 실행 파일로 본다 | [work](why/work.md) |
| 292 | 새 판은 세션이 도는 채 제 데몬을 옛 데몬의 자리에 놓는다 | [work](why/work.md) |
| 296 | 되돌아보기의 포인터와 누르기는 같은 함수에서 나온다 | [find](why/find.md) |
| 301 | 새 세션은 오른쪽 칸 전체를 쓰는 쪽이다(45를 대신함) | [new-session](why/new-session.md) |
| 302 | worktree의 단추는 경로 옆이다 | [new-session](why/new-session.md) |
| 303 | 그 프로젝트에서 하던 것은 넓은 창에서 오른쪽에 있다 | [new-session](why/new-session.md) |
| 304 | ⌘K의 맨 아래 줄은 친 글로 새 세션의 쪽을 연다 | [find](why/find.md) |
| 305 | 화면 시험은 가짜 에이전트가 있는 집에서만 돈다 | [work](why/work.md) |
| 306 | 다른 기계의 리드는 리드 자리에 서고, 허락은 늘지 않는다 | [hosts](why/hosts.md) |
| 307 | 다른 기계의 사실은 그 battle에 바뀐 때에만 묻는다 | [hosts](why/hosts.md) |
| 308 | 다른 기계의 지난 세션도 여기서 다시 연다 | [hosts](why/hosts.md) |
| 309 | 다른 기계에 붙인 것은 먼저 가고, 경로는 다 간 뒤에 들어간다 | [hosts](why/hosts.md) |
| 310 | 다른 기계의 대화는 그 기계가 읽고, 화면은 한 층에만 묻는다 | [hosts](why/hosts.md) |
| 311 | 리드 줄은 다른 줄과 같고, 맡긴 일을 세지 않는다(193을 바꿈) | [agents](why/agents.md) |
| 312 | 새 세션의 계정 칸은 하나뿐이어도 있다 | [new-session](why/new-session.md) |
| 313 | 새 세션의 쪽은 빈 자리에 사실을 늘 보이고 카드와 같은 말을 쓴다 | [new-session](why/new-session.md) |
| 314 | 에이전트가 부탁한 `! 명령`은 한 번 눌러 아래 터미널에서 돌리고, 끝나면 종료 코드가 에이전트에게 간다 | [terminal](why/terminal.md) |

### Linux 판

| 번호 | 지금의 결정 | 본문 |
|---|---|---|
| L1 | Linux는 창 없는 실행 파일 하나이고, Mac의 소스에 덮어 짓는다 | [hosts](why/hosts.md) |
| L2 | Linux 파일은 정적으로 묶고 그 기계의 라이브러리를 안 부른다 | [hosts](why/hosts.md) |
| L3 | 로그아웃이 세션을 죽이면 말하고, 허락했을 때만 묶음을 떠난다 | [hosts](why/hosts.md) |
| L4 | Linux에 놓기는 한 번 누르기이고, 앱이 아는 해시로 확인한다 | [hosts](why/hosts.md) |
| L5 | 작은 기계의 CPU와 메모리는 20분의 1 단위로 말한다 | [hosts](why/hosts.md) |
| L6 | glibc의 고지는 Linux 파일 옆에 둔다 | [hosts](why/hosts.md) |
| L7 | ARM64의 Linux 파일은 릴리스에 넣을지 따로 고른다 | [hosts](why/hosts.md) |

### Windows 판

| 번호 | 지금의 결정 | 본문 |
|---|---|---|
| W147 | 컴파일러를 고치지 않고 Win32·Direct2D·ConPTY로 만든다 | [windows](why/windows.md) |
| W148 | battle.exe는 콘솔 프로그램이고 매니페스트로 콘솔 창을 막는다 | [windows](why/windows.md) |
| W149 | Claude의 상태는 훅으로 듣고, 스스로 말하면 훅은 조용하다 | [windows](why/windows.md) |
| W150 | 풀 액세스는 처음에 사람이 고르고, 건너뛰면 묻는다 | [windows](why/windows.md) |
| W151 | Claude를 PATH 밖에서도 찾고, 없으면 어디를 봤는지 말한다 | [windows](why/windows.md) |
| W152 | 설정은 카드 한 장이고 톱니로 연다 | [windows](why/windows.md) |
| W153 | 알림은 시계 옆 아이콘으로, 볼 것이 남은 동안만 있다 | [windows](why/windows.md) |
| W154 | 훅이 대화 번호를 적고, 끊긴 대화는 행으로 돌아온다 | [windows](why/windows.md) |
| W155 | 링크는 Ctrl+클릭으로, http와 https만 연다 | [windows](why/windows.md) |
| W156 | 베타로 스토어와 zip에 내고, 모든 릴리스에 zip을 올린다 | [windows](why/windows.md) |
| W157 | 제목 막대가 없고 단추 셋을 우리가 그린다 | [windows](why/windows.md) |
| W158 | 목록은 13과 11, Segoe UI Variable로 그린다 | [windows](why/windows.md) |
| W159 | 목록은 Mac의 시간과 곡선으로 움직인다 | [windows](why/windows.md) |
| W160 | 줄의 메뉴는 우리가 그린다 | [windows](why/windows.md) |
| W161 | 맨 아래와 카드는 Mac의 규칙이고, 모르는 것은 자리도 없다 | [windows](why/windows.md) |
| W162 | 에이전트의 기호는 직접 그리거나 잉크의 폭으로 맞춘다 | [windows](why/windows.md) |
| W163 | 터미널의 한글은 95%로, 2% 겹쳐 그린다 | [windows](why/windows.md) |
| W164 | 목록의 굵기는 Mac의 셋이고, 이름 속 한글은 7% 작다 | [windows](why/windows.md) |
| W170 | 메트릭은 5초에 한 번, 메모리는 남은 5%로 모자람을 안다 | [windows](why/windows.md) |
| W171 | 막대와 마지막 말은 Mac의 셈이고, 훅이 말한 파일만 읽는다 | [windows](why/windows.md) |
| W172 | 한도는 상태줄로만 듣고, 명령은 두 셸이 읽는 말로 적는다 | [windows](why/windows.md) |
| W173 | 창이 커져도 지난 줄을 화면으로 끌어오지 않는다 | [windows](why/windows.md) |
| W174 | 설정 파일이 바뀌면 바로 따라간다 | [windows](why/windows.md) |
| W175 | 타래의 폴더는 한 번만 묻고, 스택은 1MiB만 미리 잡는다 | [windows](why/windows.md) |
| W180 | 편지의 규칙은 한 파일이고, 시스템에 닿는 것만 옆 파일이다 | [windows](why/windows.md) |
| W181 | 세션은 부모를 따라 알고, 끊긴 곳에서는 작업 묶음을 본다 | [windows](why/windows.md) |
| W182 | 쉬는 세션은 제 폴더에 놓이는 파일을 기다린다 | [windows](why/windows.md) |
| W183 | 데몬은 편지함이 바뀔 때만 본다 | [windows](why/windows.md) |
| W184 | 워크트리는 Mac의 규칙으로, 잃을 것이 없을 때만 치운다 | [windows](why/windows.md) |
| W185 | 다른 기계가 연 세션은 저쪽 사람이 고른 권한을 따른다 | [windows](why/windows.md) |
| W186 | 리드는 Mac과 같은 파일이고 Ctrl+Shift+L로 간다 | [windows](why/windows.md) |
| W187 | 에이전트의 지시문은 파일로 준다 | [windows](why/windows.md) |
| W188 | 스킬은 그 판에서 되는 것만 말한다 | [windows](why/windows.md) |
| W189 | 다른 기계가 맡긴 일은 Mac과 같은 파일이 답한다 | [windows](why/windows.md) |
| W190 | 에이전트의 상태는 스스로 말한 것이고, 둘에게는 변수로 답한다 | [windows](why/windows.md) |
| W191 | 카드에는 에이전트 셋과 셸, 나머지는 "더 보기"다 | [windows](why/windows.md) |
| W192 | Codex는 사람이 대화를 고르고, agy는 폴더에 하나일 때만 잇는다 | [windows](why/windows.md) |
| W193 | 프로바이더는 Mac과 같은 파일이고, 키는 변수의 이름만 안다 | [windows](why/windows.md) |
| W194 | 풀 액세스는 에이전트 모두의 것이고, 카드가 먼저 말한다 | [windows](why/windows.md) |
| W195 | 프로바이더는 설정에서 여는 카드 둘이다 | [windows](why/windows.md) |
| W196 | 화면의 규칙은 AppKit을 모르는 파일에, 그리는 파일은 묻기만 | [windows](why/windows.md) |
| W197 | 찾기는 Ctrl+Shift+K이고, 고르면 세션으로만 간다 | [windows](why/windows.md) |
| W198 | 닫은 세션의 대화는 목록에서 사라지고 찾기에는 남는다 | [windows](why/windows.md) |
| W199 | Windows와 Linux에 없는 이름을 부르면 Mac의 시험이 진다 | [windows](why/windows.md) |
| W200 | Windows의 +는 바로 열고, 고르기는 있는 카드에서 한다 | [windows](why/windows.md) |

## 아직 근거를 찾는 물음

- 가장 오래된 것이 부르는 것이 정말 나은가 (써 봐야 안다)
- 늘 보이기만 하는 "봄" 표시가 며칠이면 안 보이게 되나
- 앱을 써 본 ADHD인 개발자의 말
