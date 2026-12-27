[English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK v4

**競技 League of Legends 向け Bo5 ハードフィアレスドラフト解析器・公式 GRID Series State JSON／Oracle's Elixir スカウティングエンジン・サイド選択アドバイザー・Phase 2 ターゲットバン予測器・エディトリアル戦術デスク**

**Cloud9 × JetBrains: Sky's The Limit Hackathon** 出展作品（*部門: League of Legends マクロスカウティング & ドラフト管理* + *ボーナストラック: Best AI-Powered Workflow Story*）。

---

## なぜ FEARLESS DESK なのか？

現行の競技 **Bo5 ハードフィアレスドラフト**では、いずれかのチームが前のゲームでピックしたチャンピオンがシリーズ終了までグローバルにロックされます（Game 5 時点で最大 **40 体ロック**）。30 秒のステージクロック下で、ロール別プール消耗、3 レーンフレックス最適割当、Game 4–5 に向けた温存対消費の機会費用、Wilson 下限補正、ダメージ偏り、相手マクロ傾向を手動スプレッドシートで同時に追うのは困難です。

**FEARLESS DESK v4** は場当たり的なスプレッドシートを、外部依存ゼロの Python 3.12 決定論的エンジンとスイス・ブロードシート設計の Web コマンドデスク（**ROOFLINE ATELIER — Skin 02 `EDITORIAL MONOLITH`**）に置き換えます。

---

## 主な機能

1. **公式 20 ステップ競技ドラフト状態マシン（Game 1–5）**
   - 公式手順（Phase 1 バン 6 → Phase 1 ピック 6 → Phase 2 バン 4 → Phase 2 ピック 4）を制御し、即時 Undo（`Ctrl+Z`）、サイド入替、リセット、30 秒ステージクロック、ゲーム勝敗確定・ロックに対応します。
   - **Hard Fearless**（グローバルロック）、**Soft Fearless**（自チーム限定ロック）、**Standard Draft** に対応。
2. **厳密二部マッチングロール解析（`5! = 120` 順列）& ライブ盤面エッジ**
   - 複数レーンフレックス（`Rumble`, `Poppy`, `Aurora`, `Maokai`, `Gragas`, `Smolder` 等）を選手熟練度ティアに基づき最適な `TOP / JGL / MID / BOT / SUP` 配置へ自動割り当てします。
   - ドラフト画面内に **ライブ有向カウンター／シナジーエッジ（`COUNTER` / `SYNERGY`）** を即時表示し、勝率変動の根拠を透明化します。
3. **2-Ply Expectimax 推奨 + Bo5 Hold-Risk 経済学 + ターン別勝率推移 SVG**
   - 各ターンの上位 5 手（`1`–`5` キー）を要因分解（`winprob_delta`, `matchup_ev`, `synergy_ev`, `flex_value`, `pinch_value`, `lookahead_adj`）付きで提示し、Game 4–5 枯渇リスクを **Hold-Risk タグ**（`BURN · 0S`, `WATCH · 1S`, `SAFE · 2+S`）で表示します。
   - 先手バイアスを数学的に補正した**ターン別勝率スイング Tufte SVG** と各ノードのホバー検査を搭載。
4. **公式 GRID Series State JSON + Oracle's Elixir 2025/2026 CSV + スクリム CSV**
   - 公式 **GRID Esports GraphQL `seriesState` JSON**（`games[].draftActions`, `teams[].objectives`, `players[].character`）をネイティブ解析し、ベースライン選手プールと統合しつつ**完了ゲームを直接フィアレスボールトへハイドレーション**（例：Game 1–2 反映 → 20 体ロック済みの Game 3 へ即時遷移）します。
   - **Oracle's Elixir** マルチ行 CSV（`gameid,participantid,void_grubs,golddiffat15,ban1..ban5`）とスクリム CSV を自動判別し、**Wilson 90% 信頼下限**で小標本ブレを抑制します。
5. **Bo5 サイド選択アドバイザー、相手 Phase 2 バン予測、プール消耗 & 共有リンク**
   - **次ゲーム サイド選択アドバイザー**：残存未ロック S ティア数（`tier >= 0.91`）、相手の浅いロールプール、経験ベイズ補正済みサイド勝率を統合し、Game 2–5 の **BLUE B1** 対 **RED R5** 最適サイドを推奨します。
   - **相手 Phase 2 ターゲットバン予測器**：Phase 2 前に自チームの未確定ロールを狙う上位 3 体のバン脅威を事前警告します。
   - 5 選手の `STAGE / SCRIM / EMERGENCY` プール、フィアレスツリー分岐、ワンクリック **Bo5 共有リンク（`#state=...`）**、印刷対応コーチバインダー（`/api/export/brief`）、OKLCH 両極性、**`⌘K` / `Ctrl+K`** コマンドパレットを実装。

---

## クイックスタート（CLI または JetBrains PyCharm Pro）

```bash
# 1. ユニット・GRID JSON・サイド選択・バン予測・HTTP E2E テスト実行（11/11 テスト）
python -m unittest discover -s tests -v

# 2. ローカルサーバーを起動し FEARLESS DESK を開く
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### JetBrains ツール連携

**JetBrains PyCharm Pro / IntelliJ IDEA Ultimate** でそのまま開けます：
- `.idea/runConfigurations/Run_FearlessDraft_Studio.xml` — ワンクリック起動・デバッグ設定
- `.idea/runConfigurations/Run_Unit_Tests.xml` — ワンクリック unittest ランナー
- `.idea/httpRequests/fearless-desk-api.http` — JetBrains IDE ネイティブ HTTP クライアント一括実行ファイル
- `.junie/guidelines.md` — JetBrains AI / Junie ワークフロー向けガイドラインおよび検証コマンド
- AI 協働開発ログは [docs/AI_WORKFLOW_STORY.md](docs/AI_WORKFLOW_STORY.md) を参照してください。

---

## 検証結果

Python 3.12 ローカル環境にて検証済み（`python -m unittest discover -s tests -v`）：
- **`11/11` テスト合格（警告 0 件）**：61 チャンピオン正規化、3 ロールフレックス二部マッチング、ハードフィアレスロック＋分岐ツリー、Game 5 の 40 体ロック完全 Bo5 シミュレーション、Wilson 90% 補正、GRID Series State JSON 解析＋Game 3 の 20 体ボールトハイドレーション、先手補正済み勝率スイング推移＋ライブエッジ、サイド選択アドバイザー＋Phase 2 バン予測＋共有リンク復元、Oracle's Elixir CSV、スクリム CSV＋AD 偏重警告、HTTP API E2E を確認。
- **ブラウザ視覚検証**：`1440×900`・`1280×900` にて両極性、GRID ハイドレーション、SVG ホバー、`⌘K` コマンドパレット、全 3 タブでコンソールエラー `0 件`・水平オーバーフロー `0 件`を確認。

## ライセンス

MIT License — 詳細は [LICENSE](LICENSE) を参照してください。
