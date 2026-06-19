# World Cup Prediction Dataset Spec v1

数据集字段规范。定义每场比赛需要哪些字段、每个字段的数据来源、计算公式和注意事项。

---

## 1. 数据表总览

### 1.1 表名

`wc_matches_v1`

### 1.2 样本范围

- **v1**: 2018 + 2022 世界杯小组赛
- **场次**: 48 + 48 = 96 场
- **一场一行**

### 1.3 防泄漏原则

每场比赛的所有字段必须使用 **开赛前已知数据**。禁止使用赛后数据反推。

---

## 2. 字段定义

### 2.1 基础标识字段

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| `match_id` | string | 唯一比赛标识 | `WC2018_G_A_SAUvsEGY` |
| `year` | int | 世界杯年份 | `2018`, `2022` |
| `stage` | string | 赛事阶段 | `group` |
| `group` | string | 小组 | `A`, `B`, ..., `H` |
| `matchday_in_group` | int | 小组赛第几轮 | `1`, `2`, `3` |
| `date` | date | 比赛日期 | `2018-06-14` |
| `team_a` | string | 球队 A（主队/热门方） | `Argentina` |
| `team_b` | string | 球队 B（客队/冷门方） | `Saudi Arabia` |
| `team_a_is_favorite` | bool | A 是否为赛前热门 | `true` |
| `neutral_venue` | bool | 是否为中立场地 | `true`（世界杯均为 true） |

### 2.2 Elo / 排名字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `elo_a` | float | 球队 A 赛前 Elo 评分 | eloratings.net |
| `elo_b` | float | 球队 B 赛前 Elo 评分 | eloratings.net |
| `elo_diff` | float | Elo 差 (A - B) | 计算 |
| `fifa_rank_a` | int | 球队 A 赛前 FIFA 排名 | FIFA 官方 |
| `fifa_rank_b` | int | 球队 B 赛前 FIFA 排名 | FIFA 官方 |
| `fifa_rank_diff` | int | FIFA 排名差 (B - A) | 计算 |

**注意事项**:
- 使用比赛日前最近一次发布的排名
- FIFA 排名 2018 年后采用 SUM 模型

### 2.3 身价字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `market_value_a` | float | 球队 A 总身价（欧元） | Transfermarkt |
| `market_value_b` | float | 球队 B 总身价（欧元） | Transfermarkt |
| `market_value_diff` | float | 身价差 (A - B) | 计算 |
| `starting_xi_value_a` | float | 球队 A 首发身价 | Transfermarkt |
| `starting_xi_value_b` | float | 球队 B 首发身价 | Transfermarkt |
| `starting_xi_value_diff` | float | 首发身价差 | 计算 |

**注意事项**:
- 总身价使用赛前最近一次 Transfermarkt 更新
- 首发身价仅在首发名单公布后可填，未公布时为 NULL

### 2.4 博彩赔率字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `odds_a_win` | float | A 胜赔率（closing odds） | OddsPortal 等 |
| `odds_draw` | float | 平局赔率 | OddsPortal 等 |
| `odds_b_win` | float | B 胜赔率 | OddsPortal 等 |
| `market_implied_a` | float | 去 overround 后的 A 胜隐含概率 | 计算 |
| `market_implied_draw` | float | 去 overround 后的平局隐含概率 | 计算 |
| `market_implied_b` | float | 去 overround 后的 B 胜隐含概率 | 计算 |

**overround 校正公式**:

```
overround = (1/odds_a_win) + (1/odds_draw) + (1/odds_b_win) - 1

market_implied_a = (1/odds_a_win) / (1 + overround)
market_implied_draw = (1/odds_draw) / (1 + overround)
market_implied_b = (1/odds_b_win) / (1 + overround)
```

### 2.5 近期状态字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `recent_form_a` | float | 球队 A 近 20 场战绩分（胜=3, 平=1, 负=0） | 计算 |
| `recent_form_b` | float | 球队 B 近 20 场战绩分 | 计算 |
| `recent_goal_diff_a` | float | 球队 A 近 20 场进球差 | 计算 |
| `recent_goal_diff_b` | float | 球队 B 近 20 场进球差 | 计算 |

