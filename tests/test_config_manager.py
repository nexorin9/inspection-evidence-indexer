"""
配置管理模块单元测试
"""

import pytest
import tempfile
from pathlib import Path
import yaml

# 处理导入路径
import sys
_current_dir = Path(__file__).parent.parent / "src"
if str(_current_dir) not in sys.path:
    sys.path.insert(0, str(_current_dir))

from config_manager import (
    load_config,
    validate_config,
    get_time_window,
    get_output_config,
    get_gap_thresholds,
    get_field_mappings,
    get_ledger_configs,
    get_inspection_list_path,
    create_default_config,
    get_config_value,
    ConfigError,
    ConfigFileNotFoundError,
    ConfigValidationError,
    DEFAULT_CONFIG
)


class TestLoadConfig:
    """测试配置加载"""

    def test_load_valid_config(self, tmp_path):
        """测试加载有效配置文件"""
        config_file = tmp_path / "config.yaml"
        config_content = """
inspection_list: ./data/inspection.yaml
ledgers:
  - type: his_orders
    path: ./data/his_orders.csv
time_window:
  before: 48
  after: 48
"""
        config_file.write_text(config_content, encoding='utf-8')

        config = load_config(config_file)

        assert config['inspection_list'] == './data/inspection.yaml'
        assert len(config['ledgers']) == 1
        assert config['ledgers'][0]['type'] == 'his_orders'
        assert config['time_window']['before'] == 48
        assert config['time_window']['after'] == 48

    def test_load_nonexistent_file(self):
        """测试加载不存在的配置文件"""
        with pytest.raises(ConfigFileNotFoundError):
            load_config('/nonexistent/config.yaml')

    def test_load_empty_config(self, tmp_path):
        """测试加载空配置文件"""
        config_file = tmp_path / "empty.yaml"
        config_file.write_text("", encoding='utf-8')

        config = load_config(config_file)

        # 空配置应使用默认值
        assert config['time_window']['before'] == 24
        assert config['time_window']['after'] == 24
        assert config['output']['format'] == 'both'

    def test_load_invalid_yaml(self, tmp_path):
        """测试加载无效 YAML 文件"""
        config_file = tmp_path / "invalid.yaml"
        config_file.write_text("invalid: [yaml: content", encoding='utf-8')

        with pytest.raises(ConfigError):
            load_config(config_file)

    def test_load_partial_config(self, tmp_path):
        """测试加载部分配置"""
        config_file = tmp_path / "partial.yaml"
        config_content = """
time_window:
  before: 12
"""
        config_file.write_text(config_content, encoding='utf-8')

        config = load_config(config_file)

        # 部分配置应与默认值合并
        assert config['time_window']['before'] == 12
        assert config['time_window']['after'] == 24  # 默认值


