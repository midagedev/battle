# 폰 API: 요청과 답의 정확한 모양

`src/phone/api.rt`가 정본이고, 페이지(`src/phone/web/`)는 이것만 부른다. 왜 이런지는 `mobile.md` 4·5절에 있다.

## 모두에 해당하는 것

- 맨 아래 "페이지 파일"에 있는 것과 `POST /api/pair`, `POST /api/home`을 뺀 모든 요청에 `Authorization: Bearer <토큰>`이 필요하다. `GET /file/<표>/`은 토큰 대신 표를 본다.
- POST의 본문은 JSON 객체 하나다(`/api/upload`만 그림의 바이트 그대로다). 답도 JSON이고(`/api/events`는 줄마다 JSON, `GET /api/screen`은 바이트) `Cache-Control: no-store`가 붙는다.
- **오류의 답은 언제나 `{"error": 코드, "message": 영어 문장}`이다.** `message`는 고치는 사람이 보라고 있다. 사람에게는 페이지가 `error`를 보고 제 말로(영어·한국어) 말한다.
  `not_started`와 `not_closed`만 `message`를 그대로 보인다. Mac이 말한 까닭이기 때문이다.
- `session`은 목록이 준 `id` 문자열이다(`"12"`). 이름(label)으로는 부를 수 없다.
- 본문은 1MB까지다(`/api/upload`는 32MB). 너무 크거나(413) 연결이 너무 많으면(503) 서버가 JSON이 아닌 답을 줄 수 있다. 그때는 상태만 본다.
- 모르는 필드가 답에 더 있어도 무시한다.
- 요청이 `Accept-Encoding: gzip`을 받으면 1,400바이트부터는 `Content-Encoding: gzip`으로 답하고, 두 스트림은 길이와 상관없이 눌러 조각마다 바로 풀린다. `Vary: Accept-Encoding`이 붙는다. `/api/pair`·`/api/home`·`/api/handover`는 누르지 않는다(`docs/WHY.md` 240).

| 상태 | `error` | 뜻과 페이지가 할 일 |
|---|---|---|
| 400 | `bad_request` | 요청이 잘못됐다 |
| 401·403 | `refused` | 문에서 거절됐다. 401이면 토큰을 버리고 페어링 화면으로 |
| 404 | `no_such_session` | 그 세션이 없다. 목록으로 |
| 404·405 | `not_found` `bad_method` | 없는 주소, 틀린 메서드 |
| 503 | `no_daemon` | Mac에서 타래가 돌지 않는다. 잠시 뒤 다시 |
| 502 | `unknown` | **갔는지 모른다.** 저절로 다시 보내지 말고 화면을 다시 읽어 보인다 |
| 409 | `session_ended` | 프로그램이 이미 끝났다 |

그 밖의 409는 아래에 따로 적는다.

### 요청 번호 `request`

`send`·`answer`·`keys`·`run`·`lead`·`close`에는 `request`가 꼭 있다. 폰이 **버튼을 한 번 누를 때마다** 새로 만드는 1~64자의 글이다(`crypto.randomUUID()`).

- 같은 번호로 다시 보내면 하지 않고 앞의 답을 그대로 준다. 그래서 답을 못 받았을 때 **같은 번호, 같은 본문**으로 다시 묻는 것은 안전하다.
- 아무것도 하지 않은 거절(4xx와 503)은 기억하지 않는다. 같은 번호로 다시 해 볼 수 있다.
- 같은 번호에 다른 본문이면 409 `request_reused`. "그래도 보내기"처럼 본문이 바뀌면 새 번호를 쓴다.
- 앞의 것이 아직 끝나지 않았으면 기다렸다가 그 답을 준다. 30초를 넘기면 502 `unknown`.
- 번호는 기기마다 따로이고, 모두 합쳐 마지막 256개를 기억한다. `battle phone`을 다시 띄우면 잊는다.

## `POST /api/pair`

`{"code": "…", "name": "내 폰", "page": "16진수 32자"}` → 200 `{"token": "…"}`. 토큰이 없어도 된다. **Mac이나 이미 연결된 폰에서 허락할 때까지 답이 오지 않는다**(2분까지).
그동안 허락하라는 말을 보인다. 안 되면 403 `not_paired`이고, 까닭은 말하지 않는다.
`page`는 페이지가 지어 자기만 아는 이름이고 없어도 된다. 같은 코드와 `page`로 다시 물으면 기다리던 것을 이어받고, 앞의 요청은 403으로 끝난다. 답을 못 받았으면 2분 안에는 같은 토큰을 다시 준다.

## `POST /api/allow`

`{"request": "…", "device": "id", "yes": true}` → 200 `{}`. 기다리는 기기를 허락하거나 거절한다. 토큰이 있는 기기에서만, 같은 Tailscale 사람의 것만 된다. 아니면 404 `no_such_device`.
기다리는 것은 `/api/events`의 `{"type": "wants", "wants": [{"id": "…", "name": "…"}]}`로 온다. 사라지면 빈 목록이 온다. 연결하자마자도 한 번 온다: 폰이 잠든 사이 끝난 것을 치우라는 말이다.

## `POST /api/machines`

`{"request": "…", "number": 3, "yes": ["ws"], "lead": false}` → 200 `{}`. 세션이 더해 달라고 부탁한 기계들에 답한다. `yes`는 켜 둔 기계의 `to`이고, 비어 있으면 거절이다. `lead`는 에이전트가 거기에 일을 맡겨도 되는지다. 더하는 일은 Mac의 앱이 한다. 이미 답한 물음이면 404 `no_such_question`.
기다리는 것은 `/api/events`의 `{"type": "machines", "asked": {"number": 3, "by": "2", "by_name": "…", "by_lead": false, "machines": [{"name", "to", "shown", "system", "user", "path", "print", "step", "trouble", "more"}]}}`로 오고, 없으면 `asked`가 `null`이다. `trouble`이 비지 않은 기계는 더할 수 없다. 글은 페이지가 그 이름들로 만든다(`src/hosts/trouble.rt`의 `code`).

## `POST /api/handover` · `POST /api/home`

아이폰은 홈 화면의 앱에 브라우저와 다른 저장 공간을 준다. 그래서 브라우저가 받은 비밀을 앱이 토큰으로 바꾼다. 코드는 한 번만 넣는다.

- `POST /api/handover` `{"again": false}`(토큰 필요) → 200 `{"secret": "64자", "seconds": 600}`. 한 번만, 10분 동안 쓸 수 있고 새로 받으면 앞의 것은 끝난다.
  이미 홈 화면의 앱이 들어와 있으면 `{"secret": null}`이다. `"again": true`면 그래도 준다. 코드로 들어온 브라우저만 받는다. 앱이 부르면 403 `not_paired`.
