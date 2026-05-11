# 配置文件说明（CONFIG.md）

本文档详细说明飞检证据链索引器的配置文件格式和各配置项。

## 配置文件格式

配置文件采用 YAML 格式，支持以下主要配置节：

- `inspection_list`: 飞检清单文件路径
- `ledgers`: 台账数据配置列表
- `time_window`: 时间窗口配置
- `output`: 输出配置
- `gap_thresholds`: 缺口等级阈值
- `field_mappings`: 字段名映射配置

## 配置文件示例

```yaml
# 飞检证据链索引器配置文件
# Inspection Evidence Indexer Configuration

# 飞检清单文件路径（必填）
inspection_list: ./data/inspection_list.yaml

# 台账数据配置（必填）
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
    # vendor: ruimei  # 可选：指定 LIS 厂商（ruimei/dongru/xinghe）

# 时间窗口配置（小时）
time_window:
  before: 24  # 前推 24 小时
  after: 24   # 后推 24 小时

# 输出配置
output:
  format: both  # cli / excel / both
  path: ./report.xlsx

# 缺口等级阈值
gap_thresholds:
  full: 0.0      # 匹配率 0% 为完全缺失
  partial: 0.5   # 匹配率 < 50% 为部分缺失
  suspected: 0.8 # 匹配率 < 80% 为可疑

# 字段名映射配置（可选，用于适配不同厂商系统）
field_mappings:
  his_orders:
    patient_id: 患者ID
    order_time: 医嘱时间
    order_content: 医嘱内容
    order_type: 医嘱类型
    department: 科室
  billing:
    patient_id: 患者ID
    billing_time: 计费时间
    item_name: 项目名称
    amount: 金额
```

## 配置项详解

### 1. inspection_list（飞检清单路径）

飞检清单文件路径，支持 YAML 和 Excel 格式。

```yaml
inspection_list: ./data/inspection_list.yaml
# 或
inspection_list: ./data/inspection_list.xlsx
```

**必填**：是

**支持格式**：
- `.yaml` / `.yml`：YAML 格式
- `.xlsx` / `.xls`：Excel 格式

### 2. ledgers（台账数据配置）

台账数据配置列表，每个台账包含以下字段：

| 字段 | 说明 | 必填 | 默认值 |
|------|------|------|--------|
| `type` | 台账类型 | 是 | - |
| `path` | 文件路径 | 是 | - |
| `field_mapping` | 自定义字段映射 | 否 | 使用默认映射 |
| `vendor` | LIS 厂商（仅 lis 类型） | 否 | default |

**支持的台账类型**：

| 类型 | 中文名称 | 说明 |
|------|----------|------|
| `his_orders` | HIS 医嘱台账 | 医嘱执行记录 |
| `billing` | 计费台账 | 住院/门诊费用记录 |
| `nursing` | 护理记录台账 | 护理记录、体温单等 |
| `lis` | LIS 检验报告台账 | 检验报告 |

**LIS 厂商支持**：

| 厂商代码 | 厂商名称 |
|----------|----------|
| `ruimei` | 瑞美 |
| `dongru` | 东软 |
| `xinghe` | 杏和 |
| `default` | 默认映射 |

### 3. time_window（时间窗口配置）

时间窗口用于匹配台账记录的时间范围。

```yaml
time_window:
  before: 24  # 参考时间前推小时数
  after: 24   # 参考时间后推小时数
```

**说明**：
- `before`：向前查找的小时数（默认 24 小时）
- `after`：向后查找的小时数（默认 24 小时）

**示例**：
- `before: 48, after: 12`：查找参考时间前 48 小时到后 12 小时的记录

### 4. output（输出配置）

控制报告输出格式和路径。

```yaml
output:
  format: both   # 输出格式：cli / excel / both
  path: ./report.xlsx  # Excel 输出路径
```

**输出格式**：

| 格式 | 说明 |
|------|------|
| `cli` | 仅输出控制台彩色表格 |
| `excel` | 仅输出 Excel 文件 |
| `both` | 同时输出控制台和 Excel（默认） |

