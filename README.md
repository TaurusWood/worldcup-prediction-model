# World Cup Match Prediction Model v1 (WCPM-v1)

世界杯足球比赛预测模型。目标不是只猜比分，而是输出胜平负概率、最可能比分、爆冷概率及冷门风险解释。

## 项目目标

构建一个多层结构的世界杯比赛预测模型，核心输出：

| 输出 | 说明 |
|------|------|
| **胜平负概率** | P(主胜)、P(平)、P(客胜) |
| **最可能比分 Top 3** | 从期望进球分布派生 |
| **爆冷概率** | 热门不胜、冷门风险等级 |
| **大小球概率** | 总进球数分布 |
| **双方进球概率** | BTTS 概率 |
| **模型置信度** | 预测可信度评分 |

## 模型特色

区别于纯统计模型，WCPM-v1 的三大特色引擎：

1. **Incentive Engine（小组激励引擎）**: 出线容错率、争第一动机、第三名晋级概率、默契平局风险
2. **Upset Engine（爆冷风险引擎）**: 强弱差距 × 弱队战术路径 × 强队动机不足
3. **Response Engine（反弹/崩盘引擎）**: 强队首战失利后的反弹或崩盘分流

## 模型层次结构

```
WCPM-v1
├── A. 基础实力层 Base Strength           (30%)
├── B. 进攻防守层 Goal Ability            (18%)
├── C. 阵容可用性层 Availability          (10%)
├── D. 战术匹配层 Tactical Matchup        (12%)
├── E. 赛程环境层 Schedule & Environment   (8%)
├── F. 小组激励层 Incentive Engine        (12%)
├── G. 爆冷风险层 Upset Engine             (8%)
├── H. 裁判适配层 Referee Fit              (5%)
├── I. 东道主/准主场层 Host Context        (4%)
├── J. 外部扰动层 Disruption Risk          (3%)
└── K. 比分生成层 Score Distribution
```

## 技术路线

### 第一阶段：MVP 回测

- 样本：2018 + 2022 世界杯小组赛（96 场）
- 核心变量：12 个
- Baseline：赔率模型、Elo+Poisson
- 目标：验证 WCPM-v1 是否显著优于基线

### 第二阶段：特征扩展

- 样本扩展到 2010-2022
- 加入裁判风格、球队战术、气候旅行等变量
- 消融实验验证每个模块增益

### 第三阶段：2026 适配

- 适配 48 队新赛制
- 小组第三晋级规则
- 三东道主（美/加/墨）主场效应

## 快速开始

```bash
# 安装
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"

# 运行测试
python -m pytest tests -v

# 最简用法：文本格式（OCR 友好，Elo 自动匹配）
python -m wcpm data/sample/sample_matches.txt --text --report report.md

# 预测（默认 market-elo：odds 概率 + Elo 比分 Top 3）
python -m wcpm data/sample/sample_matches.csv -o predictions.csv

# 预测 + 人类可读报告
python -m wcpm data/live/worldcup_2026_matches.csv -o outputs/predictions_2026.csv --report outputs/report_2026.md

# 预测 + 分层比分组合优化方案（按组合概率排序，默认输出 Top 16）
python -m wcpm data/live/2026-06-20.txt --text -o outputs/predictions.csv --portfolio outputs/portfolio.md

# 控制优化组合数量
python -m wcpm data/live/2026-06-20.txt --text --portfolio --portfolio-max 8

# 预测（其他模型）
python -m wcpm data/sample/sample_matches.csv -o predictions.csv --model odds         # 仅有概率
python -m wcpm data/sample/sample_matches.csv -o predictions.csv --model elo-poisson  # 纯 Elo

# 模型评估对比（需含实际赛果的 CSV）
python -m wcpm data/sample/sample_labeled.csv --evaluate
python -m wcpm data/live/worldcup_2026_results.csv --evaluate

# 冷门误判审计（逐场对比 + 聚合统计）
python -m wcpm data/sample/worldcup_2022_group.csv --audit -o audit.csv
```