- `POST /api/home` `{"secret": "…"}`(토큰 없이, `pair`와 같은 문) → 200 `{"token": "…"}`. 틀렸거나 쓴 것, 지난 것, 다른 Tailscale 로그인이면 모두 403 `not_paired`이고 틀린 토큰처럼 점점 늦게 답한다.
  그때는 같은 비밀로 다시 묻지 않는다. 500과 답 없음은 비밀을 못 본 것이니 다시 해도 된다.
- 둘은 Mac에서 한 줄이고 "빼기"면 함께 끊긴다. 비밀을 다시 쓰면 앞의 앱은 끊긴다. 스트림과 알림 구독은 저마다다.
- 비밀은 페이지 주소의 `#/home/<비밀>`에만 있다. `/home.webmanifest`는 `start_url`만 없는 매니페스트다. 그러면 홈 화면의 앱이 그 주소로 열린다(까닭은 `app.js`의 "The home screen").

## `GET /api/sessions`

```json
{"sessions": [
  {"id": "3", "label": "로그인 고치기", "program": "claude", "cwd": "/src/app", "folder": "app", "account": "회사",
   "state": "blocked", "source": "reported", "blocked_kind": "permission", "exited": false, "need": "answer", "lead": null,
   "since": 1798003791930, "repo": "app", "root": "/src/app", "branch": "login", "said": null, "on_mac": false, "message": "…"}
]}
```

- **보여 줄 순서 그대로다**(Mac 목록과 같은 규칙). 다시 줄 세우지 않는다.
- `machine`: 다른 기계의 세션이면 그 이름, 아니면 `null`. 그런 세션의 `id`는 `desk/3`이다. `/`가 있으므로 주소에 넣을 때 `encodeURIComponent`를 거친다. `cwd`와 `root`는 그 기계의 경로다.
- `offline`: 그 기계와 이어진 줄이 없다. 세션은 거기서 돌고 있고, 줄은 앱이 다시 잇는다. 그동안 그 세션에 묻는 모든 길은 503 `offline`이고 까닭이 `message`에 있다.
- `refused`: 저절로 이어지지 않고 사람이 Mac에서 고쳐야 할 때 그 까닭, 아니면 `null`.
- `account`: 그 프로그램의 계정이 하나뿐이면 `null`이다. 다른 기계의 세션이면 기본 계정이어도 있다.
- `/api/chat`, `/api/picture`, `/api/file`, `/api/files`, `/api/thumbs`는 다른 기계의 세션에 409 `not_there`다. 저쪽의 이름으로 이 Mac의 파일을 여는 일이 없게.
- `mark`: 어느 세션인가. 번호는 앞의 세션이 사라지면 다시 쓰이지만 이것은 다르다. 폰에 두는 것(쓰다 만 글, 사진, 답을 못 받은 글)에 함께 적고, 다르면 버린다. 뜻은 없고 견주기만 한다.
- `lead`: 리드 세션의 줄에만 글이 있고(`"맡긴 일 3 · 끝남 1"`, battle이 Mac의 언어로 센 것) 나머지는 `null`이다. 리드는 늘 맨 앞에 온다. 없으면 리드가 없는 것이다.
- `since`: 지금 상태가 된 때(1970년부터 밀리초). 시작을 본 적이 없으면 `null`이다. `repo`·`root`·`branch`: 어느 저장소의 어느 브랜치인가.
- `said`: 차례가 끝났을 때 마지막 말의 첫 줄. `message`: 기다릴 때 묻는 말. 둘 다 훅이 준 것이고 화면을 읽은 것이 아니다.
- `on_mac`: Mac의 창에서 마지막으로 쓴(치거나 고른) 세션 하나만 참이다. 12시간이 지났으면 없다. 좁은 목록은 이것을 "Mac에서 쓰던 것"으로 따로 둔다.
- 리드의 줄에는 `given`(맡긴 세션들의 `id`)이 더 있다. 페이지는 이것으로 제 언어로 센다.
- `need`: `answer`(답해야 간다) · `look`(차례가 끝났거나 실패했는데 아직 안 봤다) · `working` · `resting` · `exited`.
  `opens`: 그 프로그램이 아직 아무것도 쓰지 않았다(타래의 `output_bytes`가 0). 화면은 "여는 중"이라 한다. `state`는 타래의 것 그대로다.
  `look`은 폰에서 `/api/read`로 읽으면 풀린다. Mac에서 본 것은 모른다.
- `state`: `working` `blocked` `done` `idle` `error` `quiet` `exited` `lost`. `source`: 누가 말했나(`reported` `osc7501` `osc133` `children`
  `output` `keeper`). `quiet`는 "출력이 멈춤"일 뿐이다. "끝남"이라고 쓰지 않는다.
- `blocked_kind`: `permission` `question` `auth` 또는 `null`. `label`과 `account`도 `null`일 수 있다.

## `GET /api/events` · `GET /api/events?session=3`

끝나지 않는 답이다(`application/x-ndjson`). 줄마다 JSON 하나이고, 15초 동안 할 말이 없으면 빈 줄이 온다. 빈 줄은 건너뛴다.
30초 동안 아무것도 안 오면 끊긴 것이니 다시 연다. 다시 열면 지금 상태부터 온다. 토큰이 해지되면 1초 안에 끊기고, 다시 열면 401이다.
화면에 보이는 동안만 열어 둔다. 열려 있는 폰은 사람이 보고 있는 것으로 치고 알림을 보내지 않는다.
**무엇이든 받았는데 10초 넘게 아무것도 묻지 않았으면 `POST /api/here`를 보낸다.** 35초 동안 아무 요청도 없으면 망이 끊긴 것으로 보고 이 스트림을 끊고, 그동안 못 알린 것을 알린다(`docs/WHY.md` 229).
한 기기에 둘까지. 셋째를 열면 가장 오래된 것이 끊긴다.

```json
{"type": "sessions", "sessions": [ …위와 같은 모양… ]}
{"type": "screen", "session": "3", "output": 48211, "turn": "…"}
{"type": "down", "error": "no_daemon", "message": "…"}
```

- `sessions`: 붙자마자 한 번, 그 뒤로는 바뀔 때마다 통째로.
- `screen`: `?session=`을 준 때만. 그 세션의 화면이 바뀌었을 수 있으니 `/api/read`를 다시 부르라는 뜻이다. 0.5초에 한 번을 넘지 않는다.
  없는 세션이면 오지 않는다(`sessions`에서 빠진 것으로 안다). `output`의 수에는 뜻이 없다.
  `turn`이 앞의 것과 다르면 마지막 말이나 첫 글이 바뀌었을 수 있다. 터미널을 보이는 페이지는 화면을 스트림으로 받으므로 이것이 바뀔 때만 읽으면 된다.
