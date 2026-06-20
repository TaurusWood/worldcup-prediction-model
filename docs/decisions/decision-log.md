# Decision Log

World Cup Match Prediction Model 项目决策日志。

---

## Confirmed（已确认）

### D001: 模型命名

- **日期**: 2026-06-19
- **决策**: 模型命名为 WCPM-v1（World Cup Probability & Score Model v1）
- **原因**: 明确模型定位——输出概率和比分，而非单纯胜负预测

### D002: MVP 样本范围

- **日期**: 2026-06-19
- **决策**: 第一版仅使用 2018 + 2022 世界杯小组赛（96 场）
- **原因**:
  - 数据质量较好
  - 赛制一致（32 队、8 组），小组激励变量容易验证
  - 样本量足够做初步判断
  - 暂不纳入淘汰赛（淘汰赛无小组出线容错率，逻辑不同）

### D003: 核心输出

- **日期**: 2026-06-19
- **决策**: 模型输出胜平负概率、最可能比分 Top 3、爆冷概率，而非仅预测单一比分
- **原因**: 足球比赛随机性大，概率输出比点预测更有实用价值

### D004: Baseline 模型

- **日期**: 2026-06-19
- **决策**: 设置两个 Baseline——赔率模型（最强基线）和 Elo+Poisson
- **原因**: 必须证明复杂模型比简单基线有显著增益，否则不应上线

### D005: 核心变量优先级

- **日期**: 2026-06-19
- **决策**: 12 个核心变量优先级如下：

| 优先级 | 变量 | 说明 |
|--------|------|------|
| 高 | EloDiff | 基础实力差 |
| 高 | MarketImpliedProbabilityDiff | 赔率隐含概率差 |
| 高 | SquadValueDiff | 身价差 |
| 高 | QualificationPenalty | 出线惩罚 |
| 高 | FavoriteCushion | 强队容错率 |
| 高 | PostOpeningShockResponse | 首战失利反弹 |
| 中 | RecentFormDiff | 近期状态差 |
| 中 | InjurySuspensionDiff | 伤病停赛影响 |
| 中 | HostAdvantage | 东道主优势 |
| 中 | RefereeTeamStyleFit | 裁判球队风格适配 |
| 中低 | RestTravelClimateDiff | 休息旅行气候差 |
| 中低 | GoalDiffRecent | 近期进球差 |

### D006: 消融实验设计

- **日期**: 2026-06-19
- **决策**: 采用递进消融实验，从 Baseline 0 到 Model H 逐层添加模块
- **模型分组**:
  - Baseline 0: 博彩赔率
  - Baseline 1: Elo + Poisson
  - Model A: Elo + Poisson + 身价
  - Model B: A + 阵容伤病
  - Model C: B + 战术风格
  - Model D: C + 小组激励
  - Model E: D + 裁判适配
  - Model F: E + 东道主/环境
  - Model G: F + 经济政治外部扰动
  - Model H: G + 首战失利反弹

### D007: 爆冷标签定义

- **日期**: 2026-06-19
- **决策**: 采用综合定义（赔率 + Elo + FIFA 排名 + 身价差），不使用主观标注
- **规则**:
  - 热门方隐含胜率 ≥ 60% 但未胜 → upset
  - 热门方隐含胜率 ≥ 70% 但输球 → major_upset

### D008: 政治经济变量处理

- **日期**: 2026-06-19
- **决策**: 政治经济变量推迟到第二版，第一版先跑通足球内部变量
- **原因**:
  - 样本少，容易过拟合
  - 与身价、FIFA 排名、Elo 高度共线
  - 容易出现叙事性解释
  - 需通过消融实验验证独立预测价值

### D009: 数据防泄漏原则

- **日期**: 2026-06-19
- **决策**: 每场比赛只能使用开赛前已知数据
- **禁止**: 用整届赛后表现回推小组赛、用赛后身价变化、用淘汰赛后排名、用赛后 xG

### D010: 技术栈选型

