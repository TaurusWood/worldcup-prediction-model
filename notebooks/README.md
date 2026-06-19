# Notebooks

Jupyter Notebook 分析文件存放目录。

## 命名规范

```
{序号}_{阶段}_{描述}.ipynb

示例：
- 01_eda_match_data.ipynb
- 02_baseline_models.ipynb
- 03_feature_engineering.ipynb
- 04_ablation_study.ipynb
- 05_upset_analysis.ipynb
```

## 执行顺序

1. 数据探索与清洗
2. Baseline 模型构建
3. 特征工程
4. 模型训练与评估
5. 消融实验
6. 假设检验
7. 结果可视化

## 注意事项

- Notebook 中的结论需同步到 docs/decisions/decision-log.md
- 关键图表导出到 docs/figures/
- 不要在 notebook 中存储敏感数据