- `down`: 데몬이 없어졌다. 돌아오면 `sessions`가 다시 온다.

## `POST /api/here`

`{}` → 200 `{}`. 폰이 있다는 말뿐이다. 다른 요청도 같은 말을 하므로 묻는 것이 있을 때는 보내지 않는다. 열린 `events`나 `screen`이 없으면 아무 뜻이 없다.

## `GET /api/read?session=3&history=200`

`history`는 화면 위로 더 받을 줄 수. 없으면 0, 2000보다 크면 2000으로 친다.

```json
{"session": "3", "text": "…\n", "history": 200, "history_complete": true, "partial": false,
 "cols": 120, "rows": 40, "cursor": {"col": 2, "row": 38}, "title": "…",
 "state": "blocked", "source": "reported", "blocked_kind": "permission", "exited": false, "draft": false,
 "mark": "9f…-0", "first": null}
```

- `text`는 줄마다 `\n`으로 끝난다. 앞의 `history`줄이 지난 출력이고(적게 있으면 준 수보다 작다), 나머지 `rows`줄이 지금 화면이다.
  `cursor`는 화면 안에서 0부터 센다. **`textContent`로만 넣는다.**
- `history_complete`가 거짓이면 더 위의 줄은 없어졌다. `partial`이면 화면의 일부가 빠졌을 수 있다.
- `draft`: Mac에서 누가 입력 칸에 쓰던 글이 있다.
- `mark`: 이 화면의 이름. 속은 보지 말고 `answer`에 그대로 돌려준다. **사람이 지금 보고 있는 글과 함께 온 것**이어야 한다.
- `first`: `/api/run`에 준 첫 글이 어떻게 됐나. 첫 글이 없었으면 `null`이고 모양은 `run`에 있다.
- **읽는 것은 세션의 칸과 줄을 바꾸지 않는다.** 폭을 빌리는 것은 `GET /api/screen`뿐이다.
- 색과 반전은 없다. 있는 그대로는 `GET /api/screen`이 준다. 이것은 "글로 보기"와, wasm을 못 돌리는 브라우저가 쓴다.

## `GET /api/screen?session=3&history=1500&cols=46&rows=35`

세션을 그대로 보이는, 끝나지 않는 바이트다(`application/octet-stream`). 여울이 그대로 그린다.

- `cols`·`rows`: 이 폰의 크기(20~400, 4~200). 세션이 그 크기가 된다. 둘 다 0이거나 없으면 Mac의 크기로 보기만 한다. `history`는 위로 더 받을 줄, 10,000까지(타래가 그만큼 둔다).
- **크기는 빌리는 것이다.** 연결이 끊기거나 이 서버가 죽으면 타래가 3초 뒤 Mac의 크기로 되돌린다. Mac에서 치거나 그 세션을 고르면 바로 되돌린다.
- `had`: 끊긴 뒤 저절로 다시 붙을 때, 마지막으로 살아 있던 때가 몇 밀리초 전인가. 그 뒤에 Mac에서 썼으면 크기를 가져가지 않는다. 사람이 연 것이면 넣지 않는다.
- 한 기기에 둘까지. 셋째를 열면 가장 오래된 것이 끊긴다. 목록에 없는 세션은 404, 끝난 것은 409 `session_ended`.

프레임이 이어진다: 종류 1바이트, 길이 4바이트(작은 쪽이 앞), 내용. 모르는 종류는 건너뛴다. 타래의 것(`docs/design.md`)과 둘을 더한 것이다.

| 종류 | 내용 |
|---|---|
| 타래의 `PICTURE` | 칸·줄(각 2바이트), 뒤따를 그림의 바이트 수(4바이트). 지금까지의 것을 버리고 새로 그린다 |
| 타래의 `REPAINT` `OUTPUT` | 터미널에 넣을 바이트 |
| 타래의 `SIZE` | 세션의 크기가 바뀌었다. 누구의 것인가: 0 Mac, 1 다른 폰, 2 이 폰 |
| 타래의 `ENDED` | 프로그램이 끝났다 |
| `0x40` | JSON: `stream`(이 스트림의 이름), `lends`(크기를 빌릴 수 있는 타래인가), Mac의 칸 크기 `cell`(`[너비, 높이]` 픽셀, 모르면 `null`: 그림이 몇 칸인지가 여기서 나온다), Mac 터미널의 색 `dark` `contrast` `back` `fore` `selected` `cursor` `ansi`. Mac의 밝기가 바뀌면 다시 온다 |
| `0x41` | 빈 것. 10초 동안 할 말이 없을 때 온다 |

프로그램이 그린 그림(kitty, sixel, iTerm2)은 `PICTURE` 안에 바이트로 들어 있지 않다. 그 자리에 크기가 같은 대역이 있다: PNG의 첫 24바이트(크기까지)와
이름 32글자, 모두 56바이트. 이름으로 `GET /api/drawn`에 묻는다. `OUTPUT`의 작은 그림(32KB까지)은 프로그램이 쓴 그대로 온다. 더 큰 것이 나오면 서버는
그 뒤의 출력을 버리고, 그림이 끝나면 `PICTURE`를 새로 보낸다.

그림에 나온 물음에 여울이 만든 답은 버린다. 답은 Mac의 타래가 한다. 프로그램이 바꾸는 클립보드와 제목도 버린다.

## `POST /api/screen`

`{"stream": "…", "got": 48211}` 또는 `{"stream": "…", "cols": 46, "rows": 35}` → 200 `{}`. 되풀이해도 괜찮다. 없는(또는 다른 기기의) 스트림이면 404 `no_such_stream`: 다시 연다.

- `got`: 지금까지 그린 바이트(프레임의 머리까지). **10초에 한 번은 보낸다.** 25초 동안 없으면 폰이 떠난 것으로 보고 끊는다.
- 512KB보다 뒤처지면 서버는 그사이의 출력을 버리고, 폰이 따라오면 그때의 화면을 새로 준다. 느린 폰을 위해 쌓아 두지 않는다.

## `GET /api/drawn?stream=…&name=…`

프로그램이 그린 그림 하나. `stream`은 이 폰이 지금 열어 둔 스트림이고, `name`은 대역에 적힌 것이다. 같은 그림은 언제나 같은 이름이라 한 번만 받으면 된다.

- 보이는 줄에 있는 것만, 한 번에 둘까지 묻는다.
- 답과 상한은 `POST /api/picture`와 같다(긴 변 2,048, 4천만 픽셀). 픽셀로 온 것은 PNG로, 그것이 1MB를 넘고 비치는 데가 없으면 JPEG로 준다.
- 다른 기기의 스트림, 끝난 스트림, 모르는 이름, 그림이 아닌 것은 똑같이 404 `no_picture`다.

## `POST /api/wheel`