**计算公式**:

```
recent_form = (胜场数 × 3 + 平场数 × 1) / (总场数 × 3)
recent_goal_diff = (总进球 - 总失球) / 总场数
```

**注意事项**:
- 建议对近期比赛加权（最近 5 场权重更高）
- 需对手强度调整（对强队的进球/失球应调整）

### 2.6 xG 字段（有数据时使用）

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `xg_for_a` | float | 球队 A 近 N 场场均 xG | StatsBomb / Opta / FBref |
| `xg_for_b` | float | 球队 B 近 N 场场均 xG | 同上 |
| `xg_against_a` | float | 球队 A 近 N 场场均 xGA | 同上 |
| `xg_against_b` | float | 球队 B 近 N 场场均 xGA | 同上 |

**注意**: v1 中 xG 数据可能不完整，为可选字段（nullable）。

### 2.7 阵容可用性字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `injury_score_a` | float | 球队 A 伤病影响分（0=全员健康, 1=核心全伤） | Transfermarkt / FotMob |
| `injury_score_b` | float | 球队 B 伤病影响分 | 同上 |
| `suspension_score_a` | float | 球队 A 停赛影响分 | 红黄牌累计 |
| `suspension_score_b` | float | 球队 B 停赛影响分 | 红黄牌累计 |

**injury_score 计算**:

```
injury_score = Σ(player_weight × injury_severity) / Σ(player_weight)

位置权重:
- 门将: 1.0
- 中卫: 0.9
- 后腰: 0.85
- 中锋: 0.8
- 边后卫: 0.6
- 边锋: 0.55
- 其他: 0.4

伤病严重度:
- 赛季报销: 1.0
- 长期伤缺 (>1月): 0.8
- 短期伤缺 (1-4周): 0.5
- 轻伤/出战成疑: 0.2
- 健康: 0.0
```

### 2.8 赛程环境字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `rest_days_a` | int | 球队 A 距上场比赛天数 | 计算 |
| `rest_days_b` | int | 球队 B 距上场比赛天数 | 计算 |
| `travel_distance_a` | float | 球队 A 赛前旅行距离（km） | 主办城市坐标 |
| `travel_distance_b` | float | 球队 B 赛前旅行距离（km） | 同上 |
| `climate_fit_a` | float | 球队 A 对比赛地气候适应度（0-1） | NOAA / Meteostat |
| `climate_fit_b` | float | 球队 B 对比赛地气候适应度（0-1） | 同上 |

### 2.9 东道主字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `host_advantage_a` | float | 球队 A 东道主优势分（0-1） |
| `host_advantage_b` | float | 球队 B 东道主优势分（0-1） |
| `is_host_nation_a` | bool | A 是否在比赛国是东道主 |
| `is_host_nation_b` | bool | B 是否在比赛国是东道主 |
| `fan_support_ratio_a` | float | 球队 A 预估球迷占比（0-1） |
| `fan_support_ratio_b` | float | 球队 B 预估球迷占比（0-1） |

**host_advantage 构成**:

```
host_advantage =
    0.35 × is_host_nation          # 是否在本国比赛
  + 0.20 × climate_familiarity     # 气候熟悉度
  + 0.25 × fan_support_ratio       # 球迷支持
  + 0.10 × travel_advantage        # 旅行优势
  + 0.10 × regional_proximity      # 地理接近度
```

### 2.10 裁判适配字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `referee_yellow_per_game` | float | 裁判场均黄牌 | StatBunker |
| `referee_red_per_game` | float | 裁判场均红牌 | StatBunker |
| `referee_penalty_per_game` | float | 裁判场均点球 | StatBunker |
| `referee_strictness` | float | 裁判严格度指数（0-1） | 计算 |
| `referee_style_fit_a` | float | 裁判风格对 A 的适配度 | 计算 |
| `referee_style_fit_b` | float | 裁判风格对 B 的适配度 | 计算 |

**referee_strictness 计算**:

```
referee_strictness = normalize(
    0.35 × yellow_per_game_norm
  + 0.25 × red_per_game_norm
  + 0.15 × penalty_per_game_norm
  + 0.15 × var_intervention_norm
  + 0.10 × foul_per_game_norm
)
```

### 2.11 小组激励字段 ★

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `group_points_a_before` | int | 球队 A 赛前小组积分 |
| `group_points_b_before` | int | 球队 B 赛前小组积分 |
| `qualification_prob_a_before` | float | 球队 A 赛前出线概率（0-1） |
| `qualification_prob_b_before` | float | 球队 B 赛前出线概率（0-1） |
| `qualification_penalty_a` | float | 球队 A 不赢的出线代价 |
| `qualification_penalty_b` | float | 球队 B 不赢的出线代价 |
| `favorite_cushion` | float | 强队容错率（0-1） |
| `underdog_upside` | float | 弱队拿分收益 |
| `mutual_draw_incentive` | float | 双方平局激励度（0-1） |
| `already_qualified_a` | bool | A 是否已确定出线 |
| `already_qualified_b` | bool | B 是否已确定出线 |
| `already_eliminated_a` | bool | A 是否已确定出局 |
| `already_eliminated_b` | bool | B 是否已确定出局 |

**核心计算公式**:

```
qualification_penalty =
    P(出线 | 赢)
  - P(出线 | 平/负)

favorite_cushion = 1 - qualification_penalty

underdog_upside = P(出线 | 拿分) - P(出线 | 不拿分)

mutual_draw_incentive =
    P(A出线 | 平) × P(B出线 | 平)
  × (1 - |P(A出线|平) - P(B出线|平)|)
```

**matchday 特殊逻辑**:

| 轮次 | 特点 |
|------|------|
| Matchday 1 | qualification_penalty 基于预期，无实际积分 |
| Matchday 2 | qualification_penalty 基于实际积分 + 剩余赛程 |
| Matchday 3 | qualification_penalty 最高，已知所有条件 |

### 2.12 首战反弹字段 ★

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `lost_opening_match_a` | bool | A 是否首战失利 |
| `lost_opening_match_b` | bool | B 是否首战失利 |
| `opening_result_shock_a` | float | A 首战结果偏离预期程度 |
| `opening_result_shock_b` | float | B 首战结果偏离预期程度 |
| `post_opening_shock_response_a` | float | A 的首战反弹强度 |
| `post_opening_shock_response_b` | float | B 的首战反弹强度 |
| `structural_failure_risk_a` | float | A 是否存在结构性问题 |
| `structural_failure_risk_b` | float | B 是否存在结构性问题 |

**适用范围**: 仅在 matchday=2 时激活，matchday=1 和 matchday=3 时为 0。

**计算公式**:

```
opening_result_shock =
    |实际结果 - 预期结果|
  × match_importance_weight

post_opening_shock_response =
    favorite_strength
  × opening_result_shock
  × qualification_penalty_increase
  × tactical_correction_capacity
  × squad_depth
  × coach_adaptability
  - structural_failure_risk
```

### 2.13 外部扰动字段

| 字段名 | 类型 | 说明 | 数据来源 |
|--------|------|------|----------|
| `federation_disruption_a` | float | 球队 A 足协/球队内部扰动（0-1） | 新闻报道 |
| `federation_disruption_b` | float | 球队 B 足协/球队内部扰动（0-1） | 新闻报道 |
| `gdp_per_capita_a` | float | 球队 A 所在国人均 GDP | World Bank |
| `gdp_per_capita_b` | float | 球队 B 所在国人均 GDP | World Bank |
| `political_stability_a` | float | 球队 A 所在国政治稳定指数 | World Bank WGI |
| `political_stability_b` | float | 球队 B 所在国政治稳定指数 | World Bank WGI |

**注意**: GDP/WGI 变量 v1 暂不纳入模型，仅为第二版预留字段。

### 2.14 实际结果字段（标签）

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `actual_goals_a` | int | 球队 A 实际进球 |
| `actual_goals_b` | int | 球队 B 实际进球 |
| `actual_result` | string | 实际结果：`a_win`, `draw`, `b_win` |
| `upset_label` | string | 爆冷标签 |

