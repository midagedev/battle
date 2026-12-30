# Linux 판 (화면 없는 서버)

2026-12-29에 시작했다. 원격 Linux 기계에 실행 파일 하나를 두고, 그 기계의 세션을 Mac의 battle과 폰에서 쓴다. **Linux의 창은 없다.**
여기 적힌 것은 debian 13(커널 6.12, x86-64)을 통째로 흉내 낸 기계에 진짜 `ssh`로 이어서 해 본 것이다. 진짜 서버에서는 아직 해 보지 않았고, 에이전트는 가짜였다.

## 쓰는 법

**Mac에서**: 리드에게 "내 서버 추가해줘"라고 하거나(카드의 [더하기]), 설정의 기계 탭에서 "연결"과 [battle 놓기]. 한 번 누르면 놓고 잇는 것까지 끝난다.
누르기 전에 어디에 놓는지와 어디서 오는지가 적혀 있다. 파일이 오는 길은 셋이고 앞의 것부터다(까닭은 `docs/WHY.md` L4).

1. 이 Mac에 이 판의 파일이 있고(전에 고른 것) 앱에 적힌 SHA-256과 맞으면 사용자의 `ssh`로 보낸다. 해시를 모르는 시험 빌드는 확인할 수 없는 파일이라고 말하고 보낸다.
2. 없으면 **그 기계가** `curl`로 이 판의 릴리스에서 받고, 앱에 적힌 SHA-256과 맞을 때만 놓는다. Mac의 battle은 네트워크를 부르지 않는다.
3. 그 기계에 `curl`이나 인터넷이 없으면 브라우저로 받아 기계 탭의 [파일 고르기…]로 고른다. 릴리스로 낸 것이 아닌 앱도 이 길이다.

놓이는 곳은 언제나 `~/.local/bin/battle`이고, 거기에 battle이 아닌 파일이나 링크가 있으면 덮지 않고 그렇다고 한다. 새 판은 그 기계의 "…"에서 "battle 업데이트"(같은 길, 저쪽이 더 옛 판일 때),
파일로는 "다른 판의 battle 보내기…"다. 세션은 이어진다. 지우기는 "빼기…"에서 "battle까지 지우기"(열린 세션이 없을 때만 보이고, 지우기 직전에 그 기계에서 다시 본다).

**root로 들어가는 기계**: battle은 돌지만 **Claude Code는 root에서 풀 액세스(`--dangerously-skip-permissions`)를 거절한다**. battle은 이것을 피해 가지 않고,
카드에 미리 적고, 들어갈 수 있는 다른 계정이 있으면 그 이름을, 없으면 만드는 명령을 보인다. 보통 계정으로 연결하는 것이 맞다. root 그대로 쓰려면 물어보는 방식으로 시작한다.

**그 기계에서 손으로**: 해시는 같은 릴리스의 `SHA256SUMS`에 있는 것이다.

```sh
mkdir -p ~/.local/bin && cd ~/.local/bin
curl -fLo battle.new https://github.com/midagedev/battle/releases/latest/download/battle-linux-x64
echo "여기에-해시  battle.new" | sha256sum -c && chmod 755 battle.new && mv battle.new battle && ./battle check
```

지우기: 세션을 닫고 `battle daemon stop`, `rm ~/.local/bin/battle`. 남는 것은 `~/.tarae`(세션과 편지)와 `~/.config/battle`(설정)이다.

- sudo를 쓰지 않고, 셸 설정 파일을 고치지 않고, 포트를 열지 않고, 네트워크를 부르지 않는다(사람이 누른 위의 `curl` 한 번 말고).
- Claude와 다른 에이전트의 로그인은 그 기계에서 사람이 한다. battle은 옮기지 않는다.
- `battle check`는 그 기계에서 무엇이 되고 안 되는지 말한다.

## 필요한 것

- **x86-64이고 AVX2가 있는 CPU**(Intel은 2013년 Haswell, AMD는 2015년 Excavator부터). 없으면 첫 줄에서 `Illegal instruction`으로 죽으므로, Mac의 battle이 보내기 전에
  `/proc/cpuinfo`에서 `avx2 bmi1 bmi2 fma movbe abm`을 본다. 가상 머신은 CPU의 종류를 `host`로 하지 않으면 이것을 가리는 때가 있다.
