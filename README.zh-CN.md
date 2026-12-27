[English](README.md) | [한국어](README.ko.md) | 简体中文 | [日本語](README.ja.md)

# FEARLESS DESK

**英雄联盟职业 Bo5 全局 BP（Hard Fearless Draft）求解器与宏观侦察工作台**  
为 **Cloud9 × JetBrains: Sky's The Limit Hackathon**（*LoL 宏观侦察与 BP 管理* + *Best AI-Powered Workflow Story*）打造。

- **在线演示（HTTPS）**：https://fearless-desk.onrender.com
- **GitHub 仓库**：https://github.com/wjsghk7664/cloud9-fearless-draft

> 零外部运行时依赖（纯 Python 3.12 标准库）。基于 **10,002 场 2026 真实职业赛事数据**（`160` 位英雄、`24` 支一级联赛战队、`216` 条实证对位克制、`180` 条实证组合协同），支持实时 **GRID Esports GraphQL** 拉取。

---

## 核心能力

- **2026 实证职业赛事语料库（`fearless_draft/pro_2026.json`）**：
  - 由 `scripts/build_pro_dataset.py` 从 `10,002` 场 2026 真实职业比赛（`20,004` 条战队记录、`100,020` 条选手记录）编译生成。
  - 覆盖 **`160` 位职业英雄**（实测 BP 率、胜率与多位置摇摆分布），内置 LCS（`Cloud9`、`FlyQuest`、`Team Liquid`、`LYON`、`Sentinels`、`Shopify Rebellion`）、LCK（`T1`、`Gen.G`、`Hanwha Life Esports`、`Dplus Kia`、`KT Rolster`、`BNK FEARX`）、LEC（`G2 Esports`、`Karmine Corp`、`Movistar KOI`、`Fnatic`、`GiantX`）与 LPL（`Bilibili Gaming`、`JD Gaming`、`Top Esports`、`Anyone's Legend`、`Invictus Gaming`、`Weibo Gaming`、`Team WE`）共 **`24` 支顶级战队**。
  - 提供 **`216` 条有向对位克制边**（`n >= 18`）与 **`180` 条队友协同边**（`n >= 24`），在 BP 面板直接展示实证样本量 `n`。
- **官方 20 步锦标赛 BP 状态机（`BB1`–`R5`）**：
  - 完整支持 **Hard Fearless**（第 5 局前最多全局锁定 40 位英雄）、**Soft Fearless** 与 **Standard** 赛制，内置换边、撤销（`Ctrl+Z`）、单局锁库与 30 秒舞台倒计时。
- **精确 `5! = 120` 二分图位置分配与双层 Expectimax 推荐**：
  - 对 120 种位置排列进行精确求解，实时化解多位置摇摆英雄的 `TOP / JGL / MID / BOT / SUP` 分配。
  - 每手给出 Top-5 推荐、透明因子拆分（`winprob_delta`、`matchup_ev`、`synergy_ev`、`flex_value`、`pinch_value`、`lookahead_adj`）以及 **Bo5 英雄池保留风险标签**（`BURN · 0S`、`WATCH · 1S`、`SAFE`）。
- **校准胜率波动曲线与第二轮针对 Ban 预测**：
  - 将残局阵容评分向中性职业基准（`0.72 × n/5`）归一化，避免 `B1` / `R1-R2` 交错选人产生先手虚高波动。
  - 提供可悬停 Tufte SVG 胜率曲线以及针对我方空缺位置的 **敌方第二轮针对 Ban Top-3 预测**。
- **英雄池燃尽矩阵、经验贝叶斯选边顾问与 Fearless Tree 分支**：
  - 使用单侧 **90% Wilson 置信下界（`z = 1.645`）** 过滤小样本偶然胜率，将选手熟练度划分为 `STAGE` / `SCRIM` / `EMERGENCY` 三档。
  - 结合样本阻尼（`damp = min(1.0, n_games / 10.0)`）推荐下一局 **蓝方 B1 vs 红方 R5 选边策略**。
  - 支持 **Fearless Tree 假设分支快照**、**一键分享系列赛链接**（`#state=...`）、`⌘K` 命令面板、浅色/深色双主题及 **可打印教练简报导出**（`/api/export/brief`）。