- **日期**: 2026-06-19
- **决策**: Python 3.11+, hatchling 构建, pandas + numpy + scipy 运行时, pytest 测试
- **原因**:
  - 简单可维护，低成本起步
  - CSV 作为数据交换格式，无需数据库
  - 不引入深度学习框架、复杂 ML 平台、Web 框架
  - 后续可按需升级（sklearn 做校准、parquet 做存储）

### D011: MVP 工程闭环状态

- **日期**: 2026-06-19
- **决策**: MVP 工程闭环完成，预测能力处于赔率基线阶段
- **已完成**:
  - pyproject.toml + src/wcpm/ 包结构
  - schema.py: MatchRecord dataclass, INPUT/LABEL_FIELDS 互斥
  - baseline_odds.py: overround_correct + BaselineOdds
  - io.py: CSV 读写，read_matches/write_predictions
  - metrics.py: Brier Score, 1X2 Accuracy, Upset Recall/Precision, assign_upset_label
  - CLI: python -m wcpm input.csv -o output.csv
  - 测试: 64 tests, 100% pass
- **未完成**: 还不能输出比分 Top 3（需 Baseline 1: Elo+Poisson）

### D012: market_implied_* 与 p_* 字段分离

- **日期**: 2026-06-19
- **决策**: MatchRecord 中 market_implied_a/draw/b 为输入侧衍生特征（由 compute_fields() 填充），p_a_win/draw/b 为模型输出（仅由 model.predict() 写入）
- **原因**:
  - 旧设计在 compute_fields() 中直接填充 p_*，模糊了"输入特征"和"模型预测"的边界
  - 后续模型（Elo+Poisson 等）需要基于 market_implied_* 做调整后输出不同的 p_*
  - Baseline 0 中 p_* = market_implied_*（无调整），但字段职责已经分离

### D013: upset_risk 定义

- **日期**: 2026-06-19
- **决策**: upset_risk = 1 - favorite_win_prob，仅在 favorite_prob ≥ 60% 时输出，否则为 0
- **原因**:
  - 旧定义 1 - max(p_a, p_d, p_b) 本质是"不确定性"，不是"爆冷风险"
  - 项目定义中爆冷 = "热门方未胜"，应基于热门方胜率计算
  - 均势比赛（无明确热门）不应有"爆冷"概念
  - draw 概率不参与 favorite 判定（平局不是"一方赢"）

---

### D014: Baseline 1 范围限定

- **日期**: 2026-06-19
- **决策**: Baseline 1 (EloPoisson) 范围严格限定为 Elo + 独立 Poisson，不含任何额外特征层
- **参数**: base_goals=1.2（均势时期望进球/队），elo_scale=800（Elo 敏感度），max_goals=8（截断点）
- **输出**: p_a_win, p_draw, p_b_win, top_score_1/2/3
- **不包含**: 身价、伤病、战术风格、小组激励、裁判适配、东道主效应
- **原因**:
  - 目标不是比赔率更准，而是让项目首次具备"比分分布生成能力"
  - 保持足够窄的范围才能形成清晰的比较基线
  - EloPoisson 的平局概率天然偏高（独立 Poisson 特性），后续版本通过 Dixon-Coles 修正
- **状态**: 已实现，94 tests pass；CLI 已接入（--model elo-poisson 为默认）

### D015: CLI 模型切换

- **日期**: 2026-06-19
- **决策**: CLI 支持 `--model odds|elo-poisson`，默认 `elo-poisson`
- **原因**:
  - EloPoisson 是当前能力最强的模型（比分 + 概率），应作为默认
  - Baseline 0 (odds) 保留用于对比验证
  - 端到端测试覆盖两个模型路径（test_cli.py, 7 tests）

### D016: 评估模块 — 从"能预测"到"能判断预测好坏"

