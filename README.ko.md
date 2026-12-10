<div align="center">

<h1><img src="docs/assets/hero.svg" width="100%" alt="FLowstate"></h1>

### 한 문장이면, FL Studio에 곡 하나가 완성됩니다.

내 피아노롤에 진짜 노트로, 진짜 악기로. 마음대로 고칠 수 있습니다.<br>
작곡도 FL Studio도 몰라도 됩니다. 무료 오픈소스입니다.

[![무료로 설치](https://img.shields.io/badge/%EB%AC%B4%EB%A3%8C%EB%A1%9C_%EC%84%A4%EC%B9%98-FF8A1F?style=for-the-badge)](#설치-windows-fl-studio-2024-이상) [![비교해 보기](https://img.shields.io/badge/%EB%B9%84%EA%B5%90%ED%95%B4_%EB%B3%B4%EA%B8%B0-343946?style=for-the-badge)](#다른-mcp와-비교)

[English](README.md) · **한국어** · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

[![Tests](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml/badge.svg)](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FL Studio](https://img.shields.io/badge/FL%20Studio-2024%2B-FF7F00)
![MCP](https://img.shields.io/badge/MCP-server-6E56CF)
![License](https://img.shields.io/badge/license-MIT-blue)

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/PTPV93Zd59) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

</div>

<p align="center">
  <img src="docs/assets/demo.gif" width="560" alt="FLowstate가 FL Studio에서 슬픈 로파이 곡을 만드는 모습">
</p>

> "슬픈 로파이 곡 만들어줘"
>
> → FL이 드럼, 서브 베이스, 패드, 피아노가 준비된 칠아웃 템플릿을 열고,
> E minor · 86 BPM으로 인트로–벌스–코러스–벌스–코러스–아웃트로 40마디 곡을
> 씁니다. (실제 녹화. 멜로디는 13마디 코러스부터 시작합니다.)

<p align="center">
  <img src="docs/assets/song.svg" alt="FLowstate가 쓴 곡: 구간별, 파트별 노트">
</p>

## 왜 FLowstate인가요

대부분의 FL Studio MCP는 AI에게 조작 도구를 주고, 음악은 AI에게 맡깁니다.
FLowstate에는 자체 **작곡 엔진**이 있습니다.

- **루프가 아니라 곡 전체.** 장르와 분위기만 고르세요. 드럼, 베이스, 코드,
  멜로디를 구간마다 쓰고, 코러스마다 같은 훅이 돌아옵니다.
- **오디오 파일이 아니라 노트.** 전부 피아노롤에 들어갑니다. 코드를 바꾸고,
  신스를 갈아 끼우고, 마음에 드는 파트만 남기세요.
- **결정은 내가 먼저.** Claude가 쉬운 선택지로 묻고 계획을 보여 줍니다.
  "좋아"라고 하기 전에는 아무것도 쓰지 않습니다.
- **귀찮은 설정은 알아서.** 명령 하나로 MIDI 포트를 만들고, FL의 MIDI 설정을
  채우고, Claude에 등록합니다.
- **카페에서도 안심.** 헤드폰 전용 모드(MCP 설정에
  `FLOWSTATE_HEADPHONES_ONLY=1`)를 켜면 FLowstate가 스피커로는 재생하지 않습니다.

## 곡이 만들어지는 과정

<p align="center">
  <img src="docs/assets/chat.ko.svg" alt="요청에서 완성까지">
</p>

1. **요청:** "곡 하나 만들어줘."
2. **Claude가 되묻기**(선택지): 장르, 분위기, 템포, 길이, 그리고 쓸 악기
   - **장르 템플릿:** FL 기본 장르 템플릿, 밴드 구성이 다 준비됨
   - **내 채널만:** 지금 프로젝트에 있는 소리만 사용
   - **자동 추가:** 프로젝트는 그대로 두고 없는 악기만 추가
3. **계획 보여 주기:** 키, 템포, 코드 진행, 구간, 악기별 담당
4. **"좋아"라고 하면** FLowstate가 모든 파트를 FL에 씁니다.

## 할 수 있는 것

| | |
|---|---|
| 🎼 **한 문장으로 곡 하나** | 장르 11종(퐁크 포함) × 분위기 7종, 원하는 길이, 구간 구성, 코러스마다 돌아오는 훅 |
| 💬 **만들기 전에 물어봄** | 스타일, 분위기, 템포, 길이, 쓸 악기를 선택지로 묻고 계획부터 보여 줌 |
| 🎹 **피아노롤에 직접 작곡** | 보이스 리딩된 코드, 코드를 따라가는 베이스, 부르기 쉬운 멜로디, 드럼 그루브 |
| 🎚️ **악기 자동 추가** | 베이스·패드·리드가 없으면 채널을 추가하고 소리를 설계해 믹서 트랙까지 연결 |
| 🎛️ **프로젝트 읽기·수정** | 채널, 믹서(dB 볼륨, Hz 단위 EQ, 라우팅, 이펙트 슬롯), 이름으로 찾는 플러그인 파라미터, 프리셋, 패턴, 마커, 템포 |
| 🩺 **믹스 닥터** | 클리핑, 헤드룸 부족, 너무 크거나 작은 트랙, 가운데에서 벗어난 베이스, 빠진 저음 컷, 서로 부딪치는 EQ 부스트를 찾아내고, 승인한 것만 고치며 원하면 그대로 되돌림 |
| 📈 **측정** | 재생 중 트랙별 피크 미터, 게인 스테이징 리포트 |
| ↩️ **안전** | 되돌릴 수 있는 믹스 수정, FL 플러그인 API 크래시 방지, 공공장소용 헤드폰 전용 모드 |
| 🧩 **그 밖의 모든 것** | `fl_api_call`로 FL 스크립팅 함수 약 400개 전부 호출 |

도구는 모두 56개이고, Claude는 함께 들어 있는 스킬로 사용법을 익힙니다.
Claude가 이해하는 언어라면 무엇으로 말해도 됩니다.

아래 카드는 장르별 실제 드럼 그루브이고, 각자의 템포로 반복됩니다.

<p align="center">
  <img src="docs/assets/genres.svg" alt="장르 11종의 드럼 그루브와 템포, 분위기 7종">
</p>

## 믹스 닥터

"믹스 괜찮아?"라고 물어보세요. 문제를 찾아 쉬운 말로 설명하고, 승인한 것만
고칩니다. 마음에 안 들면 한마디로 되돌립니다.

<p align="center">
  <img src="docs/assets/mixdoctor.svg" alt="믹스 닥터가 고치기 전과 후의 예시 믹스">
</p>

<p align="center"><sub>예시 믹스에 실제 진단을 돌린 결과입니다. 왼쪽은 수정 전 피크(dBFS), 오른쪽은 페이더 조정 후 예상값입니다.</sub></p>

## 다른 MCP와 비교

| | **FLowstate** | [karl-andres](https://github.com/karl-andres/fl-studio-mcp) | [rosasynthesiz](https://github.com/rosasynthesiz/flstudio-mcp) | [fLMCP](https://github.com/geezoria/FLStudioMCP) | [PostFader](https://github.com/synopsys0/postfader-fl-studio-mcp) |
|---|---|---|---|---|---|
| 장르와 분위기로 곡 전체 만들기 | ✅ 한 번에, 피아노롤로 | — | AI가 쓴 노트를 MIDI 파일로 내보내기 | 파트별 생성기, 또는 AI가 쓴 패턴으로 프로젝트 파일 생성 | 여러 단계의 초안 계획 |
| Windows에서 FL MIDI 설정 자동 입력 | ✅ | 직접 | 직접 | ✅ | 직접 |
| 스피커 재생 차단 | ✅ 선택 | — | — | — | — |
| 한국어·일본어·중국어 안내서 | ✅ | — | — | — | — |
| 믹스 진단 | ✅ | — | ✅ | ✅ | ✅ |
| 라우드니스(LUFS) | — | — | — | ✅ | ✅ |
| macOS | 아직 | ✅ | ✅ | ✅ 대부분 | ✅ |
| FL Studio 버전 | 2024+ | 20.7+ | 2025+ | 2024+ | 2026 |

2026년 12월 10일에 각 프로젝트의 README와 소스 코드로 확인했습니다. "—"는
찾지 못했다는 뜻입니다. 바뀐 내용이 있으면
[이슈로 알려 주세요](https://github.com/O3O-2022/FLowstate/issues).

**한마디로:** 아이디어를 곡 전체로 만들고 싶다면 FLowstate입니다. 지금 당장
macOS나 라우드니스 측정이 필요하다면 fLMCP와 PostFader도 좋은 선택입니다.

## 설치 (Windows, FL Studio 2024 이상)

1. [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)를 설치합니다
   (FLowstate 전용 포트 `FLowstate In`은 설치 프로그램이 만듭니다).
2. [uv](https://docs.astral.sh/uv/)를 설치합니다.
3. FL Studio를 닫고 다음을 실행합니다.

```bash
git clone https://github.com/O3O-2022/FLowstate.git
cd FLowstate
uv sync
uv run flowstate-setup --register
```

`flowstate-setup`이 MIDI 포트 생성, FL 스크립트 복사, FL MIDI 설정, Claude 스킬 설치, Claude
Code와 Claude Desktop에 MCP 서버 등록까지 한 번에 합니다. 그다음 FL Studio를
열고 Claude에게 말하면 됩니다.

**FL Studio를 켠 뒤 처음 한 번:** 아무 피아노롤에서
**Tools › Scripting › FLowstate**를 한 번 실행하세요. FL은 재시작하면 "마지막
스크립트"를 잊어버리는데, FLowstate는 그걸 Ctrl+Alt+Y로 다시 실행합니다.

## 이렇게 말해 보세요

- "어두운 트랩 비트 만들어줘"
- "G 메이저 110 BPM 신나는 팝, 내 채널로만"
- "패드 하나 추가해서 코드 깔아줘"
- "킥이 너무 커, 3dB 줄이고 패드 저음 좀 깎아줘"
- "리드 신스 컷오프 찾아서 좀 어둡게"

## 내 소리로 만들기

FLowstate는 **프로젝트에 이미 들어 있는 악기나 샘플이라면 무엇이든** 씁니다.
좋아하는 베이스 신스, 샘플러에 넣은 보컬 찹, FPC 드럼 킷, 외부 VST 모두
됩니다. 소리를 채널 랙에 한 번 끌어다 놓고 어떤 채널을 쓸지 말하면 됩니다.

- "베이스 라인은 내 *Reese Bass* 채널에 써줘"
- "*Kick*, *Snare*, *Hats*로 붐뱁 그루브 만들어줘"
- "로파이 곡 만드는데 코드는 *Rhodes*에 넣어줘"

내부적으로는 `fl_make_song(instruments_mode="existing", roles={"bass": 3, ...})`,
`fl_compose_*(channel=...)`, 스텝 시퀀서 샘플용 `fl_drum_groove(channels_map=...)`,
드럼 플러그인용 `fl_drum_groove(fpc_channel=...)`, 없는 악기를 위한
`fl_add_instrument(role)`을 씁니다.

## 동작 방식

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Claude → FLowstate 서버 → FL Studio">
</p>

FL Studio의 Python 샌드박스는 소켓, 파일, 파이프, 공유 메모리, ctypes를 모두
막습니다. 그래서 FLowstate는 FLowstate 전용 가상 MIDI 포트의 SysEx 메시지로 FL과 통신합니다(호출당 약 1ms,
부하 시험에서 초당 1,400회 이상을 오류 없이 처리).
노트는 작업마다 새로 생성하는 피아노롤 스크립트로 씁니다.
FL API는 채널을 만들 수 없어서, 새 악기는 프로젝트에 있는 신스를 FL의 Alt+C로
복제한 뒤 소리를 다시 설계해서 만듭니다.

## 자주 묻는 질문

**FL Studio나 화성학을 알아야 하나요?** 아니요. 원하는 걸 편하게 말하면
나머지는 Claude가 물어봅니다.

**결과를 고칠 수 있나요?** 네. 평범한 채널에 들어간 평범한 피아노롤 노트입니다.

**내 플러그인과 샘플도 쓸 수 있나요?** 네, 프로젝트에 있는 채널이면 됩니다.
[내 소리로 만들기](#내-소리로-만들기)를 보세요.

**얼마인가요?** FLowstate는 MIT 라이선스로 무료입니다. FL Studio와 Claude가
필요합니다.

**내 프로젝트가 업로드되나요?** FLowstate는 내 PC에서 실행되고 스스로 인터넷에
접속하지 않습니다. 채널 이름이나 레벨처럼 도구가 알려 주는 정보는 Claude가 봅니다.

## 한계 (정직하게)

- FL 스크립팅 API는 플레이리스트에 패턴을 배치할 수 없어서, 곡 전체가 긴 패턴
  하나에 들어갑니다(패턴 모드로 재생하세요).
- FL API는 채널을 새로 만들 수 없습니다. 악기 추가는 프로젝트에 있는 신스를
  복제하는 방식입니다(3x Osc는 역할에 맞게 소리를 설계하고, FLEX는 프리셋을
  유지한 채 엔벨로프만 바꿉니다). 신스가 하나도 없는 프로젝트라면 장르
  템플릿을 쓰거나 신스를 하나 끌어다 놓아야 합니다.
- 피아노롤 노트는 다시 읽을 수 없어서, FLowstate가 쓴 노트만 기억합니다.
- 노트를 쓰거나 악기를 추가할 때 FL이 약 0.2초 앞으로 나옵니다.
- FL 장르 템플릿에는 사용 중인 에디션에 없는 플러그인이 들어 있을 수
  있습니다(예: Fruity Edition의 Harmless, Maximus). 체험판으로 재생은 되지만,
  저장하면 다음에 열 때 그 플러그인이 잠깁니다. 신경 쓰인다면 "내 채널만"이나
  "자동 추가"를 쓰세요.
- 오디오 데모는 아직 없습니다. 렌더링에는 저장된 프로젝트가 필요합니다.
- 현재는 Windows만 지원합니다.

## 개발

```bash
uv sync --extra dev
uv run pytest               # 테스트 65개, FL Studio 없이 실행 (가짜 FL 모듈)
uv run python scripts/smoke_mcp.py fl_ping   # 실행 중인 FL과 MCP로 통신
```

README의 그림과 영상은 모두 다시 만들 수 있습니다. `scripts/make_readme_svgs.py`가
실제 곡 계획, 그루브, 도구 수로 SVG를 그리고, `scripts/record_demo.py`가 곡을 만드는 동안 FL
창만 녹화하고, `scripts/prepare_demo_frames.py`가 자르고 자막을 넣고, FilmCraft가
`demo.gif` / `demo.mp4`로 만들고, `scripts/optimize_gif.py`가 같은 프레임을
합칩니다.

다음 계획은 [docs/ROADMAP.md](docs/ROADMAP.md)에 있습니다.

## 라이선스

MIT. FL Studio는 Image-Line의 상표이며, FLowstate는 Image-Line과 관련이 없습니다.