- **实时 GRID GraphQL、真实 2026 Bo5 注水与 Oracle's Elixir CSV**：
  - 支持直连 `https://api-op.grid.gg/live-data-feed/series-state/graphql`（`POST /api/grid_live`，仅通过请求头传递 `x-api-key`，永不落盘）。
  - 内置真实的 **`2026-05-23` LCS 季后赛 Bo5（`Cloud9 vs FlyQuest`）** 第 1–2 局 GRID 载荷，一键锁入 20 位英雄直达第 3 局。
  - 自动识别并解析多行 **Oracle's Elixir 2026 CSV** 与教练训练赛 CSV。

---

## 目录结构

```text
cloud9-fearless-draft/
├── fearless_draft/
│   ├── data.py              # 2026 实证数据集加载与战队/英雄归一化
│   ├── pro_2026.json        # 10,002 场 2026 职业数据（160 英雄、24 战队、396 条边）
│   ├── engine.py            # 20 步 Bo5 状态机、5! 分配、Expectimax、选边顾问
│   ├── ingest.py            # 实时 GRID GraphQL、GRID JSON、Oracle's Elixir 与训练赛 CSV 解析
│   ├── brief.py             # 可打印 Markdown 教练简报生成器
│   ├── server.py            # 零依赖 ThreadingHTTPServer REST 与静态服务
│   └── static/              # 零构建 HTML / CSS / JS 战术工作台
├── scripts/build_pro_dataset.py
├── tests/test_engine.py     # 12 项确定性单元、GRID 模拟传输与 HTTP E2E 测试
├── .idea/                   # PyCharm Pro 运行配置与原生 HTTP Client（.http）
├── .junie/guidelines.md     # JetBrains AI / Junie 架构约束
├── docs/AI_WORKFLOW_STORY.md
├── Dockerfile
├── render.yaml
└── pyproject.toml
```

---

## 快速启动

```bash
# 1. 运行全部 12 项单元、实证数据校验、GRID GraphQL 模拟与 HTTP 端到端测试
python -m unittest discover -s tests -v

# 2. 启动 Web 工作台（自动打开 http://127.0.0.1:8787）
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### Docker / 云端部署

```bash
docker build -t fearless-desk .
docker run -p 8787:8787 -e PORT=8787 fearless-desk
```

也可直接通过仓库内置的 [`render.yaml`](render.yaml) 一键部署（健康检查端点：`GET /api/health`）。

---

## JetBrains PyCharm Pro 集成

- `.idea/runConfigurations/Run_Unit_Tests.xml` — 在 PyCharm 内一键运行全部 `12/12` 测试。
- `.idea/runConfigurations/Run_Fearless_Desk.xml` — 启动 `http://127.0.0.1:8787` 本地工作台。
- `.idea/httpRequests/fearless-desk-api.http` — 原生 JetBrains HTTP Client 请求集合，覆盖 `/api/health`、`/api/bootstrap`、`/api/import_grid`、`/api/auto_step` 与 `/api/export/brief`。
- `.junie/guidelines.md` 与 [`docs/AI_WORKFLOW_STORY.md`](docs/AI_WORKFLOW_STORY.md) — Best AI-Powered Workflow Story 赛道完整迭代工程记录。

---

## 验证结果

- `python -m unittest discover -s tests -v`：**`12/12` PASS**（2026 实证数据完整性、Wilson 置信下界、`5!` 摇摆分配、第 5 局 40 英雄全局锁定、Oracle's Elixir 与训练赛 CSV 解析、真实 `2026-05-23` C9 vs FLY GRID 注水、GRID GraphQL 客户端模拟验证、胜率曲线校准、选边顾问、第二轮 Ban 预测及实时 HTTP E2E）。

## 许可证

MIT License — 详见 [`LICENSE`](LICENSE)。仓库不包含任何第三方受版权保护的游戏美术资源。
