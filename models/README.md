# Models

训练好的模型序列化文件存放目录。

## 目录结构

```
models/
├── baseline/       # Baseline 模型（赔率基线、Elo+Poisson）
├── wcpm-v1/        # WCPM-v1 各消融实验版本
└── README.md
```

## 模型命名规范

```
{model_name}_{version}_{date}.{ext}

示例：
- baseline_odds_v1_20260101.pkl
- wcpm_v1_full_20260101.pkl
- wcpm_v1_ablation_d_20260101.pkl
```

## 注意事项

- 模型文件不提交到 git（见 .gitignore）
- 每个模型需配套保存特征列表和超参数
- 模型元信息记录在 models/model-registry.md 中
