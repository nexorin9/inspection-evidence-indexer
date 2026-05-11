# 使用示例 (Usage Examples)

本文档提供飞检证据链索引器的详细使用示例。

This document provides detailed usage examples for the Inspection Evidence Indexer.

---

## 目录 (Table of Contents)

1. [基本用法 (Basic Usage)](#基本用法-basic-usage)
2. [多台账加载 (Multiple Ledgers)](#多台账加载-multiple-ledgers)
3. [Excel 导出 (Excel Export)](#excel-导出-excel-export)
4. [配置文件 (Configuration File)](#配置文件-configuration-file)
5. [高级用法 (Advanced Usage)](#高级用法-advanced-usage)
6. [常见问题 (FAQ)](#常见问题-faq)

---

## 基本用法 (Basic Usage)

### 1. 最简单的运行方式

使用 YAML 格式的飞检清单和台账目录：

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/
```

**参数说明：**
- `-i, --inspection-list`: 飞检清单文件路径（支持 .yaml/.yml/.xlsx/.xls）
- `-l, --ledgers`: 台账数据目录路径

**输出：**
- 控制台显示彩色表格报告
- 生成 `report.xlsx` Excel 报告

### 2. 只显示控制台输出

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/ --format cli
```

### 3. 指定输出文件路径

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/ -o output/my_report.xlsx
```

### 4. 显示详细日志

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/ --verbose
```

---

## 多台账加载 (Multiple Ledgers)

### 台账文件命名约定

台账文件应按以下规则命名，放置在台账目录中：

| 台账类型 | 文件名 | 说明 |
|----------|--------|------|
| HIS 医嘱 | `his_orders.csv` 或 `his_orders.xlsx` | 医嘱执行记录 |
| 计费 | `billing.csv` 或 `billing.xlsx` | 住院/门诊费用记录 |
| 护理 | `nursing.csv` 或 `nursing.xlsx` | 护理记录、体温单等 |
| LIS | `lis.csv` 或 `lis.xlsx` | 检验报告 |

### 示例目录结构

```
data/
├── inspection_list.yaml    # 飞检清单
├── his_orders.csv          # HIS 医嘱台账
├── billing.csv             # 计费台账
├── nursing.csv             # 护理记录台账
└── lis.csv                 # LIS 检验报告台账
```

### 加载所有台账

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/
```

### 只加载特定台账

使用 `--ledger-types` 参数指定要加载的台账类型：

```bash
# 只加载 HIS 医嘱和计费台账
inspection-indexer run -i data/inspection_list.yaml -l data/ --ledger-types his_orders,billing

# 只加载护理和 LIS 台账
inspection-indexer run -i data/inspection_list.yaml -l data/ --ledger-types nursing,lis
```

---

## Excel 导出 (Excel Export)

### 导出 Excel 报告

```bash
inspection-indexer run -i data/inspection_list.yaml -l data/ --format excel -o output/report.xlsx
```

### Excel 报告结构

生成的 Excel 文件包含三个工作表：

1. **摘要 (Summary)**
   - 索引统计：总条目数、已匹配数、缺口数、完整率
   - 按类别统计
   - 按优先级统计

2. **材料索引 (Index)**
   - 序号、检查项ID、类别、描述
   - 匹配状态、缺口等级、匹配数、匹配率
   - 数据源

3. **缺口清单 (Gaps)**
   - 序号、检查项ID、类别、描述
   - 缺口等级、优先级、缺失字段
   - 建议操作、匹配数、数据源

### 缺口等级颜色标记

| 缺口等级 | 颜色 | 说明 |
|----------|------|------|
| 无缺口 (none) | 绿色 | 所有必需字段已匹配 |
| 部分缺失 (partial) | 黄色 | 部分必需字段缺失 |
| 完全缺失 (full) | 红色 | 无匹配记录 |
| 可疑 (suspected) | 紫色 | 数据质量待核实 |

---

## 配置文件 (Configuration File)

### 生成示例配置文件

```bash
inspection-indexer example -o ./examples
```

这将生成：
- `examples/config.example.yaml` - 示例配置文件
- `examples/inspection_list.example.yaml` - 示例飞检清单

### 使用配置文件运行

```bash
inspection-indexer run -c config.yaml
```

### 配置文件格式

```yaml
# 飞检证据链索引器配置文件

# 飞检清单文件路径
inspection_list: ./data/inspection_list.yaml

# 台账数据配置
ledgers:
  # HIS 医嘱台账
  - type: his_orders
    path: ./data/his_orders.csv
    # field_mapping:  # 可选：自定义字段映射
    #   患者ID: patient_id
    #   医嘱时间: order_time

  # 计费台账
  - type: billing
    path: ./data/billing.csv

  # 护理记录台账
  - type: nursing
    path: ./data/nursing.csv

  # LIS 检验报告台账
  - type: lis
    path: ./data/lis.csv

# 时间窗口配置（小时）
time_window:
  before: 24  # 前推 24 小时
  after: 24   # 后推 24 小时

# 输出配置
output:
  format: both  # cli / excel / both
  path: ./report.xlsx
```

---

## 高级用法 (Advanced Usage)

### 自定义时间窗口

时间窗口用于匹配检查项与台账记录的时间范围：

```bash
# 前推 48 小时，后推 12 小时
inspection-indexer run -i data/inspection_list.yaml -l data/ \
    --time-window-before 48 \
    --time-window-after 12
```

### 使用 Excel 格式飞检清单

```bash
inspection-indexer run -i data/inspection_list.xlsx -l data/
```

### 验证飞检清单格式

在正式运行前，验证飞检清单格式是否正确：

```bash
inspection-indexer validate -i data/inspection_list.yaml
```

输出示例：
```
验证飞检清单: data/inspection_list.yaml
✓ 格式验证通过

检查项数量: 15
列: item_id, category, description, required_fields, related_tables

前 5 条记录:
  1 | 医嘱管理 | 检查长期医嘱执行情况...
  2 | 医嘱管理 | 检查临时医嘱执行情况...
  3 | 费用管理 | 检查费用清单一致性...
  4 | 费用管理 | 检查医保结算合规性...
  5 | 护理记录 | 检查体温单记录完整性...
```

### 查看支持信息

```bash
inspection-indexer info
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

---

## 常见问题 (FAQ)

### Q1: 台账文件找不到？

**问题：** 运行时提示 "未找到任何台账数据"

**解决方案：**
1. 确认台账文件命名正确（如 `his_orders.csv`）
2. 确认台账文件在指定目录中
3. 使用 `inspection-indexer info` 查看支持的台账类型

### Q2: 飞检清单解析失败？

**问题：** 运行时提示 "解析飞检清单失败"

**解决方案：**
1. 使用 `inspection-indexer validate -i <文件>` 验证格式
2. 确认文件格式为 YAML 或 Excel
3. 检查 YAML 文件语法是否正确

### Q3: 如何自定义字段映射？

**解决方案：** 在配置文件中添加 `field_mapping`：

```yaml
ledgers:
  - type: his_orders
    path: ./data/his_orders.csv
    field_mapping:
      患者ID: patient_id
      医嘱时间: order_time
      科室: department
```

### Q4: 如何处理大量数据？

**解决方案：**
1. 使用 `--ledger-types` 只加载需要的台账
2. 使用 `--format excel` 只输出 Excel 报告
3. 系统支持 1000+ 患者、85000+ 条记录的大数据量处理

### Q5: 缺口检测不准确？

**解决方案：**
1. 检查飞检清单中的 `required_fields` 和 `related_tables` 是否正确
2. 调整时间窗口参数
3. 确认台账数据字段完整

---

## 完整示例 (Complete Example)

以下是一个完整的运行示例：

```bash
# 1. 生成示例文件
inspection-indexer example -o ./demo

# 2. 进入示例目录
cd demo

# 3. 准备台账数据（将实际台账文件放入 data/ 目录）
# his_orders.csv, billing.csv, nursing.csv, lis.csv

# 4. 验证飞检清单格式
inspection-indexer validate -i inspection_list.example.yaml

# 5. 运行索引（显示详细信息）
inspection-indexer run -i inspection_list.example.yaml -l data/ --verbose

# 6. 查看输出报告
# - 控制台彩色表格
# - report.xlsx Excel 报告
```

---

## 联系与支持 (Contact & Support)

如有问题或建议，请提交 Issue 或 Pull Request。

For questions or suggestions, please submit an Issue or Pull Request.
