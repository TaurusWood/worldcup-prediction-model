# WCPM-v1: World Cup Probability & Score Model v1

世界杯比赛预测模型完整规范。

---

## 1. 模型概述

### 1.1 模型定位

WCPM-v1 是一个多层世界杯足球比赛预测模型，输出概率分布而非单一预测值。

### 1.2 核心输出

| 输出 | 符号 | 说明 |
|------|------|------|
| 胜平负概率 | P(A 胜), P(平), P(B 胜) | 三分类概率 |
| 最可能比分 Top 3 | Score Top 3 | 从分布中取最高概率的 3 个比分 |
| 爆冷概率 | P(Upset) | 热门不胜的概率 |
| 大小球概率 | P(Over/Under) | 总进球数分布 |
| 双方进球概率 | P(BTTS) | Both Teams To Score |
| 模型置信度 | Confidence | 预测可信度评分 |

### 1.3 适用范围

- **v1**: 世界杯小组赛（32 队赛制，2018/2022）
- **v2**: 扩展到淘汰赛
- **v3**: 适配 48 队新赛制（2026）

---

## 2. 模型架构

### 2.1 层次总览

```
WCPM-v1
├── A. 基础实力层 Base Strength           (权重 ~30%)
├── B. 进攻防守层 Goal Ability            (权重 ~18%)
├── C. 阵容可用性层 Availability          (权重 ~10%)
├── D. 战术匹配层 Tactical Matchup        (权重 ~12%)
├── E. 赛程环境层 Schedule & Environment   (权重 ~8%)
├── F. 小组激励层 Incentive Engine        (权重 ~12%)
├── G. 爆冷风险层 Upset Engine             (权重 ~8%)
├── H. 裁判适配层 Referee Fit              (权重 ~5%)
├── I. 东道主/准主场层 Host Context        (权重 ~4%)
├── J. 外部扰动层 Disruption Risk          (权重 ~3%)
└── K. 比分生成层 Score Distribution
```

> 注：权重总和超过 100% 是因 G 层（爆冷风险）不是独立基础层，而是对其他层的二次组合修正。

### 2.2 计算流程

```
基础模型输出 λ_A / λ_B
        ↓
小组激励修正
        ↓
裁判/环境修正
        ↓
爆冷风险修正
        ↓
比分矩阵
```

---

## 3. 各层详细设计

### 3.1 A 层：基础实力层 (Base Strength)

**目标**: 建立球队基础实力评估，这是模型主干，不能被叙事变量盖过。

| 指标 | v1 权重 | 数据来源 |
|------|---------|----------|
| 博彩市场隐含概率 | 10% | closing odds |
| Elo / SPI / FIFA rating | 8% | Elo、FIFA 排名 |
| 球队总身价 | 5% | Transfermarkt |
| 首发身价 | 4% | 首发名单后更新 |
| 大赛经验 | 3% | 世界杯、洲际杯、欧冠经验 |

**计算逻辑**:

```
BaseStrength = MarketImplied × 0.10
             + EloNormalized × 0.08
             + SquadValueNormalized × 0.05
             + StartingXIValueNormalized × 0.04
             + TournamentExperienceScore × 0.03
```

**注意事项**:
- FIFA 排名自 2018 年后采用 SUM 模型，本质是赛后增减积分。最好和 Elo、赔率一起使用。
- 博彩赔率需做 overround 校正（去除庄家 margin）得到真实隐含概率。

### 3.2 B 层：进攻防守层 (Goal Ability)

**目标**: 评估球队的进攻产出和防守能力。

| 指标 | v1 权重 | 说明 |
|------|---------|------|
| 近 20 场进球 | 3% | 注意对手强度 |
| 近 20 场失球 | 3% | 同上 |
| xG / xGA | 5% | 有数据时优先 |
| 射门质量 | 2% | 禁区内射门、绝佳机会 |
| 定位球攻防 | 3% | 世界杯非常关键 |
| 门将扑救表现 | 2% | 弱队爆冷常靠门将 |