- ARM64는 아래 aarch64에 따로 있다.
- x86-64에서는 glibc의 판은 상관없다. 정적 파일이라 alpine 3.25, debian 12·13, ubuntu 16.04의 파일들 위에서 같은 것이 돌았다. 커널은 모두 6.12였으니 **옛 커널은 모른다.**

## 되는 것

세션(열기·읽기·치기·크기·끊겼다 잇기), 상태(훅과 OSC), 세션끼리와 기계끼리의 편지, 리드가 맡기는 일, 워크트리와 `battle fetch`, 프로바이더(변수의
이름), CPU·메모리·디스크, 새 판으로 바꾸는 동안 세션이 이어지는 것.

**로그아웃**: 보통의 systemd에서는 세션이 산다(25분까지 봄). `KillUserProcesses=yes`인 기계에서는 로그아웃할 때 다 죽는다. `loginctl enable-linger`를 한 번
하면(sudo 없이 되었다) 데몬이 로그인의 묶음 밖으로 나가서 산다. battle은 이것을 대신 하지 않고 `battle check`가 말한다.

**자리가 없을 때**: 새 세션은 `No space left on device`라고 말하며 열리지 않고, 편지와 설정도 못 썼다고 말한다. 이미 연 세션은 계속 돌고(출력은 공유 메모리에
있다), 자리가 나면 다시 열린다. 8MB짜리 디스크를 채워서 해 보았다. `battle check`는 100MB보다 적게 남으면 말한다. 에이전트가 제 대화를 못 쓰면 어떻게 되는지는 모른다.

## 안 되는 것

- 창, 폰 서버, 되돌아보기, 테마. 폰은 Mac의 battle을 거쳐 본다. 기계가 하는 말은 영어다.
- OpenCode의 지난 대화 읽기(sqlite를 부를 수 없다). 기계를 껐다 켠 뒤 저절로 다시 열기. 끝난 세션은 Mac의 `restore.rt`로 적어 두므로, 이어진 Mac에서 사람이 하나씩 다시 연다(WHY 308). 이름을 대화의 첫 말에서 가져오는 것은 Claude Code와 pi만이다.
- 같은 시계 눈금(4ms) 안에 두 번 바뀐 설정 파일은 처음 것만 볼 수 있다.
- **aarch64(ARM) Linux**. 보내기 전에 그렇다고 말한다. 아래.

## 짓기

```sh
OPT=1 tools/linux/run.sh tools/linux/build.sh out/battle-linux-x64        # Mac에서. Docker 컨테이너 하나, 1분 반쯤
TEST=1 tools/linux/run.sh tools/linux/build.sh out/battle-linux-test      # 시험. 그 기계에서 tools/linux/test.sh 프로그램 tests.txt [낱말]…
```

- `src/`를 복사하고 `src/linux/`의 같은 이름 파일로 덮은 것이 소스다. 시스템에 닿는 것은 `src/system.rt`와 `src/linux/system.rt`처럼 짝이 있고, 이름이 같다.
  Mac의 파일에 함수를 더하면 짝에도 더한다.
- 컴파일러는 타래의 CI가 쓰는 것이고(`compiler.sh`가 해시를 본다) x86-64 프로그램이라 Mac에서는 QEMU로 돈다. **QEMU 10보다 오래된 것은 AVX2 계산이 틀려
  글자가 깨진다.** Docker에 든 것이 그렇다. 그것으로 짓거나 시험한 것은 믿지 않는다.
- 링크는 정적이고, 그 기계의 라이브러리를 부르는 함수(`getpwuid_r` 같은 것)가 섞이면 링크가 실패한다. 옛 glibc에서 바로 죽기 때문이다.
- 크기 6.5MB(6,474,848바이트), `gzip -9`로 2.7MB. glibc(LGPL 2.1)가 정적으로 들어 있다. 고지와 라이선스 글은 `resources/linux/THIRD_PARTY.txt`이고, 릴리스에는
  파일 옆에 `battle-linux-LICENSES.txt`로 간다. **다른 glibc로 다시 묶으려면** 그 glibc를 쓰는 C 컴파일러를 `CC`로 주고 `tools/linux/build.sh`를 돌린다.
