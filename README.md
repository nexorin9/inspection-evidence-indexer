# Inspection-Evidence-Indexer（飞检证据链一键生成器）

## 项目简介

读取院内各系统台账（医嘱、计费、护理记录、检验报告），按飞检清单条目自动索引已有材料，标记缺失项，输出「材料索引 + 缺口清单」。

强协同/会签场景，输出供医保办/医务处提前整改。

**核心路径**：规则引擎，无 LLM 主路径

**技术栈**：Python CLI + YAML 配置

## 功能特性

- 支持 YAML 和 Excel 格式的飞检清单解析
- 支持 HIS 医嘱、计费、护理记录、LIS 检验报告等多类型台账加载
- 证据链自动索引：按患者 ID、时间窗口、字段名多维度匹配
- 缺口检测：自动识别缺失材料，计算缺口等级（完全缺失/部分缺失/可疑）
- 报告生成：支持 CLI 彩色表格和 Excel 导出
- 多厂商支持：LIS 支持瑞美、东软、杏和等主流厂商字段映射

## 系统要求

- Python 3.8+
- Windows / Linux / macOS

## 安装方法

### 方式一：从源码安装

```bash
# 克隆仓库
git clone <repo-url>
cd inspection-evidence-indexer

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate  # Windows PowerShell
# 或
.\venv\Scripts\activate.bat  # Windows CMD

# 安装依赖
pip install -r requirements.txt

# 验证安装
python -m src.cli --version
```

### 方式二：使用 pip 安装（开发模式）

```bash
# 克隆仓库
git clone <repo-url>
cd inspection-evidence-indexer

# 创建并激活虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac

# 以开发模式安装
pip install -e .

# 验证安装
inspection-indexer --version
```

## 快速开始

### 1. 查看帮助信息

```bash
python -m src.cli --help
```

### 2. 查看支持的格式和台账类型

```bash
python -m src.cli info
```

输出示例：
```
飞检证据链索引器 v1.0.0

支持的飞检清单格式:
  YAML: .yaml, .yml
  Excel: .xlsx, .xls

支持的台账类型:
  his_orders: HIS 医嘱台账
  billing: 计费台账
  nursing: 护理记录台账
  lis: LIS 检验报告台账

台账文件命名约定:
  <台账类型>.csv 或 <台账类型>.xlsx
  例如: his_orders.csv, billing.xlsx, nursing.csv, lis.xlsx
```

### 3. 生成示例文件

```bash
python -m src.cli example -o ./examples
```

### 4. 运行示例

```bash
# 使用示例数据运行
python -m src.cli run -i data/sample_inspection_list.yaml -l data/
```

## 使用示例

### 基本用法

```bash
# 使用 YAML 格式飞检清单（推荐）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/

# 使用 Excel 格式飞检清单
python -m src.cli run -i data/inspection_list.xlsx -l data/

# 只输出控制台表格（适合快速查看）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --format cli

# 只输出 Excel 报告（适合存档和分享）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --format excel -o output/report.xlsx
```

### 使用配置文件

```bash
# 使用配置文件运行（适合复杂配置）
python -m src.cli run -c config/default_config.yaml
```

配置文件示例（`config.yaml`）：

```yaml
# 飞检清单文件路径
inspection_list: ./data/inspection_list.yaml

# 台账数据配置
ledgers:
  - type: his_orders
    path: ./data/his_orders.csv
  - type: billing
    path: ./data/billing.csv
  - type: nursing
    path: ./data/nursing.csv
  - type: lis
    path: ./data/lis.csv

# 时间窗口配置（小时）
time_window:
  before: 24
  after: 24

# 输出配置
output:
  format: both
  path: ./report.xlsx
```

### 高级用法

```bash
# 显示详细日志（调试用）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --verbose

# 只加载特定台账类型（加快处理速度）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --ledger-types his_orders,billing

# 自定义时间窗口（扩大匹配范围）
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --time-window-before 48 --time-window-after 12

# 验证飞检清单格式（检查文件是否正确）
python -m src.cli validate -i data/sample_inspection_list.yaml
```

### 台账文件命名约定

台账文件应按以下规则命名，放置在台账目录中：

| 台账类型 | 文件名 | 说明 | 必需字段 |
|----------|--------|------|----------|
| HIS 医嘱 | `his_orders.csv` 或 `his_orders.xlsx` | 医嘱执行记录 | 患者ID、医嘱时间、医嘱内容 |
| 计费 | `billing.csv` 或 `billing.xlsx` | 住院/门诊费用记录 | 患者ID、计费时间、项目名称、金额 |
| 护理 | `nursing.csv` 或 `nursing.xlsx` | 护理记录、体温单等 | 患者ID、记录时间、记录类型 |
| LIS | `lis.csv` 或 `lis.xlsx` | 检验报告 | 患者ID、检验时间、检验项目、结果 |

**更多详细示例请参见 [EXAMPLES.md](EXAMPLES.md)**

## 项目结构