### 输入 CSV 格式

```csv
match_id,team_a,team_b,odds_a_win,odds_draw,odds_b_win,elo_a,elo_b
```

### 输出 CSV 格式

```csv
match_id,team_a,team_b,p_a_win,p_draw,p_b_win,upset_risk,top_score_1,top_score_2,top_score_3
```

## 项目结构

```
worldcup-prediction-model/
├── README.md
├── pyproject.toml
├── docs/
│   ├── decisions/
│   │   └── decision-log.md
│   └── specs/
│       ├── wcpm-v1-spec.md
│       └── dataset-spec-v1.md
├── data/
│   ├── live/
│   │   ├── README.md                     # 赛前更新流程
│   │   ├── worldcup_2026_matches.csv     # 2026 待预测比赛
│   │   └── worldcup_2026_results.csv     # 2026 已完赛评估集
│   ├── sample/
│   │   ├── sample_matches.csv
│   │   ├── sample_labeled.csv
│   │   └── worldcup_2022_group.csv       # 48 场评估基线
│   ├── raw/
│   └── processed/
├── src/wcpm/
│   ├── __init__.py
│   ├── __main__.py                     # CLI 入口
│   ├── report.py                       # Markdown 预测报告生成
│   ├── portfolio.py                    # 分层比分组合优化器
│   ├── data/
│   │   ├── schema.py                   # MatchRecord + 字段校验
│   │   └── io.py                       # CSV 读写
│   ├── models/
│   │   ├── baseline_odds.py            # Baseline 0: 赔率隐含概率
│   │   ├── elo_poisson.py             # Baseline 1: Elo + Poisson 比分分布
│   │   ├── hybrid.py                  # [实验] Hybrid odds/elo 混合
│   │   └── market_elo_score.py        # Production v0: odds 概率 + Elo 比分
│   └── evaluation/
│       ├── metrics.py                  # Brier / Accuracy / Upset 指标
│       ├── evaluate.py                # 模型评估 + 对比管线
│       ├── audit.py                   # 冷门误判逐场审计
│       └── calibration.py            # Alpha sweep 混合校准
├── tests/
│   ├── conftest.py
│   ├── test_schema.py
│   ├── test_baseline_odds.py
│   ├── test_elo_poisson.py
│   ├── test_market_elo_score.py
│   ├── test_evaluate.py
│   ├── test_audit.py
│   ├── test_calibration.py
│   ├── test_hybrid.py
│   ├── test_cli.py
│   ├── test_data_leakage.py
│   └── test_metrics.py
├── outputs/
│   └── README.md                       # 输出目录说明
└── .gitignore
```

## 核心评估指标

| 指标 | 用途 |
|------|------|
| Brier Score | 概率校准度 |
| Log Loss | 是否过度自信 |
| 1X2 Accuracy | 胜平负命中率 |
| Upset Recall | 爆冷识别能力 |
| Upset Precision | 预测爆冷时是否真的爆冷 |
| Top-3 Score Hit Rate | 前三比分覆盖真实比分比例 |
| Ranked Probability Score | 胜平负排序质量 |

## 数据源

| 数据 | 来源 |
|------|------|
| 历史赛果 | Kaggle / football-data / FIFA / worldfootball.net |
| FIFA 排名 | FIFA 官方 |
| Elo 评分 | eloratings.net 或自建 |
| 博彩赔率 | OddsPortal 等 |
| 球队身价 | Transfermarkt |
| 伤病停赛 | Transfermarkt / FotMob / SofaScore |
| 裁判数据 | StatBunker / 世界杯数据 |
| GDP / 治理指标 | World Bank / WGI |
| 气候 | NOAA / Meteostat |
| xG | StatsBomb / Opta / FBref |

## 关键原则

1. **无数据泄漏**: 每场比赛仅使用赛前已知数据
2. **证据驱动**: 所有变量必须通过消融实验验证增量价值
3. **KISS**: 先从 12 个核心变量开始，逐步扩展
4. **可复现**: 固定随机种子，记录所有参数