### 2.15 爆冷标签定义

| 标签值 | 条件 |
|--------|------|
| `major_upset` | 热门方隐含胜率 ≥ 70%，但输球 |
| `upset` | 热门方隐含胜率 ≥ 60%，但未胜（平或负） |
| `near_upset` | 热门方隐含胜率 ≥ 60%，最终小胜（净胜 1 球） |
| `expected` | 热门方隐含胜率 ≥ 60% 且赢球（净胜 ≥ 2），或隐含胜率 < 60% |
| `draw_not_upset` | 热门方隐含胜率 < 60%，比赛平局 |

**upset_label 取值**: `major_upset`, `upset`, `near_upset`, `expected`, `draw_not_upset`

---

## 3. 数据来源清单

| 数据类别 | 来源 | URL / 说明 |
|----------|------|-----------|
| 历史赛果 | Kaggle International Football Results | kaggle.com |
| FIFA 排名 | FIFA 官方 | fifa.com |
| Elo 评分 | World Football Elo Ratings | eloratings.net |
| 博彩赔率 | OddsPortal / Football-Data.co.uk | 需历史 closing odds |
| 球队身价 | Transfermarkt | transfermarkt.com |
| 伤病停赛 | Transfermarkt / FotMob / SofaScore | 需赛前状态 |
| 裁判数据 | StatBunker / WorldReferee | 世界杯裁判执法记录 |
| 经济数据 | World Bank | data.worldbank.org |
| 治理指标 | World Bank WGI | govindicators.org |
| 气候数据 | NOAA / Meteostat | 比赛日天气 |
| 主办城市 | FIFA 官方 | 2026 年 16 个城市坐标 |
| xG 数据 | StatsBomb / Opta / FBref | 视可得性 |

---

## 4. 数据质量规则

### 4.1 必填字段（v1）

以下字段每行必须填充：

- match_id, year, group, matchday_in_group
- team_a, team_b, team_a_is_favorite
- elo_a, elo_b, elo_diff
- market_implied_a, market_implied_draw, market_implied_b
- group_points_a_before, group_points_b_before
- actual_goals_a, actual_goals_b, actual_result, upset_label

### 4.2 可选字段（v1）

以下字段允许 NULL：

- xg_for_a, xg_for_b, xg_against_a, xg_against_b（数据可得性问题）
- starting_xi_value_a, starting_xi_value_b（首发公布前不可知）
- referee_style_fit_a, referee_style_fit_b（裁判宣布时间不定）
- gdp_per_capita_*, political_stability_*（v2 才使用）

### 4.3 数据校验规则

1. `elo_diff` = `elo_a` - `elo_b`（必须一致）
2. `market_implied_a + market_implied_draw + market_implied_b` ≈ 1.0（误差 < 0.001）
3. `actual_goals_a >= 0` 且 `actual_goals_b >= 0`
4. `group_points_before` ≤ 当前轮次最大可能积分
5. matchday=1 时，`group_points_*_before` 均为 0
6. matchday=1 时，`lost_opening_match_*` 均为 false

---

## 5. 文件格式

### 5.1 推荐格式

- **首选**: Parquet（压缩好，读写快，保留类型）
- **备选**: CSV（通用性强）
- **不推荐**: JSON（字段多时冗余大）

### 5.2 命名规范

```
wc_matches_v1_{year}_{stage}.parquet

示例:
- wc_matches_v1_2018_group.parquet
- wc_matches_v1_2022_group.parquet
- wc_matches_v1_all.parquet (合并后)
```

---

## 6. 回测数据拆分配置

### 6.1 时间划分（必须按时间，不可随机）

```
训练集: 2018 小组赛 (48 场)
测试集: 2022 小组赛 (48 场)
```

### 6.2 扩展后划分

```
训练集: 2010 + 2014 + 2018 小组赛 (144 场)
测试集: 2022 小组赛 (48 场)
```

**注意**: 绝对禁止随机打乱后划分，因为足球数据有时间结构。

---

*版本: v1.0 | 日期: 2026-06-19*