**计算公式（简化版）**:

```
GoalAbility_Attack = RecentGoalsPerGame × 0.03
                   + xGPerGame × 0.05
                   + ShotQualityScore × 0.02
                   + SetPieceAttackScore × 0.03

GoalAbility_Defense = RecentConcededPerGame × 0.03
                    + xGAPerGame × 0.05
                    + KeeperSaveScore × 0.02
                    + SetPieceDefenseScore × 0.03
```

### 3.3 C 层：阵容可用性层 (Availability)

**目标**: 评估伤病、停赛、轮换对球队实际战力的影响。

| 指标 | v1 权重 | 说明 |
|------|---------|------|
| 关键球员伤病 | 4% | 中轴线权重大 |
| 停赛 | 2% | 红黄牌累积 |
| 首发稳定性 | 2% | 大赛默契 |
| 替补深度 | 2% | 强队轮换能力 |

**关键位置权重**:

```
门将 > 中卫 > 后腰 > 中锋 > 边后卫 > 边锋
```

**特别规则**: 弱队打强队时，门将和中卫权重上调。

**计算公式**:

```
AvailabilityScore =
    InjuryScore(position_weighted) × 0.04
  + SuspensionScore × 0.02
  + LineupStabilityScore × 0.02
  + BenchDepthScore × 0.02
```

### 3.4 D 层：战术匹配层 (Tactical Matchup)

**目标**: 评估两队战术风格的克制关系，这是爆冷预测的核心。

| 指标 | v1 权重 | 说明 |
|------|---------|------|
| 高压 vs 出球能力 | 3% | 强强对话核心 |
| 低位防守 vs 破密集能力 | 3% | 爆冷核心 |
| 反击速度 vs 回防速度 | 2% | 弱队胜强队常见路径 |
| 定位球错位 | 2% | 身高、争顶、二点球 |
| 边路对位 | 2% | 具体到边锋/边后卫 |

**爆冷常见战术路径**（非"弱队全面更强"）:

1. 低位防守成功
2. 门将超常发挥
3. 定位球/反击进球
4. 强队久攻不下
5. 强队被迫压上后暴露身后

**计算公式**:

```
TacticalFit_A =
    PressResistanceScore × 0.03
  + LowBlockBreakScore × 0.03
  + CounterAttackScore × 0.02
  + SetPieceMismatchScore × 0.02
  + WideMatchupScore × 0.02
```

### 3.5 E 层：赛程环境层 (Schedule & Environment)

**目标**: 评估休息、旅行、气候等外部物理因素。

| 指标 | v1 权重 |
|------|---------|
| 休息天数 | 2% |
| 旅行距离 | 2% |
| 气候适应 | 2% |
| 海拔/湿度/高温 | 1% |
| 开球时间 | 1% |

**2026 特别关注**: 横跨美国、加拿大、墨西哥 16 个主办城市，旅行和气候差异比 2022 卡塔尔更复杂。

### 3.6 F 层：小组激励层 (Incentive Engine) ★ 核心特色

**目标**: 量化出线形势对球队战术动机的影响。

| 指标 | v1 权重 | 说明 |
|------|---------|------|
| 出线容错率 | 4% | 平/负后是否仍可出线 |
| 争第一动机 | 2% | 避强敌、赛程路径 |
| 第三名晋级概率 | 2% | 2026 尤其重要 |
| 必须赢压力 | 2% | 第二/第三轮关键 |
| 默契平局风险 | 1% | 双方平局均可接受 |
| 已晋级轮换风险 | 1% | 第三轮尤其重要 |

**核心变量定义**:

```
QualificationPenalty =
    P(出线 | 赢)
  - P(出线 | 平/负)

FavoriteCushion = 1 - QualificationPenalty
```

**入模规则**:

| 场景 | 调整方向 |
|------|----------|
| FavoriteCushion 高 | 平局概率上调，强队大胜概率下调，弱队不败概率上调 |
| FavoriteCushion 低 | 强队胜率上调，平局概率下调 |
| 第三轮已晋级 | 轮换风险上升，热门不胜概率上升 |
| 双方可接受平局 | 平局概率上调，DrawInflation 激活 |

**注意**: FavoriteCushion 高不是直接上调弱队胜率，而是上调"弱队不败"概率。

**2026 年特殊规则**: 小组第三有 8/12 可以晋级（FIFA 官方规则：第三名比较顺序为积分、净胜球、进球数、纪律分、FIFA 排名），这会显著改变小组赛策略。

### 3.7 G 层：爆冷风险层 (Upset Engine) ★ 核心特色

**目标**: 综合评估冷门风险，而非仅预测弱队赢球。

**定义**: 爆冷风险不只是预测弱队赢，而是预测：
- 强队不胜（平局 + 输球）
- 强队小胜
- 低比分
- 弱队先进球
- 弱队 +1.5

**核心公式**:

```
UpsetRisk =
    StrengthGap
  × FavoriteCushion
  × UnderdogUpside
  × TacticalUpsetFit
  × RefereeStyleFit
  × FavoriteRotationRisk
  × LowScoreVolatility
```

| 变量 | 含义 |
|------|------|
| StrengthGap | 强弱差距大 → 爆冷定义更强 |
| FavoriteCushion | 强队平/负代价低 → 爆冷风险上升 |
| UnderdogUpside | 弱队拿分收益大 → 爆冷激励上升 |
| TacticalUpsetFit | 弱队有低位、防反、定位球路径 |
| LowScoreVolatility | 低比分比赛中随机性更大 |

### 3.8 H 层：裁判适配层 (Referee Fit)

**目标**: 量化裁判执法风格与球队风格的互动影响。

**RefereeStyleIndex 构成**:

```
RefereeStyleIndex =
    黄牌/场
  + 红牌/场
  + 点球/场
  + 犯规尺度
  + 补时倾向
  + VAR 介入倾向
```

**交互矩阵**:

| 球队风格 | 严格裁判 | 宽松裁判 |
|----------|----------|----------|
| 高位逼抢 | 红黄牌风险 ↑ | 收益 |
| 技术控球 | 收益 | 被犯规打断风险 ↑ |
| 身体对抗型弱队 | 风险 | 收益 |
| 防反低位 | 中性/收益 | 收益 |
| 定位球强队 | 收益 | 中性 |

**预期效果**:
- 对胜平负增益有限
- 对牌数、点球、比赛节奏、大小球更有效

### 3.9 I 层：东道主/准主场层 (Host Context)

**目标**: 拆解东道主效应的多个维度。

| 指标 | 说明 |
|------|------|
| 是否东道主 | USA / Mexico / Canada |
| 是否在本国比赛 | 三东道主要分开 |
| 是否在熟悉气候区 | 墨西哥高原/高温，北美旅行 |
| 球迷占比 | 墨西哥、美国部分城市影响大 |
| 旅行距离优势 | 相对对手的旅行距离差 |
| 裁判压力潜在影响 | 只能弱权重处理 |

**注意**: 主场优势更多体现在进攻统计上，而非单纯防守或裁判指标。东道主压力也可能是负面变量。

### 3.10 J 层：外部扰动层 (Disruption Risk)

**目标**: 捕捉足协、球队内部的非足球扰动。

| 扰动类型 | 权重 | 说明 |
|----------|------|------|
| 国内政治不稳定，但球队备战正常 | 弱 | 只能作为背景 |
| 足协内乱、奖金纠纷、主帅更换 | 中 | 直接影响备战 |
| 球员拒训、罢训、纪律问题 | 高 | 直接影响比赛 |
| 签证、旅行、后勤问题 | 高 | 直接影响状态 |
| 官方赌球/腐败调查 | 高 | 须有官方或可靠报道 |

**计算公式**:

```
DisruptionRisk =
    FederationDisruption × w1
  + BonusDispute × w2
  + CoachLateChange × w3
  + LockerRoomConflict × w4
  + TravelVisaIssue × w5
  + OfficialInvestigation × w6
```

**注意**: 政治经济变量（GDP、WGI）应进入这一层，而非直接影响进球。且 v1 暂不纳入，v2 再加入。

---

## 4. 核心公式

### 4.1 期望进球 λ 计算

```
λ_A =
    BaseAttack_A
  - BaseDefense_B
  + Form_A
  + Availability_A
  + TacticalFit_A
  + Incentive_A
  + Host_A
  + RefereeFit_A
  + Environment_A
  - Disruption_A

λ_B =
    BaseAttack_B
  - BaseDefense_A
  + Form_B
  + Availability_B
  + TacticalFit_B
  + Incentive_B
  + Host_B
  + RefereeFit_B
  + Environment_B
  - Disruption_B
```

### 4.2 比分概率生成

使用 **Dixon-Coles** 或 **双泊松** 模型生成比分概率矩阵。

**Dixon-Coles 修正**:
- 对 0-0、1-0、0-1、1-1 等低比分进行特殊修正
- 公式: `P(x, y) = τ_{λ,μ}(x, y) × exp(-λ)λ^x/x! × exp(-μ)μ^y/y!`
- 其中 `τ_{λ,μ}(x, y)` 为低比分的修正系数

### 4.3 平局膨胀修正 (Draw Inflation)

世界杯小组赛常见比分：0-0、1-0、1-1、2-0、2-1

**DrawInflation 激活条件**:

```
DrawInflation =
    低比赛节奏
  + 双方可接受平局
  + 强队容错率高
  + 弱队低位防守
  + 裁判吹罚频繁打断节奏
```

### 4.4 爆冷概率

```
P(Upset) = P(B 胜) + P(平) × draw_upset_weight
```

**draw_upset_weight 设定**:

| 强弱差距 | weight | 说明 |
|----------|--------|------|
| 极大 | 0.8 | 平局也算高强度爆冷 |
| 中等 | 0.4 | 平局算部分爆冷 |
| 小 | 0.1 | 平局不算爆冷 |

---

## 5. 强队首战失利反弹指标 ★ 核心特色

### 5.1 变量定义

```
PostOpeningShockResponse =
    FavoriteStrength
  × OpeningResultShock
  × QualificationPenaltyIncrease
  × TacticalCorrectionCapacity
  × SquadDepth
  × CoachAdaptability
  - StructuralFailureRisk
```

### 5.2 变量解释

| 变量 | 含义 |
|------|------|
| FavoriteStrength | 这队是不是真强队（基础实力） |
| OpeningResultShock | 首战结果偏离预期多大 |
| QualificationPenaltyIncrease | 第二场不赢的出线代价 |
| TacticalCorrectionCapacity | 教练是否能调整 |
| SquadDepth | 是否有换人空间 |
| StructuralFailureRisk | 首战是否暴露根本问题 |

### 5.3 分类处理

| 类型 | 特征 | 第二场预测 |
|------|------|-----------|
| 真强队失误型 | 基础实力仍强，首战意外 | 反弹概率高 |
| 伪强队暴露型 | 首战暴露结构问题 | 不一定反弹 |

### 5.4 入模影响

| 调整项 | 幅度 |
|--------|------|
| 强队胜率 | +3% 到 +10% |
| 平局概率 | -1% 到 -4% |
| 弱队胜率 | -1% 到 -5% |
| 强队进球 λ | +0.10 到 +0.35 |
| 弱队进球 λ | +0.00 到 +0.15（强队压上后反击空间变大） |

### 5.5 场景矩阵

| 场景 | 调整方向 |
|------|----------|
| 强队首战爆冷输球，第二场对弱队 | 强队胜率上调，平局概率下调 |
| 强队首战爆冷输球，第二场对同级强队 | 强度上调，胜率不一定大幅上调 |
| 强队首战输球且暴露结构问题 | 不盲目上调 |
| 强队首战平局但场面压制明显 | 小幅上调 |
| 强队首战输球且关键伤病/红牌 | 不上调，甚至下调 |

