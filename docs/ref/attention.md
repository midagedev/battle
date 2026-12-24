# 에이전트는 열 개, 주의는 하나

코딩 에이전트를 여럿 돌리면 시간은 남는데 주의가 모자랍니다. 하나가 묻고, 다른 하나가 끝나고, 그사이 내가 뭘 하던 중이었는지 잊습니다.

[battle](https://github.com/midagedev/battle)은 그런 세션들을 한 화면에 모아 두는 Mac 앱입니다. 화면을 정하기 전에 주의와 끼어듦, ADHD에 관한 연구를 읽고, 같은 일을 겪는 사람들의 글도 찾아봤습니다. 무엇을 가져왔고, 무엇은 아직 모르는지 적습니다.

<picture data-wide="calls-wide">
  <source media="(prefers-color-scheme: dark)" srcset="../pictures/attention/calls-dark.png">
  <img src="../pictures/attention/calls-light.png" width="400" alt="세션 목록. 다섯 세션이 답을 기다리는데 노랗게 칠해진 줄은 하나뿐이다.">
</picture>

*다섯이 답을 기다리지만 노란 줄은 하나입니다. 그림은 모두 진짜 앱이고, 안의 세션은 꾸민 것입니다.*

**짧게 말하면**

- 한 번에 하나만 부릅니다.
- 돌아오면 내가 하던 말이 보입니다.
- 기억하는 일은 화면이 맡습니다.
- 조용히 할 수 있지만, 숨기지는 않습니다.
- 움직임을 아낍니다.
- 다 차면, 더 열기 전에 묻습니다.
- 닫는 일은 가볍게, 되찾는 길은 가까이 둡니다.
- 점수를 매기지 않습니다.

이 글은 진단이나 치료에 관한 것이 아닙니다. battle이 주의에 도움이 되는지 연구한 사람도 아직 없습니다. 아래의 연구는 대부분 다른 상황에서 한 것이고, 화면으로 옮긴 것은 저희의 판단입니다.

## 1. 한 번에 하나만 부릅니다

여럿이 똑같이 급해 보이면, 어디로 갈지 고르는 일이 하나 더 생깁니다. 그래서 가득 찬 노랑은 화면에 하나만 둡니다. 새로 묻는 세션이 생겨도 그 노랑은 옮겨 가지 않습니다. 가서 보고 나면, 남은 것 중 가장 오래 기다린 세션이 노래집니다.

병원 기록을 본 연구에서는 진료 중에 뜨는 권고 알림이 하나 늘 때마다 의료진이 그것을 받아들일 가능성이 30%씩 줄었습니다. 같은 알림이 되풀이될수록 더 줄었습니다 ([Ancker 외, 2017](https://doi.org/10.1186/s12911-017-0430-8)).

**어디까지 믿을 만한가.** 병원에서 알림의 수를 본 연구이지, 화면의 색을 본 것이 아닙니다. 최근 것과 오래된 것 중 무엇이 먼저 불러야 하는지 견준 연구는 찾지 못했습니다. 오래된 것을 고른 까닭은 하나입니다. 최근 것부터 부르면 오래된 것은 끝없이 밀립니다.

## 2. 돌아오면 내가 하던 말이 보입니다

자리를 비웠다 돌아온 사람이 잃어버린 것은 에이전트의 상태가 아니라 **자기가 하려던 것**입니다. 그래서 한동안 떠났던 세션을 열면 아래쪽에 내가 마지막에 시킨 말과 지금 묻는 말이 나옵니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../pictures/attention/back-dark.png">
  <img src="../pictures/attention/back-light.png" width="460" alt="세션 아래에 42분 전에 내가 시킨 말과 지금 묻는 말이 나란히 있다.">
</picture>

*42분 만에 돌아온 세션입니다. 위로 거슬러 올라가 읽지 않아도 됩니다.*

- 하던 프로그래밍이 끊긴 개발자들에게 그동안 한 일을 자동으로 보여 주니, 메모만 보고 돌아온 쪽보다 과제를 끝낸 비율이 두 배였습니다 ([Parnin·DeLine, 2010](https://doi.org/10.1145/1753326.1753342)).
- 돌아올 자리를 붉은 화살표로 뚜렷이 표시하면 도움이 됐지만, 커서만 그 자리에 두는 은근한 표시는 없는 것과 같았습니다 ([Trafton 외, 2005](https://www.interruptions.net/literature/Trafton-HFES05.pdf)). 그래서 작은 회색 글씨로 숨겨 두지 않았습니다.

요약은 만들지 않습니다. 실제로 한 말을 그대로 옮깁니다. 모델이 쓴 요약은 틀릴 수 있기 때문입니다.

**어디까지 믿을 만한가.** 재개를 다룬 실험은 대개 몇 초에서 1분쯤 끊긴 상황입니다. 에이전트를 몇십 분 두었다가 돌아오는 일과는 다릅니다.

## 3. 기억하는 일은 화면이 맡습니다

“이따 답해야지” 하고 넘어간 물음은 잊기 쉽습니다. ADHD인 성인 29명과 그렇지 않은 24명을 견준 연구에서, ADHD인 쪽은 자기가 하려던 일을 덜 떠올리고 덜 해냈습니다 ([Altgassen 외, 2019](https://doi.org/10.1007/s12402-018-0273-x)). 하려는 일을 머리 밖에 적어 두는 것은 누구에게나 잘 듣는 방법입니다 ([Gilbert 외, 2023](https://doi.org/10.3758/s13423-022-02139-4)).

그래서 봤지만 답하지 않은 물음은 제자리에 그대로 남습니다. 다시 부르지도, 시간이 지났다고 붉어지지도 않습니다. 답하면 내려갑니다.

지금 답할 수 없으면 직접 미룰 수도 있습니다. “지금 하는 세션이 끝나면”과 “30분 뒤”, 둘뿐입니다. 못 끝낸 일은 다른 일을 하는 동안에도 머리에 끼어드는데, 언제 어떻게 할지 구체로 정한 사람에게서는 그 끼어듦이 사라졌습니다 ([Masicampo·Baumeister, 2011](https://doi.org/10.1037/a0024192)).

**어디까지 믿을 만한가.** 늘 같은 자리에 있는 표시는 며칠이면 눈에 안 들어온다는 말도 있습니다 ([면담 연구, 2026](https://arxiv.org/html/2603.17258v1)). battle의 표시도 그렇게 될지는 써 봐야 압니다.

## 4. 조용히 할 수 있지만, 숨기지는 않습니다

⇧⌘F를 누르면 집중을 시작합니다. 노란 줄과 알림이 멈추고, 다른 세션은 가라앉습니다. 대신 맨 위에 “집중 · 기다림 5”라는 한 줄은 남깁니다. 끝내면 그동안 온 것이 제자리에 그대로 있습니다.

<picture data-beside="calls-top">
  <source media="(prefers-color-scheme: dark)" srcset="../pictures/attention/focus-dark.png">
  <img src="../pictures/attention/focus-light.png" width="300" alt="집중하는 동안의 목록. 노란 줄이 없고, 맨 위에 집중, 기다림 5라고 적혀 있다.">
</picture>

*맨 위 그림과 같은 세션들입니다. 다섯이 기다리지만 아무것도 부르지 않습니다.*

그 한 줄을 남긴 까닭이 있습니다. 237명이 2주 동안 폰 알림을 받는 방식을 바꿔 봤습니다. 하루 세 번 묶어 받은 사람들은 덜 산만하고 스트레스도 낮았습니다. 그런데 알림을 **아예 끊은** 사람들은 오히려 불안이 늘었습니다 ([Fitz 외, 2019](https://doi.org/10.1016/j.chb.2019.07.016)).

25분 같은 시간 틀은 두지 않았습니다. ADHD, 자폐, 불안 장애가 있는 학생 27명의 면담에서, 고정된 시간 틀이 자기 리듬과 맞지 않아 자책이 커질 수 있다는 결과가 나왔습니다 ([Hariadi 외, 2026](https://doi.org/10.1145/3772318.3790801)).

**어디까지 믿을 만한가.** 폰 알림 연구는 참가자가 스스로 매긴 값입니다. 코딩하는 상황도 아니었습니다.

## 5. 움직임을 아낍니다

눈을 끄는 것은 계속 움직이는 것보다 **움직이기 시작하는 순간**입니다 ([Abrams·Christ, 2003](https://doi.org/10.1111/1467-9280.01458)). 그래서 battle은 움직임을 사람을 부를 때를 위해 아껴 둡니다. 세션을 바꿀 때는 아무것도 미끄러지지 않고, 목록의 줄은 저절로 자리를 옮기지 않습니다.

여러 세션을 나란히 펼쳐 두면 옆에서 글이 계속 흐릅니다. 글을 고치면서 옆의 흐르는 글을 함께 보게 한 실험에서, 쉼 없이 흐르는 쪽이 흘렀다 멈추는 쪽보다 더 방해가 됐습니다 ([Maglio·Campbell, 2000](https://www.interruptions.net/literature/Maglio-CHI00-p241-maglio.pdf)). battle에도 터미널 여섯을 나란히 놓는 화면이 있었지만 0.1.2에서 없앴습니다. 지금은 목록 하나와 보고 있는 세션 하나뿐이고, 다른 세션이 어떤지는 목록의 한 줄이 말합니다.

**흔한 오해 하나.** “ADHD라면 화면을 비워야 한다”는 말은 연구와 조금 다릅니다. 관계없는 그림이 끼어들면 ADHD인 성인이 더 느려졌지만, 봐야 할 것이 촘촘할 때는 그 방해가 줄었습니다 ([Forster 외, 2014](https://doi.org/10.1037/neu0000020)). 덜어 낼 것은 정보가 아니라 **지금 일과 관계없이 튀는 것**입니다.

**어디까지 믿을 만한가.** 흐르는 글이 ADHD인 사람에게 더 방해되는지 잰 연구는 찾지 못했습니다.

## 6. 다 차면, 더 열기 전에 묻습니다

세션은 여는 데 몇 초면 되지만 저절로 닫히지는 않습니다. 그래서 쌓입니다. 하나로 시작한 아침이 저녁에는 스무 개가 되고, 저장소의 작업 폴더(worktree)도 그만큼 늘어납니다. 하나하나는 가벼운데, 다 합치면 무엇이 아직 필요한지 가려내는 일이 새로 생깁니다.

몇 개면 충분한지는 바쁠 때보다 미리 정해 두는 편이 쉽다고 봤습니다. battle에는 한 번에 열어 둘 세션의 최대 수가 있습니다. 기본은 8개이고, 바꾸거나 끌 수 있습니다. 다 찼을 때 하나를 더 열려고 하면 먼저 묻습니다.

그때는 이 순서를 권합니다.

1. **쉬는 세션을 닫습니다.** 오래 쉰 것부터 한 장씩 나옵니다. 내가 시킨 말과 마지막 답을 보고 닫을지 정합니다. 자리가 나면 하려던 새 세션이 이어서 열립니다. 치우다가 원래 하려던 일을 잊지 않게 하려는 것입니다.
2. **쉬는 것이 없으면 기다리는 세션에 답합니다.** 멈춰 있던 에이전트가 다시 일합니다.
3. **모두 일하는 중이면 기다립니다.** 하나가 끝나면 거기서 이어 가면 됩니다.
4. **그래도 급하면 이번만 하나 더 엽니다.** 최대 수는 그대로라서 다음에 또 묻습니다.

막지 않고 묻는 까닭이 있습니다. 막으면 급할 때 최대 수를 올려 버리고, 다시 내리지 않게 됩니다. 에이전트가 스스로 세션을 열 때는 다릅니다. 다 차면 열지 못하고, 최대 수를 바꿀 수도 없습니다.

이탈리아 판사들을 본 연구에서, 제비로 나뉜 배당 때문에 더 많은 재판을 나란히 진행하게 된 판사는 비슷한 사건들을 끝내는 데 더 오래 걸렸습니다 ([Coviello 외, 2010](https://doi.org/10.3386/w16502)). 개발팀 다섯의 일감 8천여 개를 본 연구에서도, 벌여 둔 일이 적을 때 하나하나가 더 빨리 끝났습니다 ([Sjøberg, 2018](https://doi.org/10.1145/3239235.3239238)).

**어디까지 믿을 만한가.** 같은 개발팀 연구에서 **생산성은 오히려 벌여 둔 일이 많을 때 높게** 나왔고, 알맞은 수가 몇인지는 정하지 못했습니다. 둘 다 사람이 직접 하는 일을 본 것이지 에이전트에게 맡긴 일이 아닙니다. 8이라는 수도 연구에서 나온 것이 아니라 저희가 고른 출발점입니다. 권하는 순서도 저희의 판단입니다.

## 7. 닫는 일은 가볍게, 되찾는 길은 가까이 둡니다

다 쓴 세션인데도 닫기 망설여질 때가 있습니다. 나중에 필요할 것 같고, 저장하지 않은 것이 있을 것 같습니다. 그런 세션은 하나씩 남아 목록을 채웁니다.

없어질지 모르는 선택지는 별로 끌리지 않는 것이라도 붙들게 됩니다. 문을 여는 게임으로 한 실험 넷에서, 사람들은 곧 사라질 문을 열어 두려고 노력과 돈을 더 썼습니다. 저자들은 그 까닭을 여지를 남기고 싶어서라기보다 **잃기 싫어서**라고 봤습니다 ([Shin·Ariely, 2004](https://doi.org/10.1287/mnsc.1030.0148)). 브라우저 탭을 본 연구에서도 열어 두려는 마음과 닫으려는 마음이 맞섰습니다. 주의가 모자라 닫고 싶은데, 닫는 데에는 감정의 값도 들었습니다 ([Chang 외, 2021](https://doi.org/10.1145/3411764.3445585)).

그래서 “정말 닫을까요?”라고 다그치는 대신, 닫아도 잃는 것이 적게 만들었습니다.

- **누르면 바로 사라집니다.** 쉬는 세션과 끝난 세션은 묻지 않고 닫습니다. 정리는 뒤에서 합니다.
- **되찾을 수 있습니다.** ⇧⌘T를 누르면 방금 닫은 세션이 맨 위에 있습니다. 대화도, 커밋하지 않은 파일도 돌아옵니다.
- **폴더도 함께 치웁니다.** battle이 만든 작업 폴더에 남은 것은 따로 보관하고 폴더는 지웁니다. 안전하게 보관할 수 없으면 폴더를 그대로 두고 까닭을 말합니다.
- **잃을 것이 있을 때만 묻습니다.** 일하는 중이거나, 답을 기다리거나, 셸처럼 다시 열 수 없는 세션입니다. 그때도 한 번입니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../pictures/attention/close-dark.png">
  <img src="../pictures/attention/close-light.png" width="344" alt="세션 옆의 작은 카드. 메일 세션이 아직 일하는 중이고, 닫으면 하던 일이 멈추며, 언제든 다시 열 수 있고, 커밋하지 않은 파일 2개도 보관한다고 적혀 있다.">
</picture>

*일하는 세션을 닫으려고 할 때의 카드입니다. 무엇이 멈추고 무엇이 남는지 말합니다.*

묻는 일을 아낀 까닭도 있습니다. 자주 보는 알림에 무뎌지면, 그 무뎌짐이 처음 보는 중요한 경고로까지 번졌습니다 ([Vance 외, 2019](https://www.usenix.org/conference/soups2019/presentation/vance)). 닫을 때마다 물으면 정말 잃을 것이 있는 날에도 읽지 않고 누르게 될 것입니다.

쉬는 세션을 battle이 알아서 닫지는 않습니다. 오래됐다고 재촉하지도 않습니다. 무엇이 끝났는지는 그 일을 시킨 사람이 정합니다.

**어디까지 믿을 만한가.** 이 연구들 가운데 세션을 닫는 일을 본 연구는 없습니다. 어긋나는 결과도 있습니다. 사진 수업에서 간직할 사진을 나중에 바꿀 수 있었던 학생들은, 바꿀 수 없었던 학생들보다 고른 사진을 **덜 좋아했습니다** ([Gilbert·Ebert, 2002](https://doi.org/10.1037/0022-3514.82.4.503)). 되돌릴 수 있다는 것이 늘 마음을 편하게 하지는 않는다는 뜻입니다. 그래도 일을 잃는 것보다는 낫다고 봤습니다.

## 8. 점수를 매기지 않습니다

연속 기록도, 순위도, 하루 성적표도 없습니다. **효과가 없어서가 아닙니다.** 학생 6만 명을 무작위로 나눈 연구에서 연속 기록을 보여 주자 학습 도구를 더 썼고 수학 성적도 올랐습니다 ([Cristia 외, 2024](https://doi.org/10.18235/0012912)).

더 하게 만드는 힘이 있기 때문에 넣지 않았습니다. 에이전트를 더 많이 돌리는 것은 저희가 바라는 일이 아닙니다. 얼마나 했는지 재면 더 하게 되지만 덜 즐거워진다는 실험도 있습니다 ([Etkin, 2016](https://doi.org/10.1093/jcr/ucv095)).

이것은 연구의 결론이 아니라 저희의 선택입니다.

## 겪는 사람들의 말

개발자들의 글과 댓글을 읽었습니다. 좋다는 말은 이런 것이었습니다.

> 평생 처음으로 사이드 프로젝트를 끝내고 있다. ([댓글](https://news.ycombinator.com/item?id=48346752))

> 처음으로 지원 팀이 생긴 기분이다. ([댓글](https://news.ycombinator.com/item?id=48346757))

힘들다는 말은 이랬습니다.

> 창 다섯에서 에이전트가 저마다 내 최신 아이디어를 쏟아냈고, 안 그래도 흩어진 내 주의는 완전히 망가졌다. ([댓글](https://news.ycombinator.com/item?id=48347585))

> 에이전트 두셋을 오가는 것이 처음엔 좋은데, 하루가 끝나면 녹초가 된다. ([댓글](https://news.ycombinator.com/item?id=49467368), 줄여 옮김)

좋다는 말은 **지루한 일을 맡기는 것**에, 힘들다는 말은 **여럿을 한꺼번에 여는 것**에 몰려 있었습니다. 그래서 battle은 세션을 더 열라고 권하지 않습니다. 쉬는 세션은 한 줄로 접고, 벌여 놓은 것을 하나씩 닫도록 돕습니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../pictures/attention/rest-dark.png">
  <img src="../pictures/attention/rest-light.png" width="400" alt="목록 아래쪽. 쉬는 세션 아홉 개가 한 줄로 접혀 있다.">
</picture>

*맨 아래 “쉼 9”가 쉬는 세션 아홉 개입니다.*

스스로 ADHD라고 밝힌 사람의 글이 많고, 확인된 진단은 아닙니다. 영어로 쓴 개발자들의 글만 읽었으니 얼마나 흔한 이야기인지는 말할 수 없습니다.

## “다시 집중하는 데 23분”의 진짜 뜻

끼어듦을 말할 때 자주 나오는 숫자라 원래 논문을 찾아봤습니다. 뜻이 조금 달랐습니다.

- 2005년 논문의 값은 **25분 26초**입니다. 집중을 되찾는 데 걸린 시간이 아니라, **그 일로 다시 돌아올 때까지** 지난 시간입니다. 그사이 사람들은 평균 두 가지가 넘는 다른 일을 했습니다. 경우마다 차이도 아주 커서 표준편차가 55분쯤이었습니다 ([Mark 외, 2005](https://ics.uci.edu/~gmark/CHI2005.pdf)).
- “23분 15초”는 저자의 [인터뷰](https://news.gallup.com/businessjournal/23146/too-many-interruptions-work.aspx)에 나온 값입니다.
- 함께 인용되는 2008년 논문에는 그 숫자가 없습니다. 오히려 끊긴 사람들이 일을 **더 빨리** 끝냈고, 대신 스트레스가 컸습니다 ([Mark 외, 2008](https://ics.uci.edu/~gmark/chi08-mark.pdf)).

그래서 battle을 소개할 때 “23분”은 쓰지 않습니다.

## 아직 모르는 것

- 가장 오래 기다린 것이 부르는 방식이 정말 나은지.
- 조용히 남아 있는 표시가 며칠 뒤에도 눈에 들어오는지.
- 한 번에 몇 개가 알맞은지. 사람마다, 하는 일마다 다를 것입니다.
- 되찾을 수 있다는 것을 알면 정말 더 쉽게 닫는지.
- ADHD인 개발자가 battle을 며칠 써 보면 무엇이라고 할지. 아직 제대로 물어보지 못했습니다.
- 한국어를 쓰는 사람들의 경험. 이번에는 읽지 못했습니다.

읽은 연구 가운데 상당수는 초록만 봤습니다. 아래 출처에 어느 것인지 적었습니다. 틀린 곳을 보셨거나 써 보니 달랐다면 [알려 주세요](https://github.com/midagedev/battle/issues). 화면을 정한 까닭 전부는 [WHY.md](../WHY.md)에 있습니다.

## 출처

번호는 `WHY.md`가 가리키는 번호입니다. *초록*은 초록만 읽었다는 뜻입니다.

<details>
<summary>이 글과 WHY.md에서 쓴 연구와 지침</summary>

- **1** Alderson 외, 2013. [Attention-deficit/hyperactivity disorder (ADHD) and working memory in adults: a meta-analytic review](https://pubmed.ncbi.nlm.nih.gov/23688211/) *초록*
- **2** Pievsky·McGrath, 2018. [The Neurocognitive Profile of Attention-Deficit/Hyperactivity Disorder: A Review of Meta-Analyses](https://pubmed.ncbi.nlm.nih.gov/29106438/) *초록*
- **3** Altgassen 외, 2019. [Prospective memory (partially) mediates the link between ADHD symptoms and procrastination](https://doi.org/10.1007/s12402-018-0273-x) *초록*
- **4** Fuermaier 외, 2013. [Complex Prospective Memory in Adults with Attention Deficit Hyperactivity Disorder](https://pmc.ncbi.nlm.nih.gov/articles/PMC3590133/)
- **5** Gilbert 외, 2023. [Outsourcing Memory to External Tools: A Review of ‘Intention Offloading’](https://doi.org/10.3758/s13423-022-02139-4) *초록*
- **6** Marx 외, 2022. [Meta-analysis: Altered Perceptual Timing Abilities in Attention-Deficit/Hyperactivity Disorder](https://doi.org/10.1016/j.jaac.2021.12.004) *초록*
- **7** Mette, 2023. [Time Perception in Adult ADHD: Findings from a Decade—A Review](https://pmc.ncbi.nlm.nih.gov/articles/PMC9962130/)
- **8** Forster 외, 2014. [Plugging the attention deficit: Perceptual load counters increased distraction in ADHD](https://doi.org/10.1037/neu0000020) *초록*
- **9** Abrams·Christ, 2003. [Motion Onset Captures Attention](https://doi.org/10.1111/1467-9280.01458) *초록*
- **10** Altmann·Trafton, 2004. [Task Interruption: Resumption Lag and the Role of Cues](https://escholarship.org/uc/item/18b4r661) *초록*
- **11** Monk 외, 2008. [The effect of interruption duration and demand on resuming suspended goals](https://doi.org/10.1037/a0014402) *초록*
- **12** Trafton 외, 2005. [Huh, What Was I Doing? How People Use Environmental Cues after an Interruption](https://www.interruptions.net/literature/Trafton-HFES05.pdf)
- **13** Liebel 외, 2024. [Challenges, Strengths, and Strategies of Software Engineers with ADHD: A Case Study](https://arxiv.org/html/2312.05029v1)
- **14** Mark 외, 2005. [No Task Left Behind? Examining the Nature of Fragmented Work](https://ics.uci.edu/~gmark/CHI2005.pdf)
- **15** Gallup, 2006. [저자 인터뷰](https://news.gallup.com/businessjournal/23146/too-many-interruptions-work.aspx)
- **16** Mark 외, 2008. [The Cost of Interrupted Work: More Speed and Stress](https://ics.uci.edu/~gmark/chi08-mark.pdf)
- **17** Parnin·Rugaber. [Resumption Strategies for Interrupted Programming Tasks](https://sites.cc.gatech.edu/reverse/repository/resumptionstrategies.pdf)
- **18** W3C. [Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/)
- **19** W3C. [Making Content Usable for People with Cognitive and Learning Disabilities](https://www.w3.org/TR/coga-usable/)
- **20** Apple. [Human Interface Guidelines, Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
- **21** Ancker 외, 2017. [Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system](https://doi.org/10.1186/s12911-017-0430-8) *초록*
- **22** Fitz 외, 2019. [Batching smartphone notifications can improve well-being](https://doi.org/10.1016/j.chb.2019.07.016)
- **23** Masicampo·Baumeister, 2011. [Consider it done! Plan making can eliminate the cognitive effects of unfulfilled goals](https://doi.org/10.1037/a0024192) *초록*
- **24** Parnin·DeLine, 2010. [Evaluating cues for resuming interrupted programming tasks](https://doi.org/10.1145/1753326.1753342) *초록*
- **25** Iqbal·Bailey, 2008. [Effects of intelligent notification management on users and their tasks](https://doi.org/10.1145/1357054.1357070) *초록*
- **26** Stothart 외, 2015. [The attentional cost of receiving a cell phone notification](https://doi.org/10.1037/xhp0000100) *초록*
- **27** Hariadi 외, 2026. [Advancing Inclusive Digital Well-Being Tools: How Neurodivergent Students Use Distraction Blockers](https://doi.org/10.1145/3772318.3790801) *초록*
- **49** Maglio·Campbell, 2000. [Tradeoffs in Displaying Peripheral Information](https://www.interruptions.net/literature/Maglio-CHI00-p241-maglio.pdf)
- **50** Zeff, 1965. [Comparison of Conventional and Digital Time Displays](https://doi.org/10.1080/00140136508930811) *초록*
- **51** van Nes, 1972. [Determining Temporal Differences with Analogue and Digital Time Displays](https://doi.org/10.1080/00140137208924409) *초록*
- **52** Gluck 외, 2007. [Matching attentional draw with utility in interruption](https://doi.org/10.1145/1240624.1240631) *초록*
- **53** Pilzer 외, 2020. [Supporting Software Developers' Focused Work on Window-Based Desktops](https://doi.org/10.1145/3313831.3376285) *초록*
- **54** Khan 외, 2005. [Spotlight: directing users' attention on large displays](https://doi.org/10.1145/1054972.1055082) *초록*
- **55** Findlater·McGrenere, 2004. [A comparison of static, adaptive, and adaptable menus](https://doi.org/10.1145/985692.985704) *초록*
- **56** Mitchell·Shneiderman, 1989. [Dynamic versus static menus: an exploratory comparison](https://doi.org/10.1145/67243.67247) *초록*
- **57** Scarr 외, 2012. [Improving command selection with CommandMaps](https://doi.org/10.1145/2207676.2207713) *초록*
- **58** Sears·Shneiderman, 1994. [Split menus: effectively using selection frequency to organize menus](https://doi.org/10.1145/174630.174632) *초록*
- **59** Bederson·Boltman, 1999. [Does animation help users build mental maps of spatial information?](https://doi.org/10.1109/infvis.1999.801854) *초록*
- **60** Heer·Robertson, 2007. [Animated Transitions in Statistical Data Graphics](https://doi.org/10.1109/tvcg.2007.70539) *초록*
- **61** Bergman 외, 2009. [It's not that important: demoting personal information of low subjective importance using GrayArea](https://doi.org/10.1145/1518701.1518745) *초록*
- **62** 2026. [“Not Just Me and My To-Do List”: Understanding Challenges of Task Management for Adults with ADHD](https://arxiv.org/html/2603.17258v1)
- **63** McFarlane, 2002. [Comparison of Four Primary Methods for Coordinating the Interruption of People in Human-Computer Interaction](https://doi.org/10.1207/s15327051hci1701_2) *초록*
- **64** Etkin, 2016. [The Hidden Cost of Personal Quantification](https://doi.org/10.1093/jcr/ucv095) *초록*
- **65** Deci 외, 1999. [A meta-analytic review of experiments examining the effects of extrinsic rewards on intrinsic motivation](https://doi.org/10.1037/0033-2909.125.6.627) *초록*
- **66** Silverman·Barasch, 2022. [On or Off Track: How (Broken) Streaks Affect Consumer Decisions](https://doi.org/10.1093/jcr/ucac029) *초록*
- **67** Cristia 외, 2024. [Streaking to Success: The Effects of Highlighting Streaks on Student Effort and Achievement](https://doi.org/10.18235/0012912)
- **68** Hamari 외, 2014. [Does Gamification Work? A Literature Review of Empirical Studies on Gamification](https://doi.org/10.1109/hicss.2014.377) *초록*
- **69** Coviello 외, 2010. [Don't Spread Yourself Too Thin: The Impact of Task Juggling on Workers' Speed of Job Completion](https://doi.org/10.3386/w16502) *초록*
- **70** Sjøberg, 2018. [An empirical study of WIP in kanban teams](https://doi.org/10.1145/3239235.3239238) *초록*
- **71** Shin·Ariely, 2004. [Keeping Doors Open: The Effect of Unavailability on Incentives to Keep Options Viable](https://doi.org/10.1287/mnsc.1030.0148) *초록*
- **72** Chang 외, 2021. [When the Tab Comes Due: Challenges in the Cost Structure of Browser Tab Usage](https://doi.org/10.1145/3411764.3445585) *초록*
- **73** Vance 외, 2019. [The Fog of Warnings: How Non-essential Notifications Blur with Security Warnings](https://www.usenix.org/conference/soups2019/presentation/vance) *초록*
- **74** Gilbert·Ebert, 2002. [Decisions and revisions: The affective forecasting of changeable outcomes](https://doi.org/10.1037/0022-3514.82.4.503) *초록*

</details>
