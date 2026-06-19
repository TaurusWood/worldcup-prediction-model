# Outputs

预测输出目录。**输出文件不提交到 Git**（见 .gitignore）。

## 文件说明

| 文件 | 格式 | 生成方式 |
|------|------|----------|
| `predictions_2026.csv` | CSV | `python -m wcpm data/live/...csv` |
| `report_2026.md` | Markdown | `python -m wcpm ... --report outputs/report_2026.md` |

## 典型工作流

```bash
# 每轮比赛前更新 data/live/worldcup_2026_matches.csv 中的 odds 和 elo

# 生成预测
python -m wcpm data/live/worldcup_2026_matches.csv \
  -o outputs/predictions_2026.csv \
  --report outputs/report_2026.md

# 查看报告
cat outputs/report_2026.md
```

## CSV 输出列

```
match_id, team_a, team_b, p_a_win, p_draw, p_b_win, upset_risk,
top_score_1, top_score_2, top_score_3
```

## 赛后评估

赛后填充 `actual_goals_a/b` 和 `actual_result` 列后：

```bash
python -m wcpm outputs/predictions_2026_with_results.csv --evaluate
```

## 注意事项

- `outputs/` 中的文件不提交到版本控制
- 如需归档，复制到 `data/archive/`
- Markdown 报告适合直接贴到笔记或分享