class TestValidateConfig:
    """测试配置验证"""

    def test_validate_valid_config(self):
        """测试验证有效配置"""
        config = {
            'inspection_list': None,
            'ledgers': [
                {'type': 'his_orders', 'path': './data/his_orders.csv'}
            ],
            'time_window': {'before': 24, 'after': 24},
            'output': {'format': 'both', 'path': 'report.xlsx'}
        }

        assert validate_config(config) is True

    def test_validate_invalid_ledgers_type(self):
        """测试验证无效台账类型"""
        config = {
            'ledgers': 'not_a_list'
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_missing_ledger_type(self):
        """测试验证缺少台账类型"""
        config = {
            'ledgers': [
                {'path': './data/his_orders.csv'}  # 缺少 type
            ]
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_missing_ledger_path(self):
        """测试验证缺少台账路径"""
        config = {
            'ledgers': [
                {'type': 'his_orders'}  # 缺少 path
            ]
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_invalid_time_window_type(self):
        """测试验证无效时间窗口类型"""
        config = {
            'time_window': 'not_a_dict'
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_negative_time_window(self):
        """测试验证负数时间窗口"""
        config = {
            'time_window': {'before': -10, 'after': 24}
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_invalid_output_format(self):
        """测试验证无效输出格式"""
        config = {
            'output': {'format': 'invalid_format'}
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_invalid_gap_thresholds_type(self):
        """测试验证无效缺口阈值类型"""
        config = {
            'gap_thresholds': 'not_a_dict'
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_invalid_gap_threshold_value(self):
        """测试验证超出范围的缺口阈值"""
        config = {
            'gap_thresholds': {'full': 1.5}  # 超出 0-1 范围
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)

    def test_validate_invalid_field_mappings_type(self):
        """测试验证无效字段映射类型"""
        config = {
            'field_mappings': 'not_a_dict'
        }

        with pytest.raises(ConfigValidationError):
            validate_config(config)


class TestGetTimeWindow:
    """测试获取时间窗口配置"""

    def test_get_time_window_default(self):
        """测试获取默认时间窗口"""
        config = {}
        time_window = get_time_window(config)

        assert time_window['before'] == 24
        assert time_window['after'] == 24

    def test_get_time_window_custom(self):
        """测试获取自定义时间窗口"""
        config = {
            'time_window': {'before': 48, 'after': 72}
        }
        time_window = get_time_window(config)

        assert time_window['before'] == 48
        assert time_window['after'] == 72

    def test_get_time_window_partial(self):
        """测试获取部分时间窗口配置"""
        config = {
            'time_window': {'before': 12}  # 只有 before
        }
        time_window = get_time_window(config)

        assert time_window['before'] == 12
        assert time_window['after'] == 24  # 默认值


class TestGetOutputConfig:
    """测试获取输出配置"""

    def test_get_output_config_default(self):
        """测试获取默认输出配置"""
        config = {}
        output = get_output_config(config)

        assert output['format'] == 'both'
        assert output['path'] == 'report.xlsx'

    def test_get_output_config_custom(self):
        """测试获取自定义输出配置"""
        config = {
            'output': {'format': 'excel', 'path': './output/report.xlsx'}
        }
        output = get_output_config(config)

        assert output['format'] == 'excel'
        assert output['path'] == './output/report.xlsx'


class TestGetGapThresholds:
    """测试获取缺口阈值配置"""

    def test_get_gap_thresholds_default(self):
        """测试获取默认缺口阈值"""
        config = {}
        thresholds = get_gap_thresholds(config)

        assert thresholds['full'] == 0.0
        assert thresholds['partial'] == 0.5
        assert thresholds['suspected'] == 0.8

    def test_get_gap_thresholds_custom(self):
        """测试获取自定义缺口阈值"""
        config = {
            'gap_thresholds': {'full': 0.1, 'partial': 0.6, 'suspected': 0.9}
        }
        thresholds = get_gap_thresholds(config)

        assert thresholds['full'] == 0.1
        assert thresholds['partial'] == 0.6
        assert thresholds['suspected'] == 0.9


class TestGetFieldMappings:
    """测试获取字段映射配置"""

    def test_get_field_mappings_default(self):
        """测试获取默认字段映射"""
        config = {}
        mappings = get_field_mappings(config)

        assert mappings == {}

    def test_get_field_mappings_global(self):
        """测试获取全局字段映射"""
        config = {
            'field_mappings': {
                'patient_id': '患者ID',
                'department': '科室'
            }
        }
        mappings = get_field_mappings(config)

        assert mappings['patient_id'] == '患者ID'
        assert mappings['department'] == '科室'

    def test_get_field_mappings_by_type(self):
        """测试按台账类型获取字段映射"""
        config = {
            'field_mappings': {
                'his_orders': {
                    'patient_id': '患者ID',
                    'order_time': '医嘱时间'
                },
                'billing': {
                    'patient_id': '病人ID',
                    'amount': '金额'
                }
            }
        }

        his_mappings = get_field_mappings(config, 'his_orders')
        assert his_mappings['patient_id'] == '患者ID'
        assert his_mappings['order_time'] == '医嘱时间'

        billing_mappings = get_field_mappings(config, 'billing')
        assert billing_mappings['patient_id'] == '病人ID'
        assert billing_mappings['amount'] == '金额'


class TestGetLedgerConfigs:
    """测试获取台账配置"""

    def test_get_ledger_configs_default(self):
        """测试获取默认台账配置"""
        config = {}
        ledgers = get_ledger_configs(config)

        assert ledgers == []

    def test_get_ledger_configs_custom(self):
        """测试获取自定义台账配置"""
        config = {
            'ledgers': [
                {'type': 'his_orders', 'path': './his.csv'},
                {'type': 'billing', 'path': './billing.csv'}
            ]
        }
        ledgers = get_ledger_configs(config)

        assert len(ledgers) == 2
        assert ledgers[0]['type'] == 'his_orders'
        assert ledgers[1]['type'] == 'billing'


class TestGetInspectionListPath:
    """测试获取飞检清单路径"""

    def test_get_inspection_list_path_none(self):
        """测试获取空飞检清单路径"""
        config = {}
        path = get_inspection_list_path(config)

        assert path is None

    def test_get_inspection_list_path_custom(self):
        """测试获取自定义飞检清单路径"""
        config = {
            'inspection_list': './data/inspection.yaml'
        }
        path = get_inspection_list_path(config)

        assert path == Path('./data/inspection.yaml')


class TestCreateDefaultConfig:
    """测试创建默认配置文件"""

    def test_create_default_config(self, tmp_path):
        """测试创建默认配置文件"""
        output_path = tmp_path / "config.yaml"

        result_path = create_default_config(output_path)

        assert result_path.exists()
        assert result_path == output_path

        # 验证内容
        with open(result_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        assert 'inspection_list' in config
        assert 'ledgers' in config
        assert 'time_window' in config
        assert 'output' in config

    def test_create_default_config_creates_parent_dirs(self, tmp_path):
        """测试创建默认配置文件时创建父目录"""
        output_path = tmp_path / "subdir" / "config.yaml"

        result_path = create_default_config(output_path)

        assert result_path.exists()
        assert result_path.parent.exists()


class TestGetConfigValue:
    """测试获取配置值"""

    def test_get_config_value_simple(self):
        """测试获取简单配置值"""
        config = {'key': 'value'}
        value = get_config_value(config, 'key')

        assert value == 'value'

    def test_get_config_value_nested(self):
        """测试获取嵌套配置值"""
        config = {
            'level1': {
                'level2': {
                    'level3': 'deep_value'
                }
            }
        }
        value = get_config_value(config, 'level1.level2.level3')

        assert value == 'deep_value'

    def test_get_config_value_missing(self):
        """测试获取缺失配置值"""
        config = {'key': 'value'}
        value = get_config_value(config, 'missing_key', default='default')

        assert value == 'default'

    def test_get_config_value_partial_path(self):
        """测试获取部分路径配置值"""
        config = {
            'level1': {
                'level2': 'value'
            }
        }
        value = get_config_value(config, 'level1.level2')

        assert value == 'value'

    def test_get_config_value_missing_nested(self):
        """测试获取缺失嵌套配置值"""
        config = {
            'level1': {
                'level2': 'value'
            }
        }
        value = get_config_value(config, 'level1.missing.key', default=None)

        assert value is None


class TestDefaultConfig:
    """测试默认配置"""

    def test_default_config_structure(self):
        """测试默认配置结构"""
        assert 'inspection_list' in DEFAULT_CONFIG
        assert 'ledgers' in DEFAULT_CONFIG
        assert 'time_window' in DEFAULT_CONFIG
        assert 'output' in DEFAULT_CONFIG
        assert 'field_mappings' in DEFAULT_CONFIG
        assert 'gap_thresholds' in DEFAULT_CONFIG

    def test_default_time_window(self):
        """测试默认时间窗口"""
        assert DEFAULT_CONFIG['time_window']['before'] == 24
        assert DEFAULT_CONFIG['time_window']['after'] == 24

    def test_default_output(self):
        """测试默认输出配置"""
        assert DEFAULT_CONFIG['output']['format'] == 'both'
        assert DEFAULT_CONFIG['output']['path'] == 'report.xlsx'

    def test_default_gap_thresholds(self):
        """测试默认缺口阈值"""
        assert DEFAULT_CONFIG['gap_thresholds']['full'] == 0.0
        assert DEFAULT_CONFIG['gap_thresholds']['partial'] == 0.5
        assert DEFAULT_CONFIG['gap_thresholds']['suspected'] == 0.8


class TestConfigIntegration:
    """配置集成测试"""

    def test_full_config_workflow(self, tmp_path):
        """测试完整配置工作流"""
        # 1. 创建默认配置
        config_path = create_default_config(tmp_path / "config.yaml")

        # 2. 加载配置
        config = load_config(config_path)

        # 3. 验证配置
        assert validate_config(config) is True

        # 4. 获取各部分配置
        time_window = get_time_window(config)
        output = get_output_config(config)
        thresholds = get_gap_thresholds(config)
        ledgers = get_ledger_configs(config)

        # 5. 验证各部分配置
        assert time_window['before'] == 24
        assert output['format'] == 'both'
        assert thresholds['partial'] == 0.5
        assert isinstance(ledgers, list)

    def test_config_with_all_options(self, tmp_path):
        """测试包含所有选项的配置"""
        config_file = tmp_path / "full_config.yaml"
        config_content = """
inspection_list: ./inspection.yaml
ledgers:
  - type: his_orders
    path: ./his.csv
    field_mapping:
      patient_id: 患者ID
  - type: billing
    path: ./billing.csv
  - type: nursing
    path: ./nursing.csv
  - type: lis
    path: ./lis.csv
    vendor: ruimei
time_window:
  before: 48
  after: 72
output:
  format: excel
  path: ./output/report.xlsx
field_mappings:
  his_orders:
    patient_id: 患者ID
    order_time: 医嘱时间
gap_thresholds:
  full: 0.1
  partial: 0.6
  suspected: 0.85
"""
        config_file.write_text(config_content, encoding='utf-8')

        config = load_config(config_file)

        # 验证所有配置项
        assert config['inspection_list'] == './inspection.yaml'
        assert len(config['ledgers']) == 4
        assert config['time_window']['before'] == 48
        assert config['time_window']['after'] == 72
        assert config['output']['format'] == 'excel'
        assert config['output']['path'] == './output/report.xlsx'
        assert config['gap_thresholds']['full'] == 0.1
        assert config['gap_thresholds']['partial'] == 0.6
        assert config['gap_thresholds']['suspected'] == 0.85