### 5.6 历史案例

**正例（反弹成功）**:
- 2022 阿根廷：首战 1-2 负于沙特（major_upset），后逐渐提升并最终夺冠

**反例（反弹失败）**:
- 2018 德国：首战 0-1 负墨西哥，最终小组出局
- 2022 德国：首战 1-2 负日本，最终小组出局

---

## 6. 爆冷标签定义

### 6.1 方法 A：赔率定义（推荐）

| 条件 | 标签 |
|------|------|
| 热门方隐含胜率 ≥ 60%，但未胜 | upset |
| 热门方隐含胜率 ≥ 70%，但输球 | major_upset |
| 热门方隐含胜率 ≥ 75%，但未胜 | major_favorite_failed |

### 6.2 方法 B：Elo 定义

| 条件 | 标签 |
|------|------|
| EloDiff ≥ 150，热门不胜 | upset |
| EloDiff ≥ 250，热门输球 | major_upset |

### 6.3 方法 C：综合定义（最终采用）

```
UpsetLabel = f(赔率强弱差, Elo 差, FIFA 排名差, 身价差)
```

综合定义更稳健，不依赖单一数据源。

---

## 7. 评估体系

### 7.1 核心指标

| 指标 | 公式/说明 | 用途 |
|------|----------|------|
| 1X2 Accuracy | 胜平负命中比例 | 基础准确率 |
| Brier Score | `(1/N) Σ(predicted - actual)²` | 概率校准度 |
| Log Loss | `-(1/N) Σ[actual × log(pred) + (1-actual) × log(1-pred)]` | 是否过度自信 |
| Calibration Curve | 预测 70% 的事件是否真的 ~70% 发生 | 概率可靠性 |
| Ranked Probability Score | 考虑排序的胜平负质量 | 排序质量 |
| Exact Score Accuracy | 比分命中率 | 参考价值较低 |
| Top-3 Score Hit Rate | 最可能三个比分是否覆盖真实比分 | 比分覆盖 |
| Upset Recall | TP / (TP + FN) | 爆冷识别能力 |
| Upset Precision | TP / (TP + FP) | 爆冷预测准确性 |

### 7.2 最关注指标

对于本项目目标，最关键的是：
1. **Brier Score** — 概率准不准
2. **Upset Recall** — 爆冷有没有抓到
3. **Upset Precision** — 预测爆冷时是否真的爆冷

---

## 8. 消融实验设计

### 8.1 模型分组

| 模型 | 组成 | 验证目标 |
|------|------|----------|
| Baseline 0 | 博彩赔率 | 最强基线 |
| Baseline 1 | Elo + Poisson | 简单统计基线 |
| Model A | Elo + Poisson + 身价 | 身价增量 |
| Model B | A + 阵容伤病 | 伤病增量 |
| Model C | B + 战术风格 | 战术增量 |
| Model D | C + 小组激励 | **激励增量** |
| Model E | D + 裁判适配 | 裁判增量 |
| Model F | E + 东道主/环境 | 东道主增量 |
| Model G | F + 经济政治外部扰动 | 宏观变量增量 |
| Model H | G + 首战失利反弹 | **反弹增量** |

### 8.2 关键对比

| 对比 | 检验问题 |
|------|----------|
| Model D vs Model C | 小组激励是否有价值？ |
| Model E vs Model D | 裁判风格是否有价值？ |
| Model G vs Model F | 经济政治变量是否有价值？ |
| Model H vs Model G | 首战失利反弹是否有价值？ |

### 8.3 预期增益排序

| 模块 | 预计增益 |
|------|----------|
| 赔率/Elo/身价 | 最大 |
| 阵容伤病 | 高 |
| 小组激励 | 中高，尤其第三轮 |
| 首战失利反弹 | 中，尤其第二轮 |
| 裁判风格 | 中低，但对大小球/牌数有价值 |
| 东道主/环境 | 中 |
| 经济政治 | 低到中，事件化后更有价值 |