`{"session": "3", "up": true, "rows": 3, "row": 10, "col": 5}` → 200 `{"as": "mouse"}`. 전체 화면 프로그램 위에서 손가락을 끈 것이다(1~32줄).
`as`: `mouse` `keys`(방향키) `held`(묻고 있어서 보내지 않음) `null`(프로그램이 받지 않음). `request`가 없다: 되풀이하지 않는다.

## `POST /api/click`

`{"request": "…", "session": "3", "row": 27, "col": 5, "cols": 46, "seen": ["…", …]}` → 200 `{"as": "mouse"}`. 터미널의 한 칸을 톡 누른 것이다. 프로그램이 마우스를 켰으면 그 프로그램이 정한 부호로 누름과 뗌이 함께 간다.

- `as`가 `null`이면 프로그램이 마우스를 듣지 않아(또는 타래가 이것을 모르는 옛 판이라) 아무것도 가지 않았다.
- `seen`: 누를 때 폰에 보이던 화면. 줄마다 하나, 줄 수만큼. `row`·`col`은 0부터 센다.
- 화면이 그사이 바뀌었으면 409 `changed`이고 아무것도 가지 않는다. 평소에는 칸 수와 누른 줄만 본다(숫자와 도는 표시는 달라도 된다). 묻고 있을 때는 화면 전체를 본다. `/api/answer`의 `mark`와 같은 잣대다.
- `request`는 누를 때마다 새것이다. 같은 번호로 두 번 와도 한 번만 누른다. **답을 못 받아도 다시 보내지 않는다.** 누르기는 무엇을 정할 수 있다.
- 지난 줄을 읽는 중, 끌었거나 길게 눌렀을 때, 글이 골라져 있을 때는 페이지가 보내지 않는다.

## `POST /api/picture`

세션이 이름으로 말한 그림 하나. 이름은 주소에 남지 않게 몸에 넣는다.

```json
{"session": "3", "lines": [{"before": "Wrote out/sh", "after": "ot.png에 있습니다"}]}
{"session": "3", "url": "file:///tmp/shot.png"}
```

- `lines`는 1~8개이고 하나에 4,096바이트까지다. 누른 자리의 앞과 뒤 글이다. 어디까지가 이름인지는 Mac이 `link.rt`의 규칙으로 가리고, 상대 경로는 세션의 폴더에서 찾는다. 앞의 것부터 보아 처음으로 그림인 것을 준다.
- 답은 그림의 바이트다: `image/png` `image/jpeg` `image/gif` `image/webp`. `Cache-Control: no-store`와 `nosniff`가 붙는다. 긴 변이 2,048픽셀을 넘거나 4MB를 넘으면 Mac이 줄이고, HEIC는 JPEG로 바꾼다.
- 그림인지는 확장자가 아니라 첫 바이트와 시스템(ImageIO)이 정한다. 링크를 다 따라간 뒤의 보통 파일만 본다. 64MB와 4천만 픽셀까지다. SVG와 PDF는 주지 않는다.
- 없는 파일도, 그림이 아닌 파일도, 너무 큰 것도 똑같이 404 `no_picture`다.
- `"small": true`: 사람이 누르지 않은 것. 긴 변 480의 멈춘 그림(JPEG, 비치면 PNG)이고, 아래의 폴더 밖이면 404다. 한 번에 둘까지 묻는다.

## `POST /api/file`

세션이 이름으로 말한 다른 파일. 셋 가운데 하나를 한다.

- **연다**: `/api/picture`와 같은 `session`과 `lines`(또는 `url`) → 200 `{"is": "video", "name": "demo.mp4", "size": 104857600, "ticket": "32자리 16진수"}`. `is`는 `video` `sound` `text` `html`, 그리고 표 없이 `picture`(이때는 `/api/picture`로 다시 묻는다). 이름에 줄이 붙어 있고 그 줄이 있으면 `line`과 그 줄이 시작하는 바이트 `at`이 함께 온다.
- **글을 읽는다**: `{"ticket": "…", "from": 0, "to": 65536}` → 그 바이트들. 256KB까지이고 `text`와 `html`에만. `File-Size`가 지금의 크기다. 줄과 글자의 경계는 페이지가 맞춘다.
- **닫는다**: `{"ticket": "…", "close": true}` → 200 `{}`. 모르는 표여도 같다.

| 오류 | 뜻 |
|---|---|
| 403 `secret` | 비밀이 들어 있을 때가 많은 이름이거나(링크를 푼 이름도 본다) 첫머리가 개인 열쇠다 |
| 404 `no_file` | 그런 파일이 없다 |
| 415 `not_shown` | 있지만 보일 수 없다 |
| 410 `gone` | 표가 죽었거나 파일이 바뀌었다. 뒤에 덧붙은 글은 바뀐 것으로 치지 않는다 |

## `GET /file/<표>/`

브라우저가 스스로 가져가는 것: 영상, 소리, HTML. `HEAD`도 된다. HTML이면 `/file/<표>/style.css`처럼 그 폴더와 아래의 파일도 준다(링크는 따르지 않는다. 그림·글꼴·영상·소리·`css`·`js`·`svg`·`html`만).

- 표를 받은 사람이 같은 Tailscale 사람으로, 이 이름으로 와야 한다. `Origin`은 없거나 `null`이거나 우리 것이다. 표는 10분 쉬면 죽는다.
- `Range` 한 도막은 206과 `Content-Range`, 끝을 넘으면 416, 여럿이거나 읽을 수 없으면 200으로 전부다. `If-Range`는 `ETag`와 견준다. 64KB씩 읽어 보낸다. 4MB를 넘는 것은 한 번에 여덟까지(503).
- HTML과 SVG는 `Sec-Fetch-Dest: iframe`일 때만 준다. 다른 것은 `document`나 `iframe`이면 주지 않는다. 글은 여기서 주지 않는다.
- 모든 답에 이 정책이 붙는다. `<여기>`는 그 표의 주소다.

```
sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' data: blob: <여기>; style-src 'unsafe-inline' data: blob: <여기>; img-src data: blob: <여기>; font-src data: blob: <여기>; media-src data: blob: <여기>; connect-src 'none'; worker-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors https://<이름>
```

- 함께 붙는 것: `Connection-Allowlist: ("<여기>*")`(Chrome 152부터, WebRTC까지 막는다), `Permissions-Policy`(카메라·마이크·위치·클립보드 따위를 모두 `()`로). 표의 파일 자체에는 `Cross-Origin-Resource-Policy: same-origin`도 붙는다. 페이지 옆의 파일에는 붙이지 않는다: 근원이 없는 페이지에는 그것도 남의 것이라 그림과 스타일이 막힌다.

## `POST /api/upload`

