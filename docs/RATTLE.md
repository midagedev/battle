# Rattle로 쓰기

2026-12-23에 실제로 해 본 것만 적었다. 언어 설명은 컴파일러 레포의 `rattle/docs/GUIDE.md`와 `REFERENCE.md`,
C 호출 규칙은 `rattle/compiler/backend/abi/ffi/README.md`가 정본이다.

## 컴파일러

공식 Rattle은 Linux x86-64만 지원한다. Mac용은 [punnerud/rattle-macos](https://github.com/punnerud/rattle-macos)이다. `~/.cache/battle-rattle`에 있다.

| 자리 | 내용 |
|---|---|
| `bin/rattle` | 배포 `rattle-native-aarch64-macos-2026-12-22b`, sha256 `05f614ad5bede6a1458276c4a89bca8214e7f8834dce2878b129820a6de05654` |
| `share/rattle/rattle-lib-aarch64-macos` | 그 배포의 라이브러리 묶음 |
| `port` | 커밋 `e55aea599`의 `rattle/library`·`tools`·`compiler/backend/runtime`·`bazel/harness`만 받은 것. 그래서 문서는 없다 |

쓰기 전에 빌드 스크립트, 런타임이 부르는 함수, 실행 파일의 가져오기 목록을 봤고
문제를 찾지 못했다. 실행 파일 전체를 읽은 것은 아니고, 재현 빌드 기록은 취소된 것뿐이라 같은 파일이 다시 나오는지는 모른다.
**다른 배포로 바꿀 때는 해시와 이 점검을 다시 한다.**

빌드는 `--baseline`(최적화 없음)이고 증명은 하지 않는다(`--unproved`). `OPT=1`은 최적화한다. 여울이 27~36배 빨라지니 **속도는 `OPT=1`로 잰다.** 설치판도 이것으로 만든다.

## 확인한 것 (`examples/window.rt`)

- `extern "C" fn`을 `class_addMethod`에 넘기면 AppKit이 그것을 부른다. `CGRect`와 `NSRange`를 인자로 받고 돌려주는 것도 맞다.
- `objc_msgSend`는 **인자 모양마다 `#[link_name = "objc_msgSend"]`로 따로 선언한다.** 함수 포인터를 transmute하는 것보다 안전하다
  (`repr(transparent)` 구조체와 `Option<&T>`는 포인터로 부를 때 다르게 넘어간다).
- 다른 스레드에서 `performSelectorOnMainThread:`로 화면 스레드를 깨우기. 100번 불러 100번 왔다.
- CoreText로 한글을 포함해 24줄을 다시 그리는 데 1.2ms(중앙값, 글자 캐시도 최적화도 없이).
- `NSTextInputClient`는 메서드가 하나라도 빠지면 예외로 죽는다. 예제에 없는 것: `unmarkText`, `characterIndexForPoint:`,
  `attributedSubstringForProposedRange:actualRange:`.

## 언어에서 걸리는 것

- **`.rt`의 타입은 기본이 linear다.** 버려도 되면 `#[derive(Drop)]`을 붙인다. 안 붙이면 "a value that can't be dropped is lost here".
  제네릭은 `T: Drop`.
- 소스에 `\x1b` 같은 제어 문자를 **그대로** 넣을 수 없다. 이스케이프로 쓴다.
- 없는 것: `static mut`, `union`, `#[link]`, `extern` 블록 안의 `static`, 가변 인자 `...`, 절차 매크로, 패키지 관리자.
  - 프레임워크는 `tools/build.sh`의 `cc` 줄에 붙인다.
  - `NSForegroundColorAttributeName` 같은 전역 상수는 `extern`으로 못 읽는다. `dlsym`으로 얻거나 값 문자열을 쓴다.
  - 전역 상태는 `Mutex`나 atomic에 둔다.
- 가변 인자 C 함수는 두 방법이 있다. `.rt`에서는 가변 인자가 시작되는 자리에 `()` 인자를 둔다. rustc로도 컴파일되는 소스에서는
  타래의 `sys/c/macos.rs`처럼 레지스터를 먼저 채운다.
- **표준 라이브러리는 Mac에서도 오류 번호를 Linux 번호로 읽는다.** C가 준 `errno`를 `Error::from_raw_os_error`에 그대로 넣으면
  35(EAGAIN)가 `WouldBlock`이 아니다. 타래의 `error_of`를 본뜬다. 타래 keeper가 이 때문에 20KB부터 입력을 잃었고, 고쳤다.
- **검사는 `#![dialect(Rust)]`이 켠다.** 없으면 Rattle은 증명됐다고 믿는다: `254u8 + 2`는 0이 되고, 길이 3인 slice의 `[10]`은
  아무 값이나 읽고 계속 간다. `src/lib.rt`의 한 줄을 아래 모듈이 모두 물려받으니 **새 모듈에는 아무것도 적지 않는다**. 줄이 빠지면
  `phone::guard`의 시험 둘이 실패한다.
  - 다른 crate는 물려받지 않는다. `src/main.rt`와 `examples/*.rt`는 저마다 맨 위(`//!` 다음)에 적는다. 없으면 앱의 타입에 `==`도 안 된다.
  - `std::sync`의 `lock()`은 `Result`를 주게 된다. `.unwrap()`을 붙이지 말고 `use std::lang::rust::native::sync::{Arc, Mutex}`로 쓴다.
  - 검사하지 않는 것: `const`·`static`의 식, `vec::at`처럼 `requires`가 있는 함수.
- 최적화 빌드는 작은 함수를 부르는 자리마다 베낀다. 수백 곳에서 부르면 `#[inline(never)]`를 붙이고 크기를 잰다(`docs/SIZE.md`의 "줄인 것").
- `include!`와 `include_bytes!`는 없다. 바이트는 빌드가 소스로 만든다(`tools/pack.py`).
- 끝을 기다리지 않는 스레드는 `crate::thread::aside`로 띄운다. `std::thread::spawn`은 클로저마다 1.5KB다.
- **패닉은 어디서 나든 프로세스 전체를 끝낸다**(status 132). 되감지 않고 `Drop`도 돌지 않으며 잡을 수 없다. 다른 스레드, AppKit이 부른
  함수, 잠금을 쥔 때가 다 같다. 앱이 끝나도 세션은 데몬과 keeper가 쥐고 있다. 그러니 파일·화면·네트워크에서 온 수는 패닉하지 않게 센다:
  시각과 개수는 `saturating_*`, 다시 적어 둘 번호는 `checked_add`와 오류, 자리는 `get`. 망가진 파일 하나가 켤 때마다 앱을 끝내면 안 된다.
- `eprintln!`은 stderr를 읽던 쪽이 사라지면 패닉한다. 오래 사는 프로세스는 `src/phone.rt`의 `note`처럼 실패를 무시하고 쓴다.
- 함수 포인터를 `usize`로 캐스트할 수 없다. 필드를 함수 포인터 타입으로 선언한다.
- AppKit이 부르는 함수 안에서 `RefCell`이나 `Mutex`를 쥔 채 AppKit을 부르지 않는다.
  AppKit이 다시 우리를 불러 같은 것을 잡는다.
- 프로세스 시작은 공식 std에 없지만 이 포트에는 있다(`std::os::darwin::process::Command`). 써 보니 잘 된다.
- `Metadata::created()`는 Mac에서 늘 오류다. 파일을 구별할 때는 `dev`와 `ino`를 쓴다.
- `--env CRATE/NAME=값`이 `env!`의 값이다.
- `Mutex`는 차례를 지키지 않는다. 풀자마자 다시 잡는 스레드가 있으면 다른 스레드가 0.5초씩 굶는다. 기다리는 동안만 쥐는 `turn` 잠금을 하나 더 둔다(`src/attach.rt`).
- 한 식에서 잠그는 함수를 두 번 부르면 스스로 멈춘다. 값을 먼저 `let`으로 꺼낸다.
- 데몬 프로세스 안의 스레드에서 패닉하면 데몬이 죽는다. `src/talk.rt`의 나르는 스레드에는 `unwrap`과 인덱싱을 쓰지 않는다.
- 링크하지 않은 프레임워크는 `dlopen`·`dlsym`으로 쓴다(`src/phone/push.rt`의 `security`). 우리가 만든 스레드에는 autorelease pool이 없다.
- `tarae::json::Value`는 `.rt`에서 `==`가 안 된다. 글로 바꿔 비교한다.
- `match X.lock().clone() { … }`는 잠금을 `match`가 끝날 때까지 쥔다. 먼저 `let`으로 꺼낸다.
- `Command::args`는 `&[&str]`만, `Command::new`는 `&str`만 받는다.
- `Mutex`와 `Condvar`는 `std::lang::rust::native::sync`에서 가져온다(위 "검사"). `lock()`이 가드를 바로 준다. `Condvar`에는 `wait`·`wait_while`만 있고 시간 제한이 없다.
- 넘겨받은 클로저를 버릴 수 있는 자리(`Option::map(f)` 등)에는 `impl FnOnce() -> R + Drop`이 필요하다.
- `.rs` 크레이트(여울)의 타입에 `==`가 안 될 때가 있다(`CellWidth`). `matches!`를 쓴다. `map(str::to_owned)`는 모호하다. 클로저를 쓴다.

- 여울의 `LinkId`도 `==`가 안 된다. `.number()`로 비교한다. `assert_eq!(Vec<String>, ["글"])`은 컴파일되지 않는다. `join`해서 비교한다.
- 실패한 `assert!`는 파일·줄·메시지를 stderr에 적고 `status 132`로 끝난다. `#![dialect(Rust)]`이 없는 프로그램은 아무것도 적지 않는다.
- std 소켓의 읽기 시간 제한은 `WouldBlock`으로 온다. 직접 부른 C 함수의 `errno`만 번호가 Mac의 것이다. SIGPIPE는 런타임이 무시한다.
- `&mut dyn Write`를 가진 구조체도 `#[derive(Drop)]`이 필요하다.
- `JoinHandle::join()`은 `Result<값, Infallible>`이다. `.join().unwrap()`. 패닉한 스레드는 프로세스를 끝내므로 `Err`는 오지 않는다.
  스레드가 `Result`를 돌려주면 `join().is_ok()`는 컴파일되지만 늘 참이다.
- `Command`에 이름만 주면 자식에게 준 PATH가 아니라 battle 자신의 PATH에서 찾는다. 절대 경로를 준다. `output()`은 stdout을 다 읽고 stderr를 읽어서 멈출 수 있다. 본보기는 `src/worktree.rt`의 `run`이다.
- `canonicalize`는 대소문자와 한글 자모 분리를 맞춰 주지 않는다. 같은 파일인지는 `dev`와 `ino`로 본다.
- `Command`에는 `setsid`와 시간 제한이 없고 `kill`은 자식 하나만 죽인다. 손자까지 정리하려면 `src/env.rt`의 `start`처럼 `posix_spawn`을 쓴다.
- ObjC 블록은 `src/notify.rt`의 `Block`처럼 만든다. `arrayWithObjects:` 같은 가변 인자 메서드는 부르지 않는다.
- ZWJ(U+200D)는 소스에 그대로 못 넣는다. `\u{200d}`로 쓴다.
- `#[repr(C)]` 구조체도 지역 변수로 쓰면 `#[derive(Drop)]`이 필요하다.

## AppKit에서 걸리는 것

- 앱이 뒤에 있으면 합성 `mouseDown:`이 직접 만든 뷰에 가지 않는다. 뷰가 `acceptsFirstMouse:`에 YES를 주면 간다.
- 창의 맨 위 28pt(제목 막대 자리)에서는 AppKit의 틀이 가진 "한 번 누름" 인식기가 `mouseDown:`을 붙들고, 짧게 누르면 삼킨다. 0.5초 넘게 누르거나 끌 때만 뷰에 온다. 거기서
  누를 것이 있으면 그 뷰에 `NSClickGestureRecognizer`를 따로 단다. `NSButton`은 제 것이 있어 괜찮다.
- 편집 중인 `NSTextField`를 품은 뷰를 숨기면 AppKit이 `controlTextDidEndEditing:`을 부른다. 편집을 먼저 닫는다.
- CTLine의 색은 `CTForegroundColor`에 `CGColor`로 준다. 뒤집힌 뷰에서는 텍스트 행렬 `{1,0,0,-1,x,y}`로 자리를 잡는다.
- SF Symbol을 `configurationWithHierarchicalColor:`로 칠하면 채운 모양이 흐려진다. 투명 레이어에 그린 뒤 SourceIn으로 칠한다.
- 악센트를 시작하는 키(Option+e)는 `characters`가 비어 있다. 그래도 입력기에 준다.
- `daemon.stop`의 답은 데몬이 끝나기 전에 온다. 새 데몬은 그 연결이 닫힌 뒤에 띄운다.
- Apple silicon에서 `NSTextAlignment`는 가운데 1, 오른쪽 2다.
- 단추와 팝업은 시스템의 "키보드 탐색"이 꺼져 있으면 Tab이 건너뛴다. `canBecomeKeyView`와 `acceptsFirstResponder`를 덮어쓴다.
- 활성이 아닌 창에서는 세그먼트가 방향키를, 창이 Tab을 처리하지 않는다. 시트의 `sendEvent:`에서 직접 처리한다.
- 시트는 별도 창이다. 시험은 `Driver { app, window: restore::sheet().unwrap() }`로 키를 보내고, PNG는 `contentView`의 `superview`를 뜬다.
- 뷰마다 `setClipsToBounds:`를 켠다. 끄면 `drawRect:`가 뷰보다 큰 영역을 받아 옆 뷰 위에 칠한다.
- ⌘ 단축키는 창의 `sendEvent:`가 아니라 `performKeyEquivalent:`에서 받는다. 한글 자판에서는 글자가 `ㅈ`이므로 키 코드도 본다. 시트가 떠 있어도 ⌘↑↓는 메뉴로 새므로 시트의 `performKeyEquivalent:`에서 삼킨다.
- 누르고 있는 Enter가 다음 물음까지 답하지 않게 `isARepeat`을 거른다.
- `objc_msgSend` 모양은 `src/mac/objc.rt`에 모은다. 없는 모양은 쓰는 파일에 `unsafe extern "C"`로 따로 선언하고 보고서에 적는다.
- `NSTextField`는 조합 중인 글자를 `controlTextDidChange:`로 알리지 않는다. 편집기 `textStorage`의 `NSTextStorageDidProcessEditingNotification`을 받고, 처리는 다음 차례로 미룬다.
- 글 칸의 Return과 Esc는 `control:textView:doCommandBySelector:`에서만 받는다. 거기 온 것은 입력기가 남긴 것이다: 한글은 음절을 넣은 뒤 `insertNewline:`을 넘기고, 일본어·중국어는 낱말을 고른 Return을 넘기지 않는다.
  키가 눌릴 때의 `hasMarkedText`를 적어 두고 거르면 한글에서 두 번 눌러야 한다. 기본 단추의 `\r`도 입력기보다 늦게 온다. 시험은 `Driver::return_in_hangul`과 `return_in_kana`로 한다.
- 한글 자판에서는 ⌃N·⌃P가 `moveDown:`·`moveUp:`으로 오지 않는다. 키 코드로 본다. ⌘와 함께면 라틴 글자가 온다.
- 앱이 뒤에 있으면 `isKeyWindow`는 늘 NO이고 창이 키를 잃었다는 알림도 오지 않는다. 다른 창이 글자를 받기 전에 `view::finish_composing`을 직접 부른다.
- 같은 이름의 `tools/drive.sh` 시험 둘을 동시에 돌리지 않는다. 폴더가 겹친다.