---

## 9. 假设检验清单

### 9.1 假设 A：强队容错率高时更容易爆冷

- **验证方式**: 控制 EloDiff、赔率、身价后，FavoriteCushion 是否显著提高 P(热门不胜)
- **预期**: 第三轮显著，第一轮轻微显著，第二轮取决于积分形势

### 9.2 假设 B：政治经济较弱国家更容易成为爆冷方

- **验证方式**: 控制 Elo、赔率、身价后，GDP/WGI 是否仍显著解释 upset
- **预期**: 直接 GDP/WGI 可能不显著；事件化扰动变量可能显著；足球资源变量更显著

### 9.3 假设 C：东道主身份影响结果

- **验证方式**: HostAdvantage 是否提高进球 λ 和胜率
- **预期**: 正向作用，但与球队实力、裁判、旅行距离、气候高度相关

### 9.4 假设 D：裁判风格偏向某类球队

- **验证方式**: RefereeStyleFit 是否提高强队胜率、弱队不败率、黄牌数、点球概率、小球概率
- **预期**: 对胜平负增益有限；对牌数、点球、比赛节奏、大小球更有效

### 9.5 假设 E：强队首战输球后第二场更容易打出实力

- **验证方式**: 小组第二轮样本中，强队首战失利 × 第二场对手强度 × 出线压力是否提高强队胜率或进球 λ
- **预期**: 有用，但必须扣除"首战输球暴露真实实力不足"的情况

---

## 10. MVP 最小可行版本

### 10.1 核心变量（12 个）

| # | 变量 | 层 |
|---|------|-----|
| 1 | EloDiff | A |
| 2 | MarketImpliedProbabilityDiff | A |
| 3 | SquadValueDiff | A |
| 4 | RecentFormDiff | B |
| 5 | GoalDiffRecent | B |
| 6 | InjurySuspensionDiff | C |
| 7 | HostAdvantage | I |
| 8 | RestTravelClimateDiff | E |
| 9 | QualificationPenalty | F |
| 10 | FavoriteCushion | F |
| 11 | PostOpeningShockResponse | F/G |
| 12 | RefereeTeamStyleFit | H |

### 10.2 扩展变量（后续版本）

| # | 变量 |
|---|------|
| 13 | TacticalLowBlockFit |
| 14 | SetPieceMismatch |
| 15 | FederationDisruptionRisk |
| 16 | GDP/WGI macro controls |

---

## 11. 执行路线

### 阶段 1：数据准备
- 整理 2018 小组赛 48 场 + 2022 小组赛 48 场
- 每场一行，按 dataset-spec-v1 字段表填充

### 阶段 2：Baseline 构建
- Model 0：赔率基线
- Model 1：Elo + Poisson

### 阶段 3：WCPM-v1 MVP
- Model 2：Model 1 + 小组激励 + 首战反弹 + 爆冷因子
- 比较 Model 2 是否明显强于 Model 1

### 阶段 4：假设检验
- 重点验证三个核心假设

### 阶段 5：特征扩展
- 消融实验验证每个新模块的增益
- 逐步加入裁判风格、战术、气候、东道主、政治经济变量

---

## 12. 数据防泄漏规则

### 12.1 绝对禁止

- 用整届世界杯结束后的球队表现回推小组赛
- 用赛后身价变化
- 用淘汰赛后的 FIFA 排名
- 用赛后 xG 总结

### 12.2 正确做法

每场比赛只能使用开赛前已知数据：
- 比赛日前 FIFA 排名
- 比赛日前 Elo
- 比赛日前赔率
- 比赛日前伤病
- 比赛日前小组积分形势
- 比赛日前裁判任命
- 比赛日前天气

---

*版本: v1.0 | 日期: 2026-06-19*