폰의 사진 하나를 Mac에 둔다. 본문은 파일의 바이트 그대로다(JSON도 폼도 아니다) → 200 `{"path": "/Users/…/battle/paste/battle-1798038523411-22745-0.jpg"}`.

- **세션에는 아무것도 가지 않는다.** `path`는 셸에서 치는 꼴이고(띄어쓰기 앞에 `\`), 페이지가 쓰는 칸에 넣는다. 바로 치는 중이거나 키 줄의 단추로 골랐으면 `/api/keys`의 `paste`로 넣는다.
- 그림인지는 첫 바이트와 ImageIO가 함께 정한다. 파일 이름이나 `Content-Type`은 보지 않는다. PNG, JPEG, HEIC, GIF, WebP이고 5천만 픽셀까지다. 아니면 400 `not_a_picture`.
- **온 바이트는 두지 않고 언제나 다시 그린다.** 그래서 찍은 곳 같은 사진 속 기록과 뒤에 붙은 것이 남지 않고, 바로 서 있고, 움직이던 것은 멈춘다. 긴 변은 3,072까지다. JPEG와 HEIC는 JPEG로, 나머지는 PNG로 둔다(비치지 않는 PNG가 4MB를 넘으면 JPEG).
- 본문이 1MB를 넘으면 머리만 보고 먼저 들일지 정한다. 들일 수 없으면 본문을 받기 전에 413이다. 1MB까지는 다른 요청처럼 401·403이다. 받는 데 180초까지 기다린다.
- 폴더는 Mac에서 붙여넣은 그림과 같다(`~/Library/Caches/battle/paste`, 0700, 파일은 0600). 이름은 서버가 짓고, 폴더 자리에 링크가 있으면 쓰지 않고 500 `trouble`이다.
- **다른 기계의 세션에 붙일 것이면 `?session=desk/3`을 단다.** 다시 그린 것을 Mac이 그 기계로 보내고 `path`는 그 기계의 경로다. Mac에는 남기지 않는다. 안 되면 502 `not_given`이고 `message`가 까닭이다(끊김, 저쪽이 옛 판, 저쪽 디스크). Mac은 다시 보내지 않는다(`docs/WHY.md` 309).
- `request`가 없다. 답을 못 받아 다시 보내면 파일이 하나 더 생길 뿐이다.

## `POST /api/thumbs`

`{"session": "3", "names": [[{"before": "Wrote ", "after": "out/shot.png"}], …]}` → 200 `{"pictures": ["576ab8608f9e0f49", null]}`. 보이는 이름 1~16개를 한 번에 묻는다. 하나하나는 위의 `lines`와 같다.

- 답은 파일의 표식이다. 파일이 바뀌면 표식도 바뀌고, 같으면 다시 받을 것이 없다. 그림이 아니거나 저절로 열지 않는 것은 `null`이다.
- 저절로 여는 곳은 세션의 폴더, 그것을 담은 체크아웃, `/tmp`와 `$TMPDIR`뿐이다(링크를 푼 뒤). 홈의 바탕화면·문서·다운로드·`Library`·사진·영상·음악·휴지통과 다른 볼륨은 그 안이라도 보지 않는다(`src/phone/unasked.rt`).
- `request`가 없다: 읽기만 한다.

## `GET /api/voice?lang=ko` · `POST /api/voice?lang=ko`

말을 받아쓸 수 있는지. 답은 `{"state": "ready", "cues": {"send": ["보내 줘"], "again": ["다시"], "stop": ["그만"]}, "own": "ko"}`. `lang`은 battle의 아홉 언어 가운데 하나의 코드이고, 모르는 것이면 Mac에서 쓰는 battle의 언어다. `own`은 그 언어다. `cues`는 설정에 적은 것이 없으면 `lang`의 말이다.

`state`: `ready` · `ask` 이 Mac에서 아직 묻지 않음 · `denied` 사람이 거절함 · `restricted` Mac이 막음 · `no_language` 이 언어를 Mac 안에서 받아쓸 수 없음 · `unsupported`. `POST`는 `ask`일 때 Mac의 화면에 묻는 창을 띄운다. 그 밖에는 `GET`과 같다.

## `POST /api/voice/hear?of=이름&n=1&got=0&lang=ko`

본문은 앞 요청 뒤의 소리다: 16비트 PCM, 16,000Hz, 한 채널. 한 번에 하나씩 보낸다. `of`는 이번 듣기에 폰이 지은 이름(64자까지), `n`은 1부터 하나씩, `got`은 받은 `said`의 마지막 번호다. 같은 `n`을 다시 보내면 한 번만 듣는다. 앞의 듣기를 새 이름으로 이으면(언어를 바꿈, 404) `on=1`을 붙인다: 말하는 도중일 수 있어 첫 말 앞에 쉼이 들려야 예약어다. 마지막에 `end=1`을 붙이면 남은 말을 3초까지 기다려 답하고 잊는다.

`{"got": 2, "said": [{"n": 2, "text": "보내 줘", "cue": "send"}], "now": "아직 바뀔 수 있는 글", "speaks": true, "trouble": null}`

`cue`는 `null`·`send`·`again`·`stop`. `send`는 인식기의 마지막 글이 그 말일 때만이다. `trouble`은 `not_allowed`·`off`(Mac의 받아쓰기가 꺼짐)·`failed`. 소리는 메모리에만 있고, 10초 동안 아무것도 오지 않으면 버린다. 오류: 404 `no_speech`(버렸다. 새 이름과 `n=1`로 그 소리부터 이어 보낸다), 409 `not_ready`, 503 `busy`.

## `POST /api/send`

`{"request": "…", "session": "3", "text": "여러 줄\n한글", "force": false}`

글을 입력 칸에 붙여넣고 Enter를 누른다. 200:

```json
{"submitted": "observed", "evidence": "reported"}
```

`observed`(받은 것을 봤다) · `unconfirmed`(화면은 바뀌었는데 글이 아직 칸에 있는 듯하다) · `unobserved`(아무 반응도 못 봤다).
뒤의 둘은 "갔는지 확실하지 않음"이라고 보이고 화면을 다시 읽는다. **초안은 `observed`일 때만 지운다.**

| 409 | 뜻 |
|---|---|
| `draft_present` | 세션의 입력 칸에 쓰다 만 글이 있는 듯하다. 친 만큼 다시 지우면 풀린다. "그래도 보내기"를 물어 `"force": true`와 새 `request`로 |
| `blocked` | 질문에 답을 기다린다. Enter가 답이 되어 버리므로 **`force`로도 안 된다.** `answer`를 쓴다 |
| `not_ready` | 프로그램이 5초 안에 붙여넣기를 받을 준비가 안 됐다 |

`text`가 비었으면 400. 타래처럼 `\r\n`은 `\n`과 같다. 그 밖은 바이트까지 그대로 간다.

## `POST /api/answer`

`{"request": "…", "session": "3", "key": "1", "mark": "9f…-0"}`

`key`는 `0`~`9`와 아래 `keys`에 적은 이름만 된다.

`text`를 함께 주면 직접 써서 답한다("Type something." 같은 고르기). 숫자 키하고만 된다. 키를 눌러 칸을 열고, 붙여넣고, 화면에 보이면 Enter를 누른다.
안 보이면 502 `not_written`과 `screen`: 키는 눌렸고 Enter는 누르지 않았다. 같은 번호로 다시 보내지 않는다.

서버는 지금 화면이 `mark`의 화면과 같을 때만 누른다. 200:

```json
{"typed": "1", "changed": true, "screen": { …/api/read(history 0)와 같은 모양… }}
```

- **`screen`을 바로 그리고 그 `mark`를 다음 답에 쓴다.** 화살표를 여러 번 누를 때 다시 읽지 않아도 된다. 한 번 쓴 `mark`는 다시 못 쓴다.
- `changed: false`는 0.6초 안에 화면이 그대로였다는 뜻이다. 저절로 다시 누르지 않는다.
- `screen`이 `null`이면 누르긴 했는데 화면을 못 읽은 것이다. `/api/read`를 부른다.

409 `changed`: 폰이 본 화면이 아니다. 누르지 않았다. `{"error": "changed", "message": "…", "screen": {…}}`의 `screen`을 그리고 사람이 다시 누르게 한다.
저절로 다시 보내지 않는다. 시계나 "12s"처럼 **저 혼자 세는 줄**은 서버가 알아보고 넘어간다(그때는 2.5초까지 걸릴 수 있다).

**멈추기**: 일하는 중에는 화면이 계속 바뀌어 `mark`가 맞을 수 없다. 그래서 `esc`와 `ctrl-c`만은 `mark` 없이 보낼 수 있다.
그 사이 질문이 떠 있으면(`blocked`) 누르지 않고 409 `changed`를 준다.

## `POST /api/keys`

걸음은 셋이다: `{"text"}`, `{"key", "times"}`, 그리고 `{"paste", "marked"}`. `paste`는 한 덩이로 간다. `marked`가 참이면 붙여넣기의 표(`ESC[200~`)로 감싼다. 프로그램이 그 표를 청했는지는 화면을 가진 폰이 안다. 제어 문자는 받지 않는다.

`{"request": "…", "session": "3", "do": [{"text": "안녕"}, {"key": "down", "times": 4}, {"key": "enter"}]}`

묻고 있지 않은 세션에 키와 "바로 친" 글을 차례대로 넣는다. `mark`가 없다: 한 글자마다 화면이 바뀌어 맞을 수 없다. 대신 **묻는 세션에는 아무것도 넣지 않는다.**
서버가 한 번 누를 때마다 바로 앞에서 상태를 다시 묻고, `blocked`면 거기서 멈추고 나머지를 버린다. 물음에는 `answer`만 답한다.

- `do`는 1~32개. 하나는 `text`이거나 `key`다. 모두 살펴본 뒤에야 첫 번째를 넣는다. 하나라도 틀리면 400이고 아무것도 가지 않는다.
- `text`: 비지 않고, 모두 합쳐 64KB까지. **제어 문자(줄바꿈, Esc, DEL 등)가 있으면 400.** 키는 이름으로만 누른다.
- `key`: `esc` `tab` `enter` `backspace` `up` `down` `left` `right` `home` `end` `pgup` `pgdn`과 글자 `a`~`z`. 앞에 `ctrl-` `alt-` `shift-`를 이 차례로 붙인다.
  - 글자에는 `ctrl-`나 `alt-`가 꼭 있어야 한다(`ctrl-b` `alt-p` `alt-shift-p` `ctrl-alt-b`). `ctrl-shift-`글자는 없다.
  - `tab`은 `shift-`만, `enter`와 `backspace`는 `alt-`만, `esc`는 아무것도 못 붙인다. 방향·Home·End·PgUp·PgDn에는 모두 된다.
- `times`: 1~50. 1보다 큰 것은 그냥 방향·`pgup`·`pgdn`·`backspace`만.
- `esc`와 `ctrl-x` 뒤에는 120ms, `backspace` 뒤에는 30ms를 띄운다. 그래서 Esc Esc와 ^X ^S는 한 요청에 담는다.

200 `{"done": 3, "stopped": null, "left": 0}`. `done`은 다 넣은 `do`의 수. 도중에 멈췄으면 `stopped`가 `blocked`나 `session_ended`이고, `do[done]`부터는 가지 않았다(되풀이하던 키는 몇 번 갔을 수 있다).
`stopped`가 `slow`면 다른 기계와의 줄이 느려 4초쯤에서 끊은 것이다. `do[done]`의 키를 `left`번, 그 뒤의 것을 그대로 새 번호로 보낸다. 물음도 끝도 아니라 페이지가 저절로 잇는다.
하나도 넣기 전이면 409 `blocked`·`session_ended`. 도중에 타래와 끊기면 502 `unknown`.
페이지는 답을 받은 뒤에 다음 것을 보낸다. 그사이 모인 것은 한 요청에 담는다.

## `GET /api/choices`

```json
{"list": "5c…", "folders": [{"n": 1, "name": "app", "path": "/src/app", "at": 1767000000000}, {"n": 0, "name": "api", "path": "/src/api", "at": 1766000000000, "near": true}],
 "accounts": [{"n": 0, "name": "회사"}], "programs": [{"n": 0, "name": "claude", "title": "Claude"}, {"n": 1, "name": "pi", "title": "pi"}, {"n": 2, "name": "shell", …}],
 "providers": [{"n": 0, "id": "home", "name": "집 서버", "program": "pi", "lacks": null, "models": ["qwen3-coder"]}],
 "recent": [{"folder": 0, "program": "pi", "provider": 0, "model": 0}], "full_access": true}
```

`full_access`: 새 세션이 허락을 묻지 않고 도는가(Mac의 설정 `session.full-access`.). 보여 주기만 하고, 폰에서 바꿀 수 없다.
`folders`는 보여 줄 차례다. `n`은 경로의 차례라서 자리와 다르고, 다른 프로젝트를 쓰는 동안에도 그대로다. `at`은 마지막에 쓴 때(ms)이고 모르면 없다. `near`면 거기서 시작한 적은 없고 쓴 것과 같은 부모 폴더에 있는 저장소이며, `at`은 마지막으로 작업한 때다. 까닭은 `docs/WHY.md` 235.
각각 첫 번째가 권하는 것이다. `folders`가 비었으면 Mac에서 먼저 한 번 시작해야 한다. `accounts`가 비었으면 계정을 묻지 않는다.
`programs`의 `never_asks`는 늘 묻지 않고 하는 프로그램이다(pi). 페이지는 그렇다고 말한다. `programs`의 `shell`은 이름이 아니라 Mac에서 쓰는 셸이다(`start::shell`, Mac의 새 세션에서 "셸"을 고른 것과 같다). 페이지는 "터미널"이라고 부른다. 늘 맨 끝이다.
나머지는 이 Mac에 있는 에이전트이고 최근에 쓴 것이 먼저다. 사람에게는 `title`을 보인다. 하나도 없으면 `claude`가 있다.
`providers`는 `program`이 쓸 수 있는 것이다. `lacks`가 `null`이 아니면 지금 쓸 수 없는 까닭의 글이다. `recent`는 그 폴더에서 그 프로그램으로 마지막에 고른 것이다.

`?host=desk`를 붙이면 그 기계의 것이다. 앱의 줄로 그 기계에 묻고, 답은 2분 동안 기억한다(번호가 그동안 같은 것을 가리켜야 한다). 그 기계의 battle이 옛것이면 `at`과 `near`가 없고 최근 폴더뿐이다. 최근 폴더가 넷보다 적으면 그 기계의 홈 폴더에 있는 것을 더한다: 폰은 경로를 쓸 수 없다.
`accounts`·`providers`도 그 기계의 것이다. 계정이 하나여도 있고, `first`가 거기의 기본이며, `no_login`이 참이면 시작한 뒤 로그인을 묻는다. 이름에 이메일은 없다. 없는 기계면 404 `no_such_machine`, 닿지 않으면 503 `offline`.
늘 `host`(누구의 것인가, 이 Mac이면 `null`)와 `machines`(`[{"name": "desk", "away": false, "load": {…}}]`, 켜 둔 기계만)가 있다. `load`는 아래 `gauges`의 숫자와 같고, 아직 모르거나 끊겼으면 `null`이다.

## `POST /api/run`

`{"request": "…", "list": "5c…", "folder": 1, "account": 0, "program": 0, "provider": 0, "model": 0, "text": "첫 글"}`

- 번호는 `choices`의 `n`, `list`는 그 답의 `list`. `account`는 없거나 `null`이면 계정을 정하지 않는다. `program`이 없으면 0.
  `text`가 없거나 비었으면 시작만 한다. 계정은 `claude`에만 쓰인다.
- `"host": "desk"`면 그 기계에서 시작한다. `list`와 번호는 `choices?host=desk`의 것이다. `session`을 주면 그 세션도 같은 기계의 것이어야 한다(아니면 400).
- `provider`가 없거나 `null`이면 그 프로그램의 설정대로다. `model`은 그 프로바이더의 `models`에서의 자리다. 없는 번호, 다른 프로그램의 프로바이더, `provider` 없는 `model`은 400. 프로바이더를 더하거나 고치는 길은 없다.
- `folder` 대신 `"session": "3"`이면 그 세션의 폴더에서 연다. `"project": true`를 더하면 그 세션이 속한 저장소의 폴더다(worktree가 아니라 처음 것). 경로는 서버가 타래에서 읽고, 폰은 경로를 보낼 수 없다.
  `folder`와 `session` 가운데 꼭 하나다. 둘 다이거나 둘 다 없으면 400, 없는 세션이면 404 `no_such_session`, 폴더가 없어졌으면 502 `not_started`.
- `shell`에 비지 않은 `text`를 주면 400이다. 명령으로 돌아 버리기 때문이다. `account`는 보지 않는다.
- 200 `{"id": "12", "mark": "16777232.8412", "ran": [{"host": null, "words": "claude --model opus …", "runs": true, "ms": 40, "said": []}]}`. `ran`은 여느라 돌린 명령과 그것이 한 말(끝의 네 줄까지)과 걸린 시간이고, 502 `not_started`에도 있다. 키도 환경 변수도 없다. `mark`는 `/api/sessions`의 것과 같고, 다른 기계면 `null`이다. 프로그램이 뜨는 대로 답한다. 첫 글은 그 뒤에 간다.
- 409 `choices_changed`: 그 사이 Mac의 목록이 바뀌었다. `{"error", "message", "choices": {…}}`로 다시 고르게 한다.
- 409 `too_many`: Mac에서 정한 세션 최대 수(`session.most`)만큼 열려 있다. `{"error", "message", "sessions": {"open": 8, "most": 8}}`. 사람이 그래도 열겠다고 하면 `"over": true`를 더해 다시 보낸다. 처음부터 붙여 보내지 않는다.
- 502 `not_started`: 시작하지 못했다. 까닭이 `message`에 있다.
- 502 `unknown`: 다른 기계에 부탁한 뒤 답을 못 받았다. 시작됐을 수 있다. 5분 안에 같은 것을 다시 누르면 새 번호라도 그 기계에는 앞의 번호로 가서 둘이 되지 않는다(그 기계의 battle이 이 뒤의 판일 때).

첫 글이 어떻게 됐는지는 `/api/read`의 `first`가 말한다.

```json
{"state": "waiting"}
{"state": "sent", "submitted": "observed"}
{"state": "not_sent", "error": "not_seen", "message": "…"}
```

`waiting`은 프로그램이 준비되기를 기다리는 중(30초쯤까지). `not_sent`면 폰이 그 글을 계속 쥐고 있다가 사람이 화면을 보고 보내게 한다.
로그인이나 "이 폴더를 믿습니까" 같은 질문이 먼저 뜨면 이렇게 된다. `not_seen`은 붙여넣었는데 화면에 안 보여서 Enter를 누르지 않은 것이다.
페이지는 `sent`이면서 `observed`일 때까지 첫 글을 지우지 않는다.

## `POST /api/lead`

`{"request": "…"}` → 200 `{"id": "12"}`. 리드 세션의 번호. 없거나 끝났으면 띄운다. 몇 번을 불러도 하나다. 안 되면 502 `not_started`.

`GET /api/lead`는 도는 리드가 무엇으로 도는지와 고를 수 있는 것을 준다. 도는 리드가 없으면 `{"id": null}`.

```json
{"id": "12", "list": "9f…", "now": {"program": "claude", "model": "sonnet", "account": 0}, "keeps": true,
 "agents": [{"value": "claude", "name": "Claude Code", "never_asks": false, "models": [{"value": "opus", "name": "Opus", "lacks": null}], "model": "sonnet", "account": 0}],
 "accounts": ["원래 로그인", "회사"]}
```

- `keeps`는 Claude의 모델이나 계정만 바꾸면 대화가 이어진다는 뜻이다. 그 밖에는 새 대화다. 계정은 차례의 번호로만 말한다. 하나뿐이면 `accounts`가 비어 있다.
- 바꾸기는 `POST /api/lead`에 `{"request": "…", "change": {"list": "9f…", "program": "claude", "model": "opus", "account": 1, "keeps": true, "yes": false}}` → 200 `{"id": "15"}`. 새 번호다. 20초쯤 걸릴 수 있고 페이지는 60초를 기다린다.
- `keeps`에는 **페이지가 사람에게 말한 것**을 적는다. 그 사이 달라졌거나 `list`가 옛것이면 하지 않고 409 `lead_changed`와 함께 `lead`에 지금 것을 준다.
- 409 `at_work`(`state`에 `working`·`blocked`): 사람에게 묻고 `yes: true`로 다시 보낸다. 409 `no_login`: 그 계정에 로그인이 없고, 말은 `message`에 있다. 502 `not_started`: 새것이 뜨지 못했고 옛 리드가 그대로다.
- 목록의 리드 줄에는 `runs`(`"Claude · Sonnet 5.6 · 회사"`)가 있다.

## `POST /api/close`

`{"request": "…", "session": "12"}` → 200 `{"worktree": true}`. 프로그램을 끝내고 세션을 목록에서 치운다. Mac의 "닫기 (worktree는 남기기)"와 같고, 끝난 세션이면 치우기만 한다.

- `worktree`는 그 세션의 폴더가 worktree이고 아직 있다는 뜻이다. **폴더나 빌드 결과를 지우는 길은 없다.** 다른 필드는 보지 않는다.
- 프로그램이 끝나기를 15초까지 기다린다. 페이지는 30초를 기다리고, 답이 없으면 다시 보내지 않는다.
- 404 `no_such_session`: 없는 세션, 이미 닫힌 세션, 잠깐 쓰는 터미널(목록에 없다). 페이지는 닫힌 것으로 본다.
- 502 `not_closed`: 닫지 못했다. 까닭이 `message`에 있다. 새 번호로 다시 해 볼 수 있다.

## `POST /api/again`

`{"request": "…", "session": "12"}` → 200 `{"id": "15", "mark": "…", "ran": [...]}`(`ran`은 `/api/run`의 것). 끝난 세션의 대화를 새 세션에서 잇는다. Mac의 "다시 열기"와 같고, 옛 세션은 목록에서 사라진다. 목록의 `comes_back`이 참인 세션에서만 된다. `by_mac`은 macOS가 끝냈다는 뜻이다. 안 되면 502 `not_started`이고 까닭이 `message`에 있다.

`{"host": "desk"}`를 `session` 대신 보내면 그 기계로 가는 줄을 지금 다시 이어 보라고 앱에 말한다. 답은 말했다는 것뿐이고(`{"host": "desk"}`), 이어졌는지는 `/api/sessions`의 `offline`이 없어지는 것으로 안다. 등록하지 않았거나 꺼 둔 기계면 404 `no_such_machine`.

## `gauges`: 남은 여유

`?list=1`로 물을 때 `sessions`와 `events`에 함께 온다. `own`(마지막에 연 세션의 계정), `others`, 그리고 Mac의 `cores`·`cpu`(쓰는 코어의 수, 모르면 `null`)·`memory`·`memory_used`·`disk`·`disk_free`(GB)와 `short_cpu`·`short_memory`·`short_disk`.
등록한 기계가 있을 때만 `host`(마지막에 연 세션의 기계, 이 Mac이면 `null`)와 `machines`(`[{"name": "desk", "away": false, "load": {같은 숫자}}]`)가 더 있다.

## `POST /api/leave`

`{}` → 200 `{}`. 이 브라우저(또는 홈 화면의 이 앱)의 등록과 알림만 지운다. 같은 폰의 다른 쪽은 남는다. 그 뒤로 이 토큰은 401이고, 열려 있던 `events`도 끊긴다. 본문은 보지 않고, 다른 기기는 지울 수 없다.

## 페이지 파일

`/`, `/app.css`, `/app.js`, `/chat.js`, `/drawing`, `/drawing.js`, `/file.js`, `/folders.js`, `/lead.js`, `/link.js`, `/picture.js`, `/push.js`, `/said.js`, `/sw.js`, `/term.js`, `/thumbs.js`, `/voice.js`, `/words.js`(여기까지는 `src/phone/api.rt`의 표 `PAGE`)와 `/theme.css`, `/icon.png`, `/manifest.webmanifest`, `/home.webmanifest`, `/yeoul.wasm`, `/view.js`. 파일을 더하면 표와 여기에 적는다. 빠지면 시험이 실패한다. `/said.js`는 페이지의 글이고, 폰이 보낸 `Accept-Language`에서 우리가 가진 첫 언어 하나만 담겨 간다. `/theme.css`는 Mac의 두 테마(밝음·어두움)에서 그때 만든 색이다.
`/view.js`와 `/yeoul.wasm`은 여울을 묶은 것이다(`src/phone/engine.rt`, `tools/phone-web.sh`가 만든다). 비밀이 없어 토큰 없이 준다.

`/theme.css`와 두 매니페스트를 뺀 모두에 `ETag`와 `Cache-Control: private, no-cache`가 붙는다. 브라우저가 두고 쓰되 열 때마다 같은지 묻고, 같으면 본문 없는 304다. 판이 바뀌면 바이트가 달라서 바로 새 파일이 간다.
`ETag`는 바이트를 센 것이다. `/said.js`에는 `Vary: Accept-Language`가 붙고 언어마다 `ETag`가 다르다. `/icon.png`는 그대로, `/yeoul.wasm`과 `/view.js`는 `br`로(받지 않으면 풀어서), 나머지는 gzip으로만 나간다. API의 답은 모두 `no-store`다.

주소의 `#/s/<id>`는 그 세션, `#/next`는 기다리는 것 가운데 맨 앞이다(알림을 누르면 여기로 온다). CSP가 이렇게 붙는다. 인라인 스크립트와 `style=""` 속성은 막힌다(CSSOM은 된다). `'wasm-unsafe-eval'`은 wasm을 돌리는 것만 풀고 글을 스크립트로 돌리는 것은 여전히 막는다.

터미널 속의 주소는 `link.js`가 가린다. `http` `https` `mailto`만 새 탭으로 열고(`noopener noreferrer`), 표시된 글과 가는 곳이 다르면 먼저 보인다. `localhost`와 보일 수 없는 파일은 "Mac에 있는 것"이라 하고 복사만 한다. 그림 파일(`.png` `.jpg` `.jpeg` `.gif` `.webp` `.heic`)의 이름과 `file:` 주소는 `POST /api/picture`로, 다른 파일의 이름은 `POST /api/file`로 가져와 크게 보인다. 누름이 Mac에서 여는 것은 없다.

```
default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; connect-src 'self'; img-src 'self' blob:; media-src 'self'; frame-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
```