```
inspection-evidence-indexer/
├── data/                     # 示例数据
│   ├── sample_inspection_list.yaml  # 示例飞检清单
│   ├── his_orders.csv        # 示例 HIS 医嘱数据
│   ├── billing.csv           # 示例计费数据
│   ├── nursing.csv           # 示例护理记录
│   └── lis.csv               # 示例 LIS 数据
├── config/                   # 配置文件
│   └── default_config.yaml   # 默认配置
├── src/                      # 源代码
│   ├── cli.py                # 命令行入口
│   ├── parser_factory.py     # 清单解析器工厂
│   ├── inspection_list_parser.py  # YAML 解析器
│   ├── excel_parser.py       # Excel 解析器
│   ├── ledger_factory.py     # 台账加载器工厂
│   ├── ledger_loader.py      # HIS 医嘱加载器
│   ├── billing_loader.py     # 计费加载器
│   ├── nursing_loader.py     # 护理记录加载器
│   ├── lis_loader.py         # LIS 加载器
│   ├── index_engine.py       # 证据链索引引擎
│   ├── report_generator.py   # 报告生成器
│   ├── config_manager.py     # 配置管理
│   ├── exceptions.py         # 异常类定义
│   └── logger.py             # 日志模块
├── tests/                    # 测试文件
├── requirements.txt          # Python 依赖
├── pyproject.toml            # 项目配置
├── README.md                 # 中文说明（本文件）
├── EXAMPLES.md               # 详细使用示例
├── CONFIG.md                 # 配置文件说明
└── ARCHITECTURE.md           # 系统架构说明
```

## 配置说明

配置文件采用 YAML 格式，主要包含以下配置节：

| 配置节 | 说明 | 必填 |
|--------|------|------|
| `inspection_list` | 飞检清单文件路径 | 是 |
| `ledgers` | 台账数据配置列表 | 是 |
| `time_window` | 时间窗口配置（小时） | 否 |
| `output` | 输出格式和路径配置 | 否 |
| `gap_thresholds` | 缺口等级阈值 | 否 |
| `field_mappings` | 字段名映射配置 | 否 |

**详细配置说明请参见 [CONFIG.md](CONFIG.md)**

## 输出示例

### CLI 输出示例

```
╭─────────────────── 飞检证据链索引报告 ───────────────────╮
│ 总条目数: 15                                             │
│ 已匹配数: 12                                             │
│ 部分匹配: 1                                              │
│ 缺口数: 2                                                │
│ 完整率: 80.0%                                            │
╰──────────────────────────────────────────────────────────╯

┏━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
┃ 序号 ┃ 检查项ID    ┃ 类别      ┃ 匹配状态  ┃ 缺口等级  ┃
┡━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
│ 1  │ ORD-001     │ 医嘱管理  │ ✓ 已匹配  │ -        │
│ 2  │ BILL-001    │ 费用管理  │ ⚠ 部分    │ 中       │
│ 3  │ GAP-001     │ 缺失测试  │ ✗ 缺失    │ 高       │
└────┴──────────────┴──────────┴──────────┴──────────┘
```

### Excel 输出结构

Excel 报告包含三个工作表：

1. **摘要（Summary）**：索引统计、缺口详情、分类统计
2. **材料索引（Index）**：检查项匹配详情、匹配率、数据源
3. **缺口清单（Gaps）**：缺失项列表、优先级、建议操作

缺口等级颜色标记：
- 🟢 绿色：无缺口
- 🟡 黄色：部分缺失
- 🔴 红色：完全缺失
- 🟣 紫色：可疑数据

## 适用场景

| 场景 | 说明 |
|------|------|
| 医保办迎检前材料自查 | 快速识别材料缺口，提前整改 |
| 医务处飞行检查准备 | 系统化整理证据材料 |
| 科室对账与整改跟进 | 按科室统计缺口，分配整改任务 |
| 监管合规文档整理 | 自动化材料索引，提高效率 |
| 等级评审材料准备 | 按检查条目整理支撑材料 |

## 性能指标

| 数据规模 | 处理时间 | 内存占用 |
|----------|----------|----------|
| 小规模（3,600 条记录） | < 1 秒 | < 50 MB |
| 大规模（85,000 条记录） | < 140 秒 | < 70 MB |

## 系统架构

**详细架构说明请参见 [ARCHITECTURE.md](ARCHITECTURE.md)**

核心模块：
- **CLI 入口层**：参数解析、命令路由
- **清单解析器层**：YAML/Excel 格式解析
- **台账加载器层**：多类型台账数据加载
- **索引引擎层**：证据链匹配、缺口检测
- **报告生成层**：CLI/Excel 报告输出

## 常见问题

### Q1: 台账文件找不到？

确保台账文件命名正确（如 `his_orders.csv`），并放置在正确的目录中。

### Q2: 字段映射不生效？

检查配置文件中的 `field_mappings` 是否与台账文件中的实际列名一致。

### Q3: 时间窗口匹配不到记录？

尝试增大 `--time-window-before` 和 `--time-window-after` 参数值。

### Q4: 如何添加自定义台账类型？

目前支持 4 种台账类型，如需扩展请参考 [ARCHITECTURE.md](ARCHITECTURE.md) 中的扩展指南。

## 开发与测试

```bash
# 运行所有测试
pytest tests/

# 运行特定测试
pytest tests/test_index_engine.py -v

# 运行性能测试
pytest tests/performance_test.py -v

# 代码覆盖率
pytest --cov=src tests/
```

## 更新日志

### v1.0.0 (2026-05-12)

- 初始版本发布
- 支持 YAML/Excel 飞检清单解析
- 支持 HIS 医嘱、计费、护理、LIS 四类台账
- 实现多维度证据链匹配
- 实现缺口检测和优先级排序
- 支持 CLI 彩色表格和 Excel 报告输出

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