- **日期**: 2026-06-19
- **决策**: 实现 `wcpm.evaluation.evaluate` 模块，支持 CLI `--evaluate` 模式
- **功能**:
  - `evaluate_model()`: 对单个模型输出 Brier / Accuracy / Upset Recall-Precision
  - `compare_models()`: 并行运行 Baseline 0 (odds) 和 Baseline 1 (elo-poisson)，输出对比表
  - CLI: `python -m wcpm input.csv --evaluate` 一键对比
- **输入要求**: CSV 必须含 `actual_goals_a`, `actual_goals_b`, `actual_result` 标签字段
- **示例数据**: `data/sample/sample_labeled.csv`（10 场 2022 世界杯真实赛果）
- **测试**: 105 tests pass，含 9 个评估专项测试 + 2 个 CLI e2e

### D017: 评估样本扩展到完整 2022 世界杯小组赛 48 场

- **日期**: 2026-06-19
- **决策**: 评估数据集从 10 场扩展到 48 场（2022 世界杯全部小组赛）
- **数据**: `data/sample/worldcup_2022_group.csv`，含实际赛果 + 自动标注 upset_label
- **标签分布**: expected=37, upset=4, near_upset=4, major_upset=3
- **48 场评估基线**:

  | 指标 | Baseline 0 (odds) | Baseline 1 (elo-poisson) |
  |------|:---:|:---:|
  | Brier | 0.5994 | 0.6023 |
  | Accuracy | 54.17% | 54.17% |
  | Upset Recall | **85.7%** | 28.6% |
  | Upset Precision | 37.5% | 22.2% |

- **解读**:
  - 两个模型 Brier/Accuracy 几乎一致（elo-poisson 不比赔率差但也不更好）
  - 博彩赔率在爆冷识别上远超 Elo（recall 85.7% vs 28.6%）
  - Elo 的机械式预测对冷门不敏感，这是后续需要修正的方向
  - 10 场样本下 brier 0.61 vs 0.60 的差距在 48 场上缩小到 0.599 vs 0.602
- **测试**: 128 tests pass

### D018: Upset Error Audit — 冷门漏判根因定位

- **日期**: 2026-06-19
- **决策**: 实现 `wcpm.evaluation.audit` 模块，逐场诊断冷门误判类型
- **输出**: per-match CSV + 聚合统计表（CLI: `--audit`）

**48 场审计关键发现**:

| 发现 | 数据 |
|------|------|
| Odds 抓到但 Elo 漏掉的冷门 | **5 场** (odds recall 85.7% vs elo 28.6%) |
| 两模型共同漏掉 | **0 场** |
| Elo 抓到但 Odds 漏掉 | 1 场 |
| Elo 是否系统性低估平局 | **否** — avg P(draw) odds=24.9%, elo=24.4%, 差距仅 0.5% |
| Top-3 比分命中率 | 35.4% (17/48) |

**结论**:
- EloPoisson 冷门漏判不是因为低估平局，而是因为**低估弱队胜率**（给了弱队太低的 win probability）
- 纯 Elo 模型无法捕捉市场已定价的冷门信号（状态、伤病、战术、动机）
- 下一步优先级：市场赔率校准 > 小组激励 > Dixon-Coles
- 不建议单独加小组激励引擎——先在 Elo 预测上叠加 market_implied 校准

- **CLI**: `python -m wcpm input.csv --audit -o audit.csv`
- **测试**: 148 tests pass

### D019: Hybrid Calibration Sweep — 市场锚定实验

- **日期**: 2026-06-19
- **决策**: 实现 alpha sweep (0.0–1.0) 寻找最优 odds/elo 混合比
- **方法**: `p_final = alpha * p_odds + (1-alpha) * p_elo`，scores 始终来自 elo-poisson

**48 场 sweep 结果**:

| alpha | Brier | Accuracy | Upset Recall | Upset Prec | 说明 |
|:-----:|:-----:|:--------:|:------------:|:----------:|------|
| 0.00 | 0.6023 | 0.5417 | 0.2857 | 0.2222 | pure elo |
| 0.50 | 0.5996 | 0.5417 | 0.5714 | 0.3077 | |
| 0.70 | 0.5992 | 0.5417 | 0.5714 | 0.2667 | |
| **0.80** | **0.5991** | 0.5417 | 0.7143 | 0.3571 | ★brier |
| 1.00 | 0.5994 | 0.5417 | **0.8571** | 0.3750 | pure odds ★upset |

**结论**:
- Brier 最优 alpha=0.80 (0.5991)，但 pure odds (0.5994) 差距仅 0.0003——可忽略
- Accuracy 在所有 alpha 上完全持平 (54.17%)——blend 不改变 argmax 预测
- Upset Recall 随 alpha 单调递增——更多 odds = 更多冷门被识别
- **核心结论: 1X2 概率直接用 odds，EloPoisson 的价值在比分生成**

**下一步决策**:
- 不将 HybridModel 设为默认——alpha=1.0 (pure odds) 已足够
- EloPoisson 保留为默认（因为它同时输出概率和比分，且概率不比 odds 差太多）
- 未来改进方向：保持 1X2 概率的市场锚定，用非概率信号增强冷门识别

- **CLI**: `python -m wcpm input.csv --calibrate`
- **测试**: 154 tests pass

### D020: Production v0 — MarketEloScoreModel

- **日期**: 2026-06-19
- **决策**: 正式定义 Production v0 模型，结束实验发散阶段
- **模型**: `MarketEloScoreModel` (CLI: `market-elo`, 设为默认)
  - 1X2 概率 → market_implied (odds 去 overround)
  - 比分 Top 3 → EloPoisson
  - 冷门风险 → 基于 market probs 计算

**比分基线验证**:

| 方法 | Top-3 Hit Rate |
|------|:---:|
| Naive (1-0, 1-1, 2-0) | 29.17% |
| EloPoisson | 35.42% |
| **Lift** | **+6.25%** |

- EloPoisson 比静态基线多命中 3 场，价值确认
- 35.4% 虽不算高，但世界杯比分天然高方差，天花板有限

**CLI 模型注册**:
| 模型名 | 概率源 | 比分 | 用途 |
|--------|--------|------|------|
| `market-elo` (默认) | odds | EloPoisson | 生产预测 |
| `elo-poisson` | Elo | EloPoisson | 对比基线 |
| `odds` | odds | 无 | 对比基线 |

- **CLI**: `python -m wcpm input.csv` 默认使用 market-elo
- **测试**: 154 tests pass

### D021: 2026 Live Prediction Kit

- **日期**: 2026-06-19
- **决策**: 构建 2026 世界杯实时预测工具链，停止模型实验发散
- **新增**:
  - `data/live/worldcup_2026_matches.csv`: 待预测比赛模板
  - `data/live/README.md`: 赛前更新流程文档
  - `src/wcpm/report.py`: Markdown 人类可读报告生成器
  - `outputs/README.md`: 输出目录使用说明
  - CLI `--report` 标志: `python -m wcpm input.csv --report report.md`
- **pyproject.toml**: 版本号升级到 2.0.0
- **报告特性**: 胜平负概率表、Top 3 比分、冷门风险等级(🔴🟡🟢)、Elo 差、模型说明
- **工作流**: 赛前更新 odds/Elo → 运行预测 → CSV + Markdown 双输出

### D022: 简易文本输入 — OCR 友好，Elo 自动匹配

- **日期**: 2026-06-19
- **决策**: 支持纯文本输入格式，降低非技术用户使用门槛
- **格式**: `TeamA 1.18/7.00/15.00 TeamB` 或 `TeamA vs TeamB 1.44 4.33 7.00`
- **自动匹配**: Elo 从 `data/elo/elo_2026.csv` 查表（48 队预置）
- **CLI**: `python -m wcpm matches.txt --text --report report.md`
- **outputs/README.md**: 重写为面向非技术用户的使用说明

### D023: Score Portfolio 与 2026 赛后评估集

