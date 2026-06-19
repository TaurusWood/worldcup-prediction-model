# Source Code

WCPM-v1 模型源代码。

## 目录规划

```
src/
├── data/           # 数据加载与预处理
│   ├── loader.py       # 数据加载器
│   ├── cleaner.py      # 数据清洗
│   └── features.py     # 特征工程
├── models/         # 模型实现
│   ├── base.py         # 基类
│   ├── baseline.py     # Baseline 模型（赔率、Elo+Poisson）
│   ├── wcpm.py         # WCPM-v1 完整模型
│   └── layers/         # 各模型层
│       ├── strength.py     # A. 基础实力层
│       ├── goal_ability.py # B. 进攻防守层
│       ├── availability.py # C. 阵容可用性层
│       ├── tactical.py     # D. 战术匹配层
│       ├── schedule.py     # E. 赛程环境层
│       ├── incentive.py    # F. 小组激励层
│       ├── upset.py        # G. 爆冷风险层
│       ├── referee.py      # H. 裁判适配层
│       ├── host.py         # I. 东道主层
│       └── disruption.py   # J. 外部扰动层
├── evaluation/     # 评估指标
│   ├── metrics.py      # 评估指标实现
│   └── calibration.py  # 校准曲线
├── utils/          # 工具函数
│   ├── elo.py          # Elo 计算
│   └── probability.py  # 概率转换工具
└── README.md
```

## 设计原则

1. **最小可行优先**: 先实现 12 个核心变量，验证有效后再扩展
2. **消融实验驱动**: 每个模块可独立开关，支持消融实验
3. **无数据泄漏**: 所有预测仅使用赛前已知数据
4. **可复现**: 固定随机种子，记录所有超参数
