[English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | 日本語

# FEARLESS DESK

**League of Legends 競技 Bo5 ハードフィアレスドラフト解析・マクロスカウティングワークベンチ**  
**Cloud9 × JetBrains: Sky's The Limit Hackathon**（*LoL マクロスカウティング・ドラフト管理* + *Best AI-Powered Workflow Story*）向けプロダクトです。

- **ライブデモ（HTTPS）**: https://fearless-desk.onrender.com
- **GitHub リポジトリ**: https://github.com/wjsghk7664/cloud9-fearless-draft

> 外部ランタイム依存ゼロ（純粋な Python 3.12 標準ライブラリ）。**2026年プロ実戦 `10,002` 試合**（`160` チャンピオン、`24` ティア1ロスター、`216` 実証カウンター、`180` 実証シナジー）とリアルタイム **GRID Esports GraphQL** クライアントを統合しています。

---

## 主な機能

- **2026年プロ実証コーパス（`fearless_draft/pro_2026.json`）**:
  - `scripts/build_pro_dataset.py` により 2026年プロ公式戦 `10,002` 試合（`20,004` チーム行、`100,020` 選手行）から構築。
  - **`160` 体のプロチャンピオン**（実測ピック/バン率、勝率、マルチロールフレックス分布）と、LCS（`Cloud9`, `FlyQuest`, `Team Liquid`, `LYON`, `Sentinels`, `Shopify Rebellion`）、LCK（`T1`, `Gen.G`, `Hanwha Life Esports`, `Dplus Kia`, `KT Rolster`, `BNK FEARX`）、LEC（`G2 Esports`, `Karmine Corp`, `Movistar KOI`, `Fnatic`, `GiantX`）、LPL（`Bilibili Gaming`, `JD Gaming`, `Top Esports`, `Anyone's Legend`, `Invictus Gaming`, `Weibo Gaming`, `Team WE`）の **`24` ティア1チーム**を収録。
  - **`216` 件の有向レーンカウンター**（`n >= 18`）と **`180` 件の味方シナジー**（`n >= 24`）を実戦サンプル数 `n` 付きでボード上に表示します。
- **公式 20 ステップ競技ドラフト状態機械（`BB1`–`R5`）**:
  - **Hard Fearless**（Game 5 到達時に最大 40 体をグローバルロック）、**Soft Fearless**、**Standard** 形式に加え、サイド入替、Undo（`Ctrl+Z`）、試合確定、30 秒ステージタイマーを実装。
- **厳密 `5! = 120` 二部マッチングロール解析 & 2-Ply Expectimax**:
  - 120 通りの順列を全探索し、複数ロールフレックス構成の最適 `TOP / JGL / MID / BOT / SUP` 配置を即時確定。
  - 毎ターン Top-5 候補を内訳（`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`）および **Bo5 プール温存リスク表示**（`BURN · 0S`, `WATCH · 1S`, `SAFE`）付きで提示。
- **校正済み勝率スイング曲線 & Phase-2 ターゲットバン予測**:
  - 途中盤面の構成スコアを中立プロメタ基準（`0.72 × n/5`）で正規化し、先攻ターン（`B1` / `R1-R2`）での人工的な勝率跳ね上がりを防止。
  - ホバー可能な Tufte SVG スイング曲線と、空きロールを狙う **敵 Phase-2 ターゲットバン Top-3 予測**を搭載。
- **プール消費マトリクス、経験ベイズサイド助言 & Fearless Tree 分岐**:
  - 片側 **90% Wilson 信頼下限（`z = 1.645`）** により少数試合の偶然を除外し、`STAGE` / `SCRIM` / `EMERGENCY` の 3 階層で熟練度を分類。
  - サンプル数減衰（`damp = min(1.0, n_games / 10.0)`）を用いた次戦 **Blue B1 vs Red R5 サイド選択アドバイザー**を提供。
  - **What-If 分岐（Fearless Tree）**、**ワンクリック共有リンク**（`#state=...`）、`⌘K` コマンドパレット、ライト/ダーク切替、**印刷対応コーチバインダー**（`/api/export/brief`）を実装。
- **ライブ GRID GraphQL、2026年実戦 Bo5 ハイドレーション & Oracle's Elixir CSV**:
  - `https://api-op.grid.gg/live-data-feed/series-state/graphql` を直接照会（`POST /api/grid_live`、`x-api-key` はリクエストヘッダ専用で非保存）。
  - 実戦の **`2026-05-23` LCS プレイオフ Bo5（`Cloud9 vs FlyQuest`）** Game 1–2 の GRID ペイロードを内蔵し、ワンクリックで 20 体ロック済み Game 3 へ移行可能。
  - 複数行 **Oracle's Elixir 2026 CSV** とスクリム CSV を自動判別して取り込みます。

---

## ディレクトリ構成

```text
cloud9-fearless-draft/
├── fearless_draft/
│   ├── data.py              # 2026 実証コーパスローダー・チーム/チャンピオン正規化
│   ├── pro_2026.json        # 10,002 試合ベースの 2026 プロデータ（160体・24チーム・396エッジ）
│   ├── engine.py            # 20 ステップ Bo5 状態機械・5! 解析・Expectimax・サイド助言
│   ├── ingest.py            # ライブ GRID GraphQL・GRID JSON・Oracle's Elixir/スクリム CSV
│   ├── brief.py             # 印刷用 Markdown コーチバインダー生成
│   ├── server.py            # 依存ゼロ ThreadingHTTPServer REST・静的配信サーバ
│   └── static/              # ビルド不要 HTML / CSS / JS ワークベンチ
├── scripts/build_pro_dataset.py
├── tests/test_engine.py     # 単体・コーパス整合性・GRID モック・HTTP E2E テスト 12 件
├── .idea/                   # PyCharm Pro 実行構成 & ネイティブ HTTP Client (.http)
├── .junie/guidelines.md     # JetBrains AI / Junie 設計契約
├── docs/AI_WORKFLOW_STORY.md
├── Dockerfile
├── render.yaml
└── pyproject.toml
```

---

## クイックスタート

```bash
# 1. 全 12 件の単体・データ整合性・GRID GraphQL モック・HTTP E2E テストを実行
python -m unittest discover -s tests -v

# 2. Web ワークベンチを起動（http://127.0.0.1:8787）
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### Docker / クラウドデプロイ

```bash
docker build -t fearless-desk .
docker run -p 8787:8787 -e PORT=8787 fearless-desk
```

同梱の [`render.yaml`](render.yaml) によりワンクリックでクラウド公開可能です（ヘルスチェック: `GET /api/health`）。

---

## JetBrains PyCharm Pro 連携

- `.idea/runConfigurations/Run_Unit_Tests.xml` — PyCharm 内で `12/12` テストを即実行。
- `.idea/runConfigurations/Run_Fearless_Desk.xml` — `http://127.0.0.1:8787` でサーバを起動。
- `.idea/httpRequests/fearless-desk-api.http` — `/api/health`, `/api/bootstrap`, `/api/import_grid`, `/api/auto_step`, `/api/export/brief` 向けネイティブ HTTP Client コレクション。
- `.junie/guidelines.md` および [`docs/AI_WORKFLOW_STORY.md`](docs/AI_WORKFLOW_STORY.md) — Best AI-Powered Workflow Story トラック向け反復エンジニアリング記録。

---

## 検証結果

- `python -m unittest discover -s tests -v`: **`12/12` PASS**（2026 実証コーパス整合性、Wilson 下限、`5!` フレックス割当、Game 5 40体ロック、Oracle's Elixir/スクリム CSV、実戦 `2026-05-23` C9 vs FLY GRID ハイドレーション、ライブ GRID GraphQL モック転送、勝率タイムライン校正、サイド選択助言、Phase-2 バン予測、HTTP E2E）。

## ライセンス

MIT License — [`LICENSE`](LICENSE) を参照。第三者著作権ゲームアート資産は一切含みません。
