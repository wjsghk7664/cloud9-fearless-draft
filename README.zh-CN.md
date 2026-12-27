[English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

# FEARLESS DESK v4

**职业英雄联盟 Bo5 全局无畏征召求解器、官方 GRID Series State JSON 与 Oracle's Elixir 侦察引擎、选边顾问、敌方二轮禁用预测器与出版级战术指挥台**

为 **Cloud9 × JetBrains: Sky's The Limit Hackathon** 打造（*赛道：League of Legends 宏观侦察与 BP 管理* + *加分赛道：Best AI-Powered Workflow Story*）。

---

## 为什么打造 FEARLESS DESK？

在现代职业 **Bo5 全局无畏征召（Hard Fearless Draft）** 规则下，任意一方在前几局选用过的英雄都会在剩余对局中全局禁用（第 5 局最多禁用 **40 个英雄**）。面对 30 秒赛场倒计时，手工电子表格难以同时追踪五路英雄池消耗、三路摇摆位分配、现在选用与保留至第 4–5 局的机会成本、小样本胜率偏差（Wilson 下界）、伤害结构失衡以及对手宏观习惯。

**FEARLESS DESK v4** 以零外部依赖的 Python 3.12 确定性分析引擎和瑞士报刊级战术 Web 指挥台（**ROOFLINE ATELIER — 皮肤 02 `EDITORIAL MONOLITH`**）取代零散表格。

---

## 核心能力

1. **官方 20 步职业 BP 状态机（第 1–5 局）**
   - 严格执行赛事流程（第一轮 6 禁 → 第一轮 6 选 → 第二轮 4 禁 → 第二轮 4 选），支持即时撤销（`Ctrl+Z`）、红蓝互换、重置、30 秒赛场计时器以及完整 Bo5 局间锁定。
   - 支持 **Hard Fearless**（Bo5 全局禁用）、**Soft Fearless**（本方禁用）与 **Standard Draft** 标准模式。
2. **精确二分图位置求解器（`5! = 120` 全排列）与实时场上克制/协同边**
   - 结合选手熟练度分层自动解析多路摇摆英雄（`Rumble`、`Poppy`、`Aurora`、`Maokai`、`Gragas`、`Smolder` 等）的最优 `TOP / JGL / MID / BOT / SUP` 分配。
   - 在 BP 界面直接展示**实时克制与协同边（`COUNTER` / `SYNERGY`）**，让教练一眼核验胜率变动依据。
3. **2 层 Expectimax 推荐器 + Bo5 Hold-Risk 经济标签 + 逐手胜率波动 SVG**
   - 每步推荐 Top-5 合法禁选（支持 `1`–`5` 快捷键），透明拆解 `winprob_delta`、`matchup_ev`、`synergy_ev`、`flex_value`、`pinch_value`、`lookahead_adj`，并用 **Hold-Risk 标签**（`BURN · 0S`、`WATCH · 1S`、`SAFE · 2+S`）量化第 4–5 局英雄池消耗风险。
   - 内嵌经过先手偏差数学归一化校准的**报刊级逐手胜率波动 Tufte SVG**，支持悬停任意节点回看当手增量。
4. **原生官方 GRID Series State JSON + Oracle's Elixir 2025/2026 CSV + 训练赛 CSV**
   - 原生解析官方 **GRID Esports GraphQL `seriesState` JSON**（`games[].draftActions`、`teams[].objectives`、`players[].character`），与赛季基础英雄池融合并**一键将已完赛局数同步至无畏禁用库**（例如导入前 2 局后直接跳转第 3 局并锁定 20 个英雄）。
   - 自动识别 **Oracle's Elixir** 多行比赛 CSV（`gameid,participantid,void_grubs,golddiffat15,ban1..ban5`）与教练训练赛 CSV，采用 **Wilson 90% 置信下界**过滤小样本偶然胜率。
5. **Bo5 选边顾问、敌方二轮针对禁用预测、英雄池消耗与一键分享链接**
   - **下局选边顾问**：综合剩余未锁 S 级英雄数量（`tier >= 0.91`）、敌方浅池位置及经验贝叶斯阻尼选边胜率，为第 2–5 局提供 **BLUE B1** 与 **RED R5** 选边建议。
   - **敌方二轮针对禁用预测**：在第二轮禁用前预警针对我方未选位置的最可能 3 个禁用威胁。
   - 完整追踪 5 名选手 `STAGE / SCRIM / EMERGENCY` 英雄池、无畏分支树、一键 **Bo5 系列赛分享链接（`#state=...`）**、可打印教练手册（`/api/export/brief`）、OKLCH 双主题与 **`⌘K` / `Ctrl+K`** 命令面板。

---

## 快速开始（CLI 或 JetBrains PyCharm Pro）

```bash
# 1. 运行单元测试、GRID JSON、选边顾问、禁用预测与 HTTP 端到端测试（11/11 项测试）
python -m unittest discover -s tests -v

# 2. 启动本地服务并打开 FEARLESS DESK
python -m fearless_draft.server --host 127.0.0.1 --port 8787 --open
```

### JetBrains 工具链集成

可直接使用 **JetBrains PyCharm Pro / IntelliJ IDEA Ultimate** 打开本目录：
- `.idea/runConfigurations/Run_FearlessDraft_Studio.xml` — 一键运行与调试配置
- `.idea/runConfigurations/Run_Unit_Tests.xml` — 一键单元测试运行配置
- `.idea/httpRequests/fearless-desk-api.http` — JetBrains IDE 原生 HTTP Client 一键接口验证集
- `.junie/guidelines.md` — 面向 JetBrains AI / Junie 的项目规范与验证命令
- AI 辅助工程日志见 [docs/AI_WORKFLOW_STORY.md](docs/AI_WORKFLOW_STORY.md)。

---

## 验证记录

已在 Python 3.12 本地完成验证（`python -m unittest discover -s tests -v`）：
- **`11/11` 项测试全部通过（0 警告）**：覆盖 61 英雄伤害归一化、三路摇摆二分图匹配、无畏禁用与分支树、第 5 局 40 英雄完整推演、Wilson 90% 过滤、GRID Series State JSON 解析与第 3 局 20 锁库水合、校准后逐手胜率曲线与实时边、选边顾问与二轮针对禁用预测及分享快照恢复、Oracle's Elixir CSV、训练赛 CSV 与全 AD 告警及实时 HTTP API 端到端流程。
- **浏览器视觉质检**：在 `1440×900` 与 `1280×900` 分辨率下验证双主题、GRID 锁库水合、SVG 节点悬停、`⌘K` 命令面板及全部 3 个标签页，`0` 控制台错误、`0` 水平溢出。

## 许可证

MIT License — 详见 [LICENSE](LICENSE)。