### 5. gap_thresholds（缺口等级阈值）

定义缺口等级的匹配率阈值。

```yaml
gap_thresholds:
  full: 0.0      # 匹配率 = 0% 为完全缺失
  partial: 0.5   # 匹配率 < 50% 为部分缺失
  suspected: 0.8 # 匹配率 < 80% 为可疑
```

**缺口等级说明**：

| 等级 | 英文 | 说明 | 优先级 |
|------|------|------|--------|
| 完全缺失 | `full` | 无任何匹配记录 | 高 |
| 部分缺失 | `partial` | 有匹配但缺少必需字段 | 中 |
| 可疑 | `suspected` | 数据质量待核实 | 低 |
| 无缺口 | `none` | 完全匹配 | - |

### 6. field_mappings（字段名映射）

用于适配不同厂商系统的字段命名。

```yaml
field_mappings:
  his_orders:
    # 标准字段名: 厂商字段名
    patient_id: 患者ID
    order_time: 医嘱时间
    order_content: 医嘱内容
    order_type: 医嘱类型
    department: 科室
    doctor_id: 医生ID
    order_status: 医嘱状态
```

**HIS 医嘱标准字段**：

| 标准字段 | 说明 |
|----------|------|
| `patient_id` | 患者ID |
| `order_time` | 医嘱时间 |
| `order_content` | 医嘱内容 |
| `order_type` | 医嘱类型 |
| `department` | 科室 |
| `doctor_id` | 医生ID |
| `order_status` | 医嘱状态 |

**计费标准字段**：

| 标准字段 | 说明 |
|----------|------|
| `patient_id` | 患者ID |
| `billing_time` | 计费时间 |
| `item_name` | 项目名称 |
| `item_code` | 项目编码 |
| `unit_price` | 单价 |
| `quantity` | 数量 |
| `amount` | 金额 |
| `department` | 科室 |
| `visit_type` | 就诊类型 |
| `insurance_type` | 医保类型 |

**护理记录标准字段**：

| 标准字段 | 说明 |
|----------|------|
| `patient_id` | 患者ID |
| `record_time` | 记录时间 |
| `record_type` | 记录类型 |
| `nurse_id` | 护士ID |
| `department` | 科室 |
| `ward` | 病区 |
| `nursing_level` | 护理级别 |
| `temperature` | 体温 |
| `pulse` | 脉搏 |
| `respiration` | 呼吸 |
| `spo2` | 血氧饱和度 |
| `pain_score` | 疼痛评分 |

**LIS 检验报告标准字段**：

| 标准字段 | 说明 |
|----------|------|
| `patient_id` | 患者ID |
| `test_time` | 检验时间 |
| `test_item` | 检验项目 |
| `test_code` | 项目编码 |
| `result` | 结果 |
| `unit` | 单位 |
| `reference_range` | 参考范围 |
| `result_flag` | 结果标识 |
| `sample_type` | 样本类型 |
| `department` | 科室 |
| `sample_id` | 样本号 |

## 命令行参数覆盖

配置文件中的设置可被命令行参数覆盖：

```bash
# 配置文件中的 time_window.before=24 被覆盖为 48
inspection-indexer run -c config.yaml --time-window-before 48

# 配置文件中的 output.format=both 被覆盖为 excel
inspection-indexer run -c config.yaml --format excel -o custom_report.xlsx
```

## 配置文件验证

使用 `validate` 子命令验证配置文件：

```bash
# 验证飞检清单格式
inspection-indexer validate -i inspection_list.yaml
```

## 常见问题

### Q1: 台账文件找不到？

确保 `ledgers[].path` 路径正确，支持相对路径和绝对路径。

### Q2: 字段映射不生效？

检查 `field_mappings` 中的字段名是否与台账文件中的实际列名一致。

### Q3: 时间窗口匹配不到记录？

尝试增大 `time_window.before` 和 `time_window.after` 的值。

### Q4: 如何添加新的台账类型？

目前支持 4 种台账类型，如需扩展请联系开发团队。