- **日期**: 2026-06-20
- **决策**: 增加比分组合选择层，不改变 Production v0 模型本身
- **原因**:
  - 单场 Top 3 命中仍会在多场串关中产生组合爆炸
  - `upset_risk` 是胜平负层面的风险，需要显式转成 draw cover / underdog protection
  - 选择层比继续增加比分数量更符合低成本娱乐向使用
- **新增**:
  - `src/wcpm/portfolio.py`: 主推 / 防守 / 爆冷保护三层比分选择
  - CLI `--portfolio`: 输出 Conservative / Balanced / Upset-Protected 组合方案
  - `data/live/worldcup_2026_results.csv`: 只记录已核实完赛结果，用于本届持续评估
- **边界**: Portfolio 是组合压缩工具，不是新概率模型；赛后评估样本不足时只作为 smoke check

---

### D024: Score Portfolio Optimizer v1

- **日期**: 2026-06-20
- **决策**: 将 portfolio 从固定分层枚举升级为低成本组合优化器
- **原因**:
  - 多场比赛串关时，逐场 3 个比分会快速膨胀成大量组合
  - 用户真正需要的是有限组合内的优先级，而不是完整枚举
  - `upset_risk` 必须在组合层显式体现，否则比分输出会和风险提示脱节
- **实现**:
  - 组合概率 = 各场 EloPoisson 比分概率的乘积，仅用于相对排序
  - CLI 新增 `--portfolio-max` 控制 Optimized Portfolio 输出数量
  - 高风险比赛会强制保留至少一个 cover / upset 组合路径
- **边界**: 不引入投注金额、Kelly、赔率回报或 EV 最大化；v1 只解决组合压缩与风险覆盖

---

### D025: 2026 Live Results 回填口径

- **日期**: 2026-06-20
- **决策**: 本届赛后评估集优先使用最终赔率作为评估赔率
- **原因**:
  - closing odds 通常比初始赔率更接近赛前市场共识
  - 当前 Production v0 的 1X2 概率源就是 market implied probability
  - 比分评估依赖 Elo；缺 Elo 的球队不猜测、不写入主评估集
- **执行**:
  - 用户提供 20 场赛果后，已回填其中 Elo 完整的 13 场
  - 加上原有 2 场，`data/live/worldcup_2026_results.csv` 当前可评估样本为 15 场
  - 暂缺 Elo 的球队: Uzbekistan, Panama, IvoryCoast, Bosnia, CzechRepublic
- **边界**: 当前回填按用户提供数据处理；若作为正式公开结论，需要逐场来源核实

---

## Rejected（已否决）

### R001: 直接使用 GDP/政治稳定性作为预测变量

- **日期**: 2026-06-19
- **否决原因**:
  - 与足球专属变量（身价、联赛水平、球员旅欧比例）高度共线
  - 容易产生叙事性解释（"穷国更容易爆冷"）
  - 需事件化处理才有独立预测价值
- **替代方案**: 以 FederationDisruptionRisk 事件化变量代替，足球资源变量（EconomicFootballResourceIndex）优先于宏观经济变量

### R002: 政治弱国爆冷因子

- **日期**: 2026-06-19
- **否决原因**: "政治弱国"表述过于主观，不适合直接进模型
- **替代方案**: 使用 World Bank WGI 具体指标，且仅通过 PreparationDisruptionRisk 间接入模

### R003: 主观定义爆冷

- **日期**: 2026-06-19
- **否决原因**: 凭感觉标注不可复现
- **替代方案**: 综合赔率 + Elo + 排名 + 身价差的规则化标签

### R004: 一版包含所有变量

- **日期**: 2026-06-19
- **否决原因**: 样本仅 96 场，全变量容易严重过拟合
- **替代方案**: MVP 仅 12 个核心变量，后续通过消融实验逐步扩展

---

## Open Questions（待定）

### Q001: 淘汰赛模型

