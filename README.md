# Apple Health Stress

基于 Apple Watch HRV（心率变异性）数据计算每日压力评分的命令行工具。支持生成交互式 ECharts 仪表板，可视化压力趋势、心率变化和昼夜节律。

## 快速开始

```bash
# 计算今天的压力评分
python main.py

# 计算指定日期的压力评分
python main.py --date 2026-07-01

# 生成可视化仪表板（打开 output/dashboard.html 查看）
python main.py --dashboard

# 使用自定义 XML 文件路径
python main.py --xml /path/to/export.xml
```

**零外部依赖** — 仅需 Python 3.11+ 标准库。仪表板通过 CDN 加载 ECharts 5.5。

## 数据准备

1. 在 iPhone 上打开「健康」App → 右上角头像 → 底部「导出所有健康数据」
2. 将导出的 `export.zip` 解压，得到 `export.xml`
3. 将 `export.xml` 放入 `data/` 目录（或通过 `--xml` 指定路径）

## 输出说明

### 单日模式

```json
{
  "hrv": 45.2,
  "baseline_mean": 52.1,
  "baseline_std": 12.3,
  "z_score": -0.56,
  "stress": 68.3,
  "date": "2026-07-01",
  "baseline_n_days": 30,
  "daily_readings": 8
}
```

压力等级划分：

| 分数     | 等级   |
| ------ | ---- |
| 0–29   | 低压力  |
| 30–49  | 较低压力 |
| 50–64  | 中等压力 |
| 65–79  | 较高压力 |
| 80–100 | 高压力  |

### 仪表板模式 (`--dashboard`)

在 `output/` 目录生成以下文件：

- `dashboard.html` — 可视化仪表板（用浏览器打开即可）
- `dashboard_data.json` — JSON 格式数据
- `dashboard_data.js` — JS 格式数据

仪表板包含：压力趋势图、单日压力变化、昼夜节律分布、心率趋势、静息心率变化等。

## 算法原理

### 1. 数据清洗

- 过滤生理范围外（< 5ms 或 > 300ms）的 HRV 记录
- 按 (日期, HRV 值) 去重

### 2. 每日聚合

每天取所 measure 的 HRV 中位数（而非均值），减少极端读数的干扰。

### 3. 个体基线

取目标日期前 30 天的每日 HRV 中位数，计算均值和标准差作为个体基线。要求至少 3 天数据。

### 4. 压力评分

```
Z 评分 = (当日 HRV - 基线均值) / 基线标准差
压力评分 = 100 / (1 + e^(1.2 × Z))
```

- HRV 低于基线（负 Z 评分）→ 压力评分升高
- `k = 1.2` 控制 sigmoid 陡峭度：Z ∈ [-3, 3] 大约映射到压力 [97, 8]

使用 30 天滚动窗口意味着评分反映的是相对于近期水平的短期偏差，而非与人群平均值的比较。

## 项目结构

```
├── main.py               # CLI 入口
├── hrv/                  # 核心分析包
│   ├── parser.py         # 流式 XML 解析（iterparse）
│   ├── cleaner.py        # 数据清洗
│   ├── aggregator.py     # 每日聚合
│   ├── baseline.py       # 30 天滚动基线
│   ├── stress.py         # Z 评分 → 压力评分
│   ├── hr_processor.py   # 心率处理
│   └── analysis.py       # 仪表板数据生成
├── static/
│   └── dashboard.html    # 仪表板 HTML 模板
├── data/                 # 放 export.xml
└── output/               # 生成输出文件
```
