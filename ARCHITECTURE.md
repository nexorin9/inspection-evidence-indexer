# 系统架构说明（ARCHITECTURE.md）

本文档描述飞检证据链索引器的系统架构、模块设计和数据流。

## 系统架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         飞检证据链索引器                                  │
│                   Inspection Evidence Indexer                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            CLI 入口层 (cli.py)                           │
│  - 参数解析 (click)                                                      │
│  - 命令路由 (run/validate/info/example)                                  │
│  - 日志配置 (logger.py)                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐
│   清单解析器层       │ │    台账加载器层      │ │    配置管理层       │
│ (parser_factory.py) │ │ (ledger_factory.py)  │ │ (config_manager.py) │
├─────────────────────┤ ├─────────────────────┤ ├─────────────────────┤
│ - YAML 解析器       │ │ - HIS 医嘱加载器     │ │ - 配置加载          │
│ - Excel 解析器      │ │ - 计费加载器         │ │ - 配置验证          │
│ - 格式自动识别      │ │ - 护理记录加载器     │ │ - 字段映射管理      │
│                     │ │ - LIS 加载器         │ │                     │
└─────────────────────┘ └─────────────────────┘ └─────────────────────┘
                    │               │               │
                    └───────────────┼───────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        索引引擎层 (index_engine.py)                       │
│  - 证据链索引 (EvidenceIndexer)                                          │
│  - 多维度匹配 (患者ID/时间窗口/科室/类型)                                  │
│  - 缺口检测 (GapDetection)                                               │
│  - 统计分析 (Statistics)                                                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        报告生成层 (report_generator.py)                   │
│  - CLI 彩色表格输出 (rich)                                               │
│  - Excel 报告导出 (openpyxl)                                             │
│  - 缺口等级样式标记                                                      │
└─────────────────────────────────────────────────────────────────────────┘
```

## 模块说明

### 1. CLI 入口层 (src/cli.py)

命令行入口模块，负责参数解析和命令路由。

**主要功能**：
- 参数解析（使用 click 库）
- 子命令路由：`run`、`validate`、`info`、`example`
- 日志配置初始化
- 错误处理和用户提示

**核心类/函数**：
- `cli()`: 主命令入口
- `run()`: 执行索引命令
- `validate()`: 验证飞检清单格式
- `info()`: 显示支持信息
- `example()`: 生成示例文件

### 2. 清单解析器层

#### 2.1 parser_factory.py

清单解析器工厂，统一管理飞检清单解析。

**核心函数**：
- `parse_inspection_list(file_path)`: 自动识别格式并解析
- `is_supported_format(file_path)`: 检查格式是否支持
- `get_supported_formats()`: 获取支持的格式列表

#### 2.2 inspection_list_parser.py

YAML 格式飞检清单解析器。

**核心函数**：
- `parse_yaml_inspection_list(filepath)`: 解析 YAML 文件
- `load_field_mappings(filepath)`: 加载字段映射配置
- `validate_inspection_list(df)`: 验证 DataFrame 格式

#### 2.3 excel_parser.py

Excel 格式飞检清单解析器。

**核心函数**：
- `parse_excel_inspection_list(filepath, sheet_name)`: 解析 Excel 文件
- `get_sheet_names(filepath)`: 获取工作表列表
- `validate_excel_format(df)`: 验证 Excel 格式

### 3. 台账加载器层

#### 3.1 ledger_factory.py

台账加载器工厂，统一管理台账数据加载。

**核心函数**：
- `get_ledger_loader(ledger_type, field_mapping)`: 获取指定类型加载器
- `get_supported_ledger_types()`: 获取支持的台账类型
- `register_ledger_loader(ledger_type, loader_class)`: 注册新加载器

#### 3.2 ledger_loader.py

HIS 医嘱台账加载器，包含基类 `BaseLedgerLoader`。

**核心类**：
- `BaseLedgerLoader`: 抽象基类，定义统一接口
- `HisOrderLoader`: HIS 医嘱加载器

**核心方法**：
- `load(file_path)`: 加载台账数据
- `filter_by_time_range()`: 按时间范围过滤
- `filter_by_department()`: 按科室过滤
- `get_statistics()`: 获取统计信息

#### 3.3 billing_loader.py

计费台账加载器。

**核心类**：
- `BillingLoader`: 计费数据加载器

**特色功能**：
- 金额范围过滤
- 项目排名统计
- 按医保类型分组

#### 3.4 nursing_loader.py

护理记录台账加载器。

**核心类**：
- `NursingLoader`: 护理记录加载器

**特色功能**：
- 生命体征摘要（体温、脉搏、呼吸、血氧）
- 风险评估汇总（跌倒风险、压疮风险）
- 护理级别统计

#### 3.5 lis_loader.py

LIS 检验报告台账加载器。

**核心类**：
- `LisLoader`: LIS 数据加载器

**特色功能**：
- 多厂商字段映射（瑞美、东软、杏和）
- 结果标识标准化（H/L/N/P）
- 危急值检测
- 异常结果筛选

### 4. 配置管理层 (src/config_manager.py)

配置文件管理模块。

**核心函数**：
- `load_config(config_path)`: 加载 YAML 配置
- `validate_config(config)`: 验证配置结构
- `get_time_window(config)`: 获取时间窗口配置
- `get_field_mappings(config, ledger_type)`: 获取字段映射
- `create_default_config(output_path)`: 创建默认配置

### 5. 索引引擎层 (src/index_engine.py)

核心索引引擎，实现证据链匹配和缺口检测。

**核心类**：
- `EvidenceIndexer`: 索引引擎主类
- `EvidenceMatch`: 匹配结果数据类
- `IndexResult`: 索引结果数据类
- `GapItem`: 缺口项数据类
- `GapDetectionResult`: 缺口检测结果数据类

**核心方法**：
- `index(inspection_list)`: 执行索引操作
- `detect_gaps(inspection_list)`: 检测缺口
- `get_statistics(result)`: 获取统计信息

**匹配策略**：
1. 按患者 ID 匹配
2. 按时间窗口匹配
3. 按科室匹配
4. 按医嘱类型匹配
5. 按记录类型匹配
6. 按检验项目匹配
7. 按字段值匹配

### 6. 报告生成层 (src/report_generator.py)

报告生成模块，支持 CLI 和 Excel 两种输出格式。

**核心类**：
- `ReportGenerator`: 报告生成器类

**核心方法**：
- `generate_cli_report()`: 生成 CLI 彩色表格
- `generate_excel_report()`: 生成 Excel 报告
- `print_report()`: 打印完整报告

**Excel 报告结构**：
- Sheet 1: 摘要（Summary）
- Sheet 2: 材料索引（Index）
- Sheet 3: 缺口清单（Gaps）

### 7. 异常处理层 (src/exceptions.py)

自定义异常类层次结构。

**异常类层次**：
```
InspectionIndexerError (基类)
├── FileError (文件错误)
│   ├── FileNotFoundError
│   └── FileFormatError
├── ConfigError (配置错误)
├── DataError (数据错误)
├── ParserError (解析器错误)
│   └── UnsupportedFormatError
├── LedgerError (台账错误)
│   └── UnsupportedLedgerTypeError
├── IndexEngineError (索引引擎错误)
│   └── NoDataError
├── ReportError (报告错误)
└── CLIError (CLI 错误)
```

### 8. 日志模块 (src/logger.py)

日志配置和管理模块。

**核心功能**：
- 日志配置（RotatingFileHandler）
- 详细模式支持
- 操作日志记录
- 异常日志记录

## 数据流

```
1. 用户输入
   └─> CLI 参数解析
       └─> 加载配置文件（可选）
           └─> 解析飞检清单
               └─> 加载台账数据
                   └─> 执行索引引擎
                       ├─> 材料匹配
                       ├─> 缺口检测
                       └─> 统计分析
                           └─> 生成报告
                               ├─> CLI 表格输出
                               └─> Excel 文件导出
