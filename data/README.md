# Data

数据目录，存放原始数据和处理后的数据文件。

## 目录结构

```
data/
├── README.md
├── raw/                              # 原始数据（不修改）
│   ├── matches/                      # 历史比赛数据
│   │   ├── worldcup_2018.csv
│   │   ├── worldcup_2022.csv
│   │   └── ...
│   ├── rankings/                     # FIFA 排名历史
│   │   └── fifa_rankings.csv
│   ├── elo/                          # Elo 评分历史
│   │   └── elo_ratings.csv
│   ├── market_values/                # 球队/球员身价
│   │   └── transfermarkt_*.csv
│   ├── odds/                         # 博彩赔率
│   │   └── odds_*.csv
│   ├── injuries/                     # 伤病停赛
│   │   └── injuries_*.csv
│   ├── referees/                     # 裁判数据
│   │   └── referee_stats.csv
│   ├── macro/                        # 宏观经济/治理数据
│   │   ├── worldbank_gdp.csv
│   │   └── wgi_indicators.csv
│   └── climate/                      # 气候数据
│       └── matchday_weather.csv
├── processed/                        # 处理后数据
│   ├── wc_matches_v1_2018_group.parquet
│   ├── wc_matches_v1_2022_group.parquet
│   └── wc_matches_v1_all.parquet
└── external/                         # 外部参考数据
    └── host_cities.csv               # 主办城市坐标
```

## 数据获取指南

### 历史比赛数据

**来源**: Kaggle - International Football Results (1872-2024)
**下载**: https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017
**说明**: 包含国家队历史赛果，可筛选世界杯比赛。

### FIFA 排名

**来源**: FIFA 官方
**下载**: https://www.fifa.com/en/fifa-world-ranking
**说明**: 2018 年后采用 SUM 模型，本质是赛后增减积分。

### Elo 评分

**来源**: World Football Elo Ratings
**URL**: https://www.eloratings.net/
**说明**: 提供国家队历史 Elo 评分数据。

### 博彩赔率

**来源**: OddsPortal / Football-Data.co.uk
**URL**: https://www.football-data.co.uk/
**说明**: 需要历史 closing odds（赛前最终赔率）。

### 球队身价

**来源**: Transfermarkt
**URL**: https://www.transfermarkt.com/
**说明**: 球队总身价 + 球员个人身价，注意使用赛前最近更新值。

### 伤病停赛

**来源**: Transfermarkt / FotMob / SofaScore
**说明**: 需要记录赛前伤病和停赛状态，而非赛后总结。

### 裁判数据

**来源**: StatBunker / WorldReferee
**URL**: https://www.statbunker.com/ / https://worldreferee.com/
**说明**: 世界杯裁判黄牌、红牌、点球场均数据，以及大赛执法经验。

### 经济与治理数据

**来源**: World Bank / WGI
**URL**: https://data.worldbank.org/ / https://www.govindicators.org/
**说明**: GDP per capita、Political Stability、Government Effectiveness、Rule of Law、Control of Corruption。

### 气候数据

**来源**: NOAA / Meteostat
**说明**: 比赛日天气预报，主办城市历史气候数据。

### xG 数据

**来源**: StatsBomb / Opta / FBref
**URL**: https://fbref.com/ / https://statsbomb.com/
**说明**: 期望进球数据，视可得性使用。FBref 有免费世界杯 xG 数据。

## 数据使用规范

1. **原始数据不可修改**: raw/ 中的文件保持原始状态
2. **处理脚本记录**: 每次数据清洗/转换需有对应脚本或 notebook
3. **版本标记**: 处理后的数据文件包含生成日期
4. **字段名一致**: 处理后数据字段名与 dataset-spec-v1.md 一致
5. **不提交大文件**: 数据文件不提交到 git（见 .gitignore）

## v1 数据需求优先级

| 优先级 | 数据 | 状态 |
|--------|------|------|
| P0 | 2018/2022 赛果 | 待获取 |
| P0 | Elo 评分 | 待获取 |
| P0 | 博彩赔率 | 待获取 |
| P0 | 球队身价 | 待获取 |
| P1 | FIFA 排名 | 待获取 |
| P1 | 伤病停赛 | 待获取 |
| P1 | 裁判数据 | 待获取 |
| P2 | xG 数据 | 待获取 |
| P2 | 气候数据 | 待获取 |
| P3 | 经济/治理数据 | v2 使用 |
