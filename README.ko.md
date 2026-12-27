[English](README.md) | 한국어 | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK

**리그 오브 레전드 프로 Bo5 하드 피어리스 드래프트 솔버 & 매크로 스카우팅 워크벤치**  
**Cloud9 × JetBrains: Sky's The Limit Hackathon** (*LoL 매크로 스카우팅 & 드래프트 관리* + *Best AI-Powered Workflow Story*) 출품작입니다.

- **라이브 데모 (HTTPS)**: https://fearless-desk.onrender.com
- **GitHub 저장소**: https://github.com/wjsghk7664/cloud9-fearless-draft

> 외부 런타임 패키지 의존성 0개(순수 Python 3.12 표준 라이브러리). **실제 2026년 프로 경기 `10,002`게임**(`160`개 챔피언, `24`개 티어1 로스터, `216`개 실증 카운터, `180`개 실증 시너지)과 실시간 **GRID Esports GraphQL** 클라이언트를 결합했습니다.

---

## 핵심 기능

- **실증 2026 프로 데이터 코퍼스 (`fearless_draft/pro_2026.json`)**:
  - `scripts/build_pro_dataset.py`로 실제 2026년 프로 경기 `10,002`건(`20,004` 팀 행, `100,020` 선수 행)을 집계해 컴파일했습니다.
  - **`160`개 프로 챔피언**(실측 픽/밴 존재감, 승률, 멀티 포지션 플렉스 분포)과 LCS(`Cloud9`, `FlyQuest`, `Team Liquid`, `LYON`, `Sentinels`, `Shopify Rebellion`), LCK(`T1`, `Gen.G`, `Hanwha Life Esports`, `Dplus Kia`, `KT Rolster`, `BNK FEARX`), LEC(`G2 Esports`, `Karmine Corp`, `Movistar KOI`, `Fnatic`, `GiantX`), LPL(`Bilibili Gaming`, `JD Gaming`, `Top Esports`, `Anyone's Legend`, `Invictus Gaming`, `Weibo Gaming`, `Team WE`) **`24`개 티어1 팀**을 내장합니다.
  - 실전 표본이 확보된 **`216`개 방향성 라인 카운터**(`n >= 18`)와 **`180`개 팀원 시너지**(`n >= 24`)를 보드 위 라이브 엣지(`n` 표기)로 즉시 표시합니다.
- **공식 20스텝 토너먼트 드래프트 상태 머신 (`BB1`–`R5`)**:
  - **Hard Fearless**(5세트 진입 시 최대 40개 챔피언 글로벌 잠금), **Soft Fearless**, **Standard** 규칙과 진영 교체, 실행 취소(`Ctrl+Z`), 세트 확정, 30초 무대 타이머를 지원합니다.
- **정확한 `5! = 120` 이분 매칭 포지션 솔버 & 2-Ply Expectimax**:
  - 120가지 순열을 전수 탐색해 다중 플렉스 조합의 최적 `TOP / JGL / MID / BOT / SUP` 배치를 실시간 확정합니다.
  - 매 턴 상위 5개 추천과 항목별 분해치(`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`), 그리고 **Bo5 자원 보존 위험 태그**(`BURN · 0S`, `WATCH · 1S`, `SAFE`)를 제공합니다.
- **보정된 승률 스윙 곡선 & 2페이즈 타겟 밴 예측기**:
  - 부분 드래프트 점수를 중립 프로 메타 기준선(`0.72 × n/5`)으로 정규화해 선픽 턴(`B1` / `R1-R2`)에서 비현실적인 급등 왜곡이 발생하지 않도록 교정했습니다.
  - 호버 가능한 Tufte SVG 스윙 차트와 상대의 **2페이즈 타겟 밴 상위 3개 예측기**를 함께 제공합니다.
- **챔피언 풀 소진 현황, Empirical-Bayes 진영 어드바이저 & Fearless Tree**:
  - 단측 **90% Wilson 하한(`z = 1.645`)**으로 소표본 거품을 제거해 `STAGE` / `SCRIM` / `EMERGENCY` 숙련도 티어를 구분합니다.
  - 표본 크기 감쇠(`damp = min(1.0, n_games / 10.0)`)가 적용된 차기 세트 **블루 B1 vs 레드 R5 진영 선택 어드바이저**를 제공합니다.
  - **What-If 분기 저장(Fearless Tree)**, **원클릭 공유 링크**(`#state=...`), `⌘K` 커맨드 팔레트, 라이트(Archival Paper)/다크(Stage Dark) 모드, **인쇄용 코치 바인더**(`/api/export/brief`)를 지원합니다.