- **내는 것**: `tools/linux/release.sh 폴더`가 파일, 고지, `SHA256SUMS`를 만든다. `tools/release.sh`가 Mac 앱보다 먼저 이것을 부르고, 그 해시를 앱에 넣는다
  (`LINUX_SUMS`). 앱은 제 판의 릴리스 주소(`…/download/v판/battle-linux-x64`)만 말하므로, 같은 릴리스에 바로 그 파일을 올려야 한다.

**시험할 기계**: `ssh`가 되고 지워도 되는 x86-64 Linux 하나. drive가 홈에 가짜 `claude`를 쓰고 battle을 지웠다 놓는다.
`host_add`는 부탁에서 카드, 저쪽 기계가 받기, 세션, 지우기까지 다 하는데, 릴리스를 대신할 HTTP 서버가 있어야 한다(파일 머리에).

```sh
BATTLE_SSH=/제-설정을-쓰는/ssh TO=box PROGRAM=/그-기계의/battle tools/drive.sh host_linux 그림-폴더
BATTLE_SSH=… TO=box FILE=$PWD/out/battle-linux-x64 tools/drive.sh host_put
```

## aarch64 (ARM64)

2026-12-29에 지었고 돈다. **기계어는 증명되지 않았다. 시험만이 근거다.** 진짜 ARM 서버에서는 해 보지 않았다.

```sh
ARCH=arm64 OPT=1 tools/linux/build.sh                 # Mac(Apple silicon)에서 바로. 40초쯤, out/battle-linux-arm64
ARCH=arm64 TEST=1 tools/linux/build.sh out/linux-arm64-test/battle-test
ARM64=1 tools/linux/release.sh 폴더                   # 두 파일과 고지 둘, SHA256SUMS
```

- 컴파일러는 [xymoxy/rattle](https://github.com/xymoxy/rattle)에 우리가 런타임 한 곳을 고친 것이고, x86-64의 것과 다르다. `../rattle-aarch64-linux`에 짓는 법과 아는 결함이 있고,
  `tools/linux/arm64.sh`가 그 컴파일러의 해시를 본다. 소스는 x86-64와 똑같이 `src/`에 `src/linux/`를 덮은 것이다.
- **그 기계의 glibc 2.34 이상**(Ubuntu 22.04, Debian 12부터)이 있어야 한다. 이 컴파일러로는 정적으로 묶지 못한다. 놓기 전에 `getconf`로 보고 없으면 그렇게 말한다.
  고지에는 그래서 glibc가 없고, 파일이 따로다(`battle-linux-arm64-LICENSES.txt`).
- 이 컴파일러에 없는 시스템 호출은 컴파일 오류 없이 `ENOSYS`를 답한다. 짓고 나서 실행 파일을 읽어, 그런 호출이 하나라도 있으면 빌드가 실패한다. 지금은 없다.
- 크기 12.2MB로 x86-64의 두 배쯤이다. 11.8MB가 기계어이고, 기호·디버그 정보·섹션 표는 이미 없어서 `strip`으로 줄 것이 없다.
- 스택: `host_linux`를 도는 동안 스레드는 8MB 가운데 164KB, 주 스레드는 208KB까지 썼다(0.2초마다 본 값. 아래에 막아 둔 쪽이 있는 자리만 셌다). 이 컴파일러의 프레임은 x86-64보다 크다.
- 해 본 것: Docker의 debian 13과 ubuntu 24.04에서 단위 시험 427개(ubuntu에서는 418개일 때), debian 13에서 `host_add`·`host_put`·`host_linux`(20만 줄, 한글, 편지, 끊겼다 잇기). 메모리 순서가 Apple의 것보다 느슨한
  CPU, 16·64KB 페이지, 며칠 동안 도는 것은 모른다.
- 릴리스에 이 파일이 없으면 앱은 그런 기계에 "battle이 없습니다"라고 한다. 넣을지는 릴리스마다 정한다.