- **状态**: 待定
- **问题**: 淘汰赛没有小组出线容错率，激励逻辑完全不同，是否需要独立模型？
- **当前假设**: 小组赛模型稳定后，单独设计淘汰赛版本

### Q002: 2026 新赛制适配

- **状态**: 待定
- **问题**: 48 队、12 组、8 个小组第三晋级的赛制如何影响激励变量？
- **当前假设**: 先验证 32 队赛制下的模型，再调整参数适配 48 队

### Q003: xG 数据可得性

- **状态**: 待定
- **问题**: StatsBomb/Opta xG 数据覆盖范围和获取成本？
- **当前假设**: 先用近 20 场进球/失球代替，有 xG 数据时再升级

### Q004: 实时数据更新

- **状态**: 待定
- **问题**: 赛前首发名单公布后，首发身价和阵容变量是否需要实时更新？
- **当前假设**: 设计两阶段预测——赛前 24h 初预测 + 首发公布后修正

---

## Assumptions（当前假设）

### A001: 小组第三轮已晋级强队更容易爆冷

- **验证方式**: 筛选第三轮，控制 EloDiff，看已晋级强队的热门不胜率是否显著更高
- **验证状态**: 待验证

### A002: 强队容错率高时爆冷概率上升

- **验证方式**: 控制 EloDiff、赔率、身价后，看 FavoriteCushion 是否显著提高 P(热门不胜)
- **验证状态**: 待验证

### A003: 强队首战输球后第二场反弹概率上升

- **验证方式**: 筛选第二轮，找出首轮爆冷的强队，观察第二场胜率变化
- **验证状态**: 待验证
- **注意**: 需区分"真强队失误型"和"伪强队暴露型"

### A004: 裁判风格对胜平负增益有限，对牌数/点球/大小球更有效

- **验证方式**: RefereeStyleFit 对不同预测目标的增益对比
- **验证状态**: 待验证

### A005: 东道主效应正向但与其他变量高度相关

- **验证方式**: HostAdvantage 在控制球队实力、裁判、旅行距离后的独立增益
- **验证状态**: 待验证

---

## Next Step（下一步）

1. ✅ 编写 WCPM-v1 完整模型规范（已完成）
2. ✅ 编写数据集字段规范（已完成）
3. ✅ 构建 Baseline 0：赔率隐含概率模型（已完成，64 tests pass）
4. ✅ 构建 Baseline 1：Elo + Poisson 比分分布模型（已完成，CLI 已接入）
5. ✅ 评估模块：Baseline 0 vs Baseline 1 对比（已完成）
6. ✅ 2022 世界杯小组赛 48 场完整评估基线（已完成）
7. ✅ Upset Error Audit — 冷门漏判根因定位（已完成）
8. ✅ Hybrid Calibration Sweep — alpha 0.0–1.0 实验完成
   → 结论: 1X2 概率直接用 odds，Elo 价值在比分生成
9. ✅ Production v0 — MarketEloScoreModel 上线
10. ✅ 2026 Live Prediction Kit — CSV 模板 + Markdown 报告 + 工作流文档
11. ✅ 简易文本输入 — OCR 友好，Elo 自动匹配，非技术用户可用
12. ✅ Score Portfolio — 分层比分组合方案（主推 / 防守 / 爆冷保护）
13. ✅ 2026 已完赛结果集 — 赛果回填 → `--evaluate`
14. ✅ Score Portfolio Optimizer v1 — 组合概率排序 + 数量上限 + 高风险保护
15. ✅ 2026 Live Results 首批扩容 — 当前 15 场可评估样本
16. 🔜 补齐缺失 Elo 后回填剩余 7 场
17. 🔜 持续回填本届已完赛比赛，累计样本后复盘 portfolio 命中率
18. 🔜 扩展到 2018 世界杯小组赛 48 场（联合 96 场交叉验证）
19. 🔜 如样本证明需要，再考虑 Dixon-Coles 或小组激励变量

---

*最后更新: 2026-06-20 | 版本: 2.4*