- **실시간 GRID GraphQL, 실제 2026 Bo5 하이드레이션 & Oracle's Elixir CSV**:
  - `https://api-op.grid.gg/live-data-feed/series-state/graphql` 실시간 조회(`POST /api/grid_live`, 요청 헤더 전용 `x-api-key`, 미저장)를 지원합니다.
  - 실제 **`2026-05-23` LCS 플레이오프 Bo5(`Cloud9 vs FlyQuest`)** 1~2세트 GRID 페이로드를 기본 탑재해 클릭 한 번으로 20개 챔피언이 잠긴 3세트 상태로 진입할 수 있습니다.
  - 다중 행 **Oracle's Elixir 2026 CSV** 및 코치 스크림 CSV 포맷을 자동 감지·파싱합니다.

---

## 프로젝트 구조

```text
cloud9-fearless-draft/
├── fearless_draft/
│   ├── data.py              # 2026 실증 데이터 로더 및 팀/챔피언 정규화
│   ├── pro_2026.json        # 10,002경기 기반 2026 프로 데이터 (160챔프, 24팀, 396엣지)
│   ├── engine.py            # 20스텝 Bo5 상태 머신, 5! 솔버, Expectimax, 진영 어드바이저
│   ├── ingest.py            # 실시간 GRID GraphQL, GRID JSON, Oracle's Elixir·스크림 CSV 파서
│   ├── brief.py             # 인쇄용 Markdown 코치 바인더 생성기
│   ├── server.py            # 무의존성 ThreadingHTTPServer REST 및 정적 파일 서버
│   └── static/              # 무빌드 HTML / CSS / JS 브로드시트 워크벤치
├── scripts/build_pro_dataset.py
├── tests/test_engine.py     # 단위·데이터 무결성·GRID 모의 전송·HTTP E2E 테스트 12종
├── .idea/                   # PyCharm Pro 실행 구성 및 네이티브 HTTP Client (.http)
├── .junie/guidelines.md     # JetBrains AI / Junie 아키텍처 계약서
├── docs/AI_WORKFLOW_STORY.md
├── Dockerfile
├── render.yaml
└── pyproject.toml
```

---

## 빠른 실행

```bash
# 1. 12종 단위·실증 데이터·GRID GraphQL 모의 전송·HTTP E2E 테스트 실행
python -m unittest discover -s tests -v

# 2. 웹 워크벤치 실행 (http://127.0.0.1:8787)
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### Docker / 클라우드 배포

```bash
docker build -t fearless-desk .
docker run -p 8787:8787 -e PORT=8787 fearless-desk
```

포함된 [`render.yaml`](render.yaml) 블루프린트로 원클릭 배포할 수 있습니다(헬스체크: `GET /api/health`).

---

## JetBrains PyCharm Pro 연동

- `.idea/runConfigurations/Run_Unit_Tests.xml` — PyCharm 내 `12/12` 테스트 즉시 실행.
- `.idea/runConfigurations/Run_Fearless_Desk.xml` — `http://127.0.0.1:8787` 로컬 서버 실행.
- `.idea/httpRequests/fearless-desk-api.http` — `/api/health`, `/api/bootstrap`, `/api/import_grid`, `/api/auto_step`, `/api/export/brief` 네이티브 HTTP Client 컬렉션.
- `.junie/guidelines.md` 및 [`docs/AI_WORKFLOW_STORY.md`](docs/AI_WORKFLOW_STORY.md) — AI 워크플로우 스토리 트랙용 반복 엔지니어링 기록.

---

## 검증 결과

- `python -m unittest discover -s tests -v`: **`12/12` PASS** (2026 실증 데이터 무결성, Wilson 하한, `5!` 플렉스 매칭, 5세트 40개 잠금 시뮬레이션, Oracle's Elixir·스크림 CSV, 실제 `2026-05-23` C9 vs FLY GRID 하이드레이션, 실시간 GRID GraphQL 모의 테스트, 보정된 승률 타임라인, 진영 어드바이저, 2페이즈 타겟 밴 예측, HTTP E2E).

## 라이선스

MIT License — [`LICENSE`](LICENSE) 참고. 제3자 저작권 게임 아트워크 자산은 포함하지 않습니다.