```

## 飞检清单结构

### YAML 格式

```yaml
items:
  - item_id: "1"
    category: "医嘱管理"
    description: "检查长期医嘱执行情况"
    required_fields:
      - patient_id
      - order_time
      - order_content
    related_tables:
      - his_orders
    time_window:
      before: 24
      after: 24
    match_criteria:
      order_type:
        - 长期医嘱
```

### Excel 格式

| 列名 | 说明 |
|------|------|
| item_id | 检查项ID |
| category | 类别 |
| description | 描述 |
| required_fields | 必需字段（分号分隔） |
| related_tables | 关联表名（分号分隔） |
| time_window_before | 前推小时数 |
| time_window_after | 后推小时数 |

## 扩展指南

### 添加新的台账类型

1. 在 `src/` 下创建新的加载器文件（如 `new_ledger_loader.py`）
2. 继承 `BaseLedgerLoader` 类
3. 实现必需方法：`load()`, `filter_by_time_range()` 等
4. 在 `ledger_factory.py` 中注册新类型

### 添加新的匹配策略

1. 在 `index_engine.py` 的 `EvidenceIndexer` 类中添加新方法
2. 在 `_match_records()` 方法中调用新策略
3. 更新飞检清单格式支持新的匹配条件

### 添加新的输出格式

1. 在 `report_generator.py` 中添加新方法
2. 更新 CLI 参数支持新格式
3. 更新配置文件格式

## 性能优化

- 使用 pandas DataFrame 进行高效数据处理
- 匹配记录限制返回前 10 条，避免数据量过大
- 日志使用 RotatingFileHandler 防止日志文件过大
- 支持按台账类型选择性加载，减少内存占用

## 测试覆盖

- 单元测试：`tests/test_*.py`
- 集成测试：`tests/integration_test.py`
- 性能测试：`tests/performance_test.py`

## 依赖关系

```
cli.py
  ├── parser_factory.py
  │   ├── inspection_list_parser.py
  │   └── excel_parser.py
  ├── ledger_factory.py
  │   ├── ledger_loader.py (BaseLedgerLoader)
  │   ├── billing_loader.py
  │   ├── nursing_loader.py
  │   └── lis_loader.py
  ├── config_manager.py
  ├── index_engine.py
  ├── report_generator.py
  ├── exceptions.py
  └── logger.py
```
