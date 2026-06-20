# 2026 Live Prediction Data

实时预测数据目录。赛前 24h 更新赔率和 Elo。

## 文件

```
data/live/
├── README.md                          # 本文件
├── worldcup_2026_matches.csv          # 待预测比赛（不含赛果）
├── worldcup_2026_results.csv          # 已完赛比赛（含赛果，用于评估）
└── 2026-06-20.txt                     # OCR/手工文本输入示例
```

## CSV 字段

```csv
match_id,team_a,team_b,odds_a_win,odds_draw,odds_b_win,elo_a,elo_b
```

| 字段 | 来源 | 更新频率 |
|------|------|----------|
| `match_id` | 自定义 `WC2026_G_{组}_{队A}v{队B}` | 一次性 |
| `team_a`, `team_b` | FIFA 官方队名 | 一次性 |
| `odds_*_win` | OddsPortal / Bet365 closing odds | **赛前 6h** |
| `elo_*` | eloratings.net | **赛前 24h** |

## 赛前更新流程

```bash
# 1. 更新 CSV 中的 odds 和 elo 字段（手动编辑或脚本拉取）

# 2. 运行预测
python -m wcpm data/live/worldcup_2026_matches.csv \
  -o outputs/predictions_2026.csv \
  --report outputs/report_2026.md

# 3. 生成比分组合优化方案（可选）
python -m wcpm data/live/worldcup_2026_matches.csv \
  -o outputs/predictions_2026.csv \
  --portfolio outputs/portfolio_2026.md \
  --portfolio-max 16

# 4. 查看报告
cat outputs/report_2026.md
```

## 赛后评估流程

已完赛比赛追加到 `worldcup_2026_results.csv`，只录入已核实结果。

```bash
python -m wcpm data/live/worldcup_2026_results.csv --evaluate
python -m wcpm data/live/worldcup_2026_results.csv --audit -o outputs/audit_2026.csv
```

## 注意事项

- **不要提交含真实赔率的数据文件到公开仓库**（避免版权和隐私问题）
- 建议赛前 6h 更新 odds（closing odds 最稳定）
- Elo 评分每天更新，赛前取最新值
- `team_a` 排在前面不影响预测结果（模型对称）
- 赛果回填只使用已完赛且已核实的比分；不要把未开赛或直播中比分写入 results 文件
