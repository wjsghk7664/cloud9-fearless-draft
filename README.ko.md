[English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK v4

**프로 리그 오브 레전드 Bo5 하드 피어리스 드래프트 솔버, 공식 GRID Series State JSON·Oracle's Elixir 스카우팅 엔진, 진영 선택 어드바이저, 상대 2페이즈 밴 예측기 & 에디토리얼 스테이지 워룸**

**Cloud9 × JetBrains: Sky's The Limit Hackathon** 출품작 (*카테고리: LoL 매크로 스카우팅 & 드래프트 관리* + *보너스 트랙: Best AI-Powered Workflow Story*).

---

## 왜 FEARLESS DESK인가?

현대 프로 대회 **Bo5 하드 피어리스 드래프트**에서는 양 팀이 이전 세트에 픽한 모든 챔피언이 남은 시리즈에서 전역 봉인됩니다(5세트 기준 최대 **40개 챔피언 잠금**). 30초 스테이지 타이머 아래에서 포지션별 챔피언 풀 소진, 3포지션 플렉스 판별, 4~5세트 대비 지금 픽 소모 기회비용(Spend vs Hold), 소표본 승률 왜곡(Wilson 하한), 딜 비중 편중, 상대 매크로 성향을 수동 스프레드시트로 동시 추적하는 것은 불가능에 가깝습니다.

**FEARLESS DESK v4**는 임시 코칭 스프레드시트를 외부 의존성 없는 Python 3.12 결정론적 분석 엔진과 스위스 브로드시트형 웹 지휘 데스크(**ROOFLINE ATELIER — 스킨 02 `EDITORIAL MONOLITH`**)로 대체합니다.

---

## 핵심 기능

1. **공식 20스텝 프로 드래프트 상태 머신 (1~5세트)**
   - 대회 공식 순서(`1페이즈 밴 6` → `1페이즈 픽 6` → `2페이즈 밴 4` → `2페이즈 픽 4`)를 강제하며 즉시 실행 취소(`Ctrl+Z`), 진영 스왑, 초기화, 30초 스테이지 클락, 세트 승패 기록 및 잠금을 지원합니다.
   - **하드 피어리스**(전역 잠금), **소프트 피어리스**(자팀 잠금), **스탠다드 드래프트** 모드를 지원합니다.
2. **정밀 이분 매칭 포지션 솔버 (`5! = 120` 순열) & 실시간 보드 엣지 근거**
   - 다포지션 스왑 챔피언(`Rumble`, `Poppy`, `Aurora`, `Maokai`, `Gragas`, `Smolder` 등)을 선수 숙련도 티어 기준으로 최적 `TOP / JGL / MID / BOT / SUP` 배치로 자동 해석합니다.
   - 드래프트 룸 내부에 **실시간 카운터·시너지 엣지(`COUNTER` / `SYNERGY`)**를 즉시 표시해 승률 변동의 수학적 근거를 투명하게 제공합니다.
3. **2-Ply Expectimax 추천기 + Bo5 Hold-Risk 경제학 + 턴별 승률 변동 SVG**
   - 매 턴 상위 5개 픽·밴(`1`–`5` 단축키)을 팩터 분해(`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`)와 함께 추천하며, 4~5세트 잔여 주력 풀 소모 리스크를 **Hold-Risk 태그**(`BURN · 0S`, `WATCH · 1S`, `SAFE · 2+S`)로 경고합니다.
   - 선픽 편향을 수학적으로 보정한 **턴별 승률 변동 인라인 Tufte SVG**와 각 턴 노드 호버 스크러빙을 제공합니다.
4. **공식 GRID Series State JSON + Oracle's Elixir 2025/2026 CSV + 스크림 CSV 네이티브 파서**
   - 공식 **GRID Esports GraphQL `seriesState` JSON**(`games[].draftActions`, `teams[].objectives`, `players[].character`)을 직접 파싱해 시즌 기본 선수 풀과 병합하고, **완료된 Bo5 세트를 피어리스 잠금 볼트에 즉시 하이드레이션**(예: Game 1~2 반영 → 20챔피언 잠긴 상태로 Game 3 바로 진입)합니다.
   - **Oracle's Elixir** 다중 행 경기 CSV(`gameid,participantid,void_grubs,golddiffat15,ban1..ban5`)와 코치 스크림 CSV를 자동 감지하며 **Wilson 90% 신뢰하한**으로 숙련도를 보정합니다.
5. **Bo5 진영 선택 어드바이저, 상대 2페이즈 밴 예측기, 챔피언 풀 소진표 & 공유 링크**
   - **차기 세트 진영 선택 어드바이저**: 잔여 S-티어 챔피언 수(`tier >= 0.91`), 상대 얕은 포지션 풀, 경험적 베이즈 보정 진영 승률을 종합해 2~5세트 **BLUE B1** 대 **RED R5** 최적 진영을 권고합니다.
   - **상대 2페이즈 타겟 밴 예측기**: 2페이즈 밴 진입 전 우리 미배정 롤을 노릴 상대 최상위 3개 밴 위협을 사전 경고합니다.
   - 5인 로스터 `STAGE / SCRIM / EMERGENCY` 풀, 피어리스 트리 분기, 1클릭 **Bo5 시리즈 공유 링크(`#state=...`)**, 인쇄용 코치 바인더(`/api/export/brief`), OKLCH **Archival Paper / Stage Dark** 전환, **`⌘K` / `Ctrl+K`** 커맨드 팔레트를 내장했습니다.

---

## 빠른 실행 (CLI 또는 JetBrains PyCharm Pro)

```bash
# 1. 단위·GRID JSON·진영 어드바이저·밴 예측·HTTP 종단간 테스트 실행 (11/11 테스트)
python -m unittest discover -s tests -v

# 2. 로컬 서버 실행 및 FEARLESS DESK 열기
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### JetBrains 툴링 통합

**JetBrains PyCharm Pro / IntelliJ IDEA Ultimate**에서 바로 열 수 있습니다:
- `.idea/runConfigurations/Run_FearlessDraft_Studio.xml` — 원클릭 서버 실행/디버그 구성
- `.idea/runConfigurations/Run_Unit_Tests.xml` — 원클릭 단위 테스트 실행기
- `.idea/httpRequests/fearless-desk-api.http` — PyCharm/IntelliJ 내 원클릭 실행용 JetBrains 네이티브 HTTP 클라이언트 컬렉션
- `.junie/guidelines.md` — JetBrains AI / Junie 워크플로용 규칙 및 검증 명령
- AI 협업 개발 기록은 [docs/AI_WORKFLOW_STORY.md](docs/AI_WORKFLOW_STORY.md) 참고.

---

## 검증 결과

Python 3.12 로컬 검증 (`python -m unittest discover -s tests -v`):
- **`11/11` 테스트 통과 (경고 0건)**: 61챔피언 피해량 정규화, 3중 플렉스 이분 매칭, 하드 피어리스 잠금 및 분기 트리, 5세트 40챔피언 전체 시뮬레이션, Wilson 90% 보정, GRID Series State JSON 파싱 및 Game 3 20잠금 볼트 하이드레이션, 선픽 보정 승률 스윙 타임라인 및 활성 엣지, 진영 선택 어드바이저·2페이즈 밴 예측기·공유 스냅샷 복원, Oracle's Elixir CSV, 스크림 CSV + AD 편중 경고, HTTP API E2E 검증 완료.
- **브라우저 시각 검수**: `1440×900` 및 `1280×900` 해상도에서 Archival Paper·Stage Dark 모드, GRID 볼트 하이드레이션, SVG 호버 스크러빙, `⌘K` 커맨드 팔레트, 3개 탭 모두 콘솔 오류 `0건`, 가로 오버플로 `0건` 확인.

## 라이선스

MIT License — [LICENSE](LICENSE) 참고.
