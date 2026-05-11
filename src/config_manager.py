"""
配置管理模块
加载和验证 YAML 配置文件
"""

from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import yaml


class ConfigError(Exception):
    """配置异常基类"""
    pass


class ConfigFileNotFoundError(ConfigError):
    """配置文件不存在"""
    pass


class ConfigValidationError(ConfigError):
    """配置验证失败"""
    pass


# 默认配置结构
DEFAULT_CONFIG: Dict[str, Any] = {
    'inspection_list': None,
    'ledgers': [],
    'time_window': {
        'before': 24,
        'after': 24
    },
    'output': {
        'format': 'both',
        'path': 'report.xlsx'
    },
    'field_mappings': {},
    'gap_thresholds': {
        'full': 0.0,      # 匹配率 0% 为完全缺失
        'partial': 0.5,   # 匹配率 < 50% 为部分缺失
        'suspected': 0.8  # 匹配率 < 80% 为可疑
    }
}


def load_config(config_path: Union[str, Path]) -> Dict[str, Any]:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典

    Raises:
        ConfigFileNotFoundError: 配置文件不存在
        ConfigError: 配置文件解析失败
    """
    config_path = Path(config_path)

    if not config_path.exists():
        raise ConfigFileNotFoundError(f"配置文件不存在: {config_path}")

    if not config_path.is_file():
        raise ConfigError(f"配置路径不是文件: {config_path}")

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(f"配置文件解析失败: {e}")
    except Exception as e:
        raise ConfigError(f"读取配置文件失败: {e}")

    if config is None:
        config = {}

    # 合并默认配置
    merged_config = _merge_config(DEFAULT_CONFIG.copy(), config)

    return merged_config


def _merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    合并配置（深度合并）

    Args:
        base: 基础配置
        override: 覆盖配置

    Returns:
        合并后的配置
    """
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_config(result[key], value)
        else:
            result[key] = value

    return result


def validate_config(config: Dict[str, Any]) -> bool:
    """
    验证配置结构

    Args:
        config: 配置字典

    Returns:
        验证是否通过

    Raises:
        ConfigValidationError: 配置验证失败
    """
    errors: List[str] = []

    # 验证飞检清单路径（如果提供）
    # 注意：不强制要求文件存在，因为路径可能是相对路径或在运行时生成
    if 'inspection_list' in config and config['inspection_list'] is not None:
        inspection_path = config['inspection_list']
        if not isinstance(inspection_path, str):
            errors.append("'inspection_list' 必须是字符串路径")

    # 验证台账配置
    if 'ledgers' in config:
        ledgers = config['ledgers']
        if not isinstance(ledgers, list):
            errors.append("'ledgers' 必须是列表")
        else:
            for i, ledger in enumerate(ledgers):
                if not isinstance(ledger, dict):
                    errors.append(f"台账配置 {i} 必须是字典")
                    continue

                # 验证必需字段
                if 'type' not in ledger:
                    errors.append(f"台账配置 {i} 缺少 'type' 字段")
                if 'path' not in ledger:
                    errors.append(f"台账配置 {i} 缺少 'path' 字段")
                elif 'path' in ledger:
                    # 验证台账文件存在（可选，因为可能在运行时生成）
                    ledger_path = Path(ledger['path'])
                    # 不强制要求文件存在，因为可能是相对路径
                    pass

    # 验证时间窗口配置
    if 'time_window' in config:
        time_window = config['time_window']
        if not isinstance(time_window, dict):
            errors.append("'time_window' 必须是字典")
        else:
            if 'before' in time_window:
                if not isinstance(time_window['before'], (int, float)):
                    errors.append("'time_window.before' 必须是数字")
                elif time_window['before'] < 0:
                    errors.append("'time_window.before' 不能为负数")

            if 'after' in time_window:
                if not isinstance(time_window['after'], (int, float)):
                    errors.append("'time_window.after' 必须是数字")
                elif time_window['after'] < 0:
                    errors.append("'time_window.after' 不能为负数")

    # 验证输出配置
    if 'output' in config:
        output = config['output']
        if not isinstance(output, dict):
            errors.append("'output' 必须是字典")
        else:
            if 'format' in output:
                valid_formats = ['cli', 'excel', 'both']
                if output['format'] not in valid_formats:
                    errors.append(f"'output.format' 必须是: {', '.join(valid_formats)}")

    # 验证缺口阈值配置
    if 'gap_thresholds' in config:
        thresholds = config['gap_thresholds']
        if not isinstance(thresholds, dict):
            errors.append("'gap_thresholds' 必须是字典")
        else:
            for level in ['full', 'partial', 'suspected']:
                if level in thresholds:
                    value = thresholds[level]
                    if not isinstance(value, (int, float)):
                        errors.append(f"'gap_thresholds.{level}' 必须是数字")
                    elif not 0 <= value <= 1:
                        errors.append(f"'gap_thresholds.{level}' 必须在 0-1 之间")

    # 验证字段映射配置
    if 'field_mappings' in config:
        field_mappings = config['field_mappings']
        if not isinstance(field_mappings, dict):
            errors.append("'field_mappings' 必须是字典")

    if errors:
        raise ConfigValidationError(
            "配置验证失败:\n" + "\n".join(f"  - {e}" for e in errors)
        )

    return True


def get_time_window(config: Dict[str, Any]) -> Dict[str, int]:
    """
    获取时间窗口配置

    Args:
        config: 配置字典

    Returns:
        时间窗口字典 {'before': 小时数, 'after': 小时数}
    """
    time_window = config.get('time_window', DEFAULT_CONFIG['time_window'])
    return {
        'before': time_window.get('before', 24),
        'after': time_window.get('after', 24)
    }


def get_output_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    获取输出配置

    Args:
        config: 配置字典

    Returns:
        输出配置字典
    """
    output = config.get('output', DEFAULT_CONFIG['output'])
    return {
        'format': output.get('format', 'both'),
        'path': output.get('path', 'report.xlsx')
    }


def get_gap_thresholds(config: Dict[str, Any]) -> Dict[str, float]:
    """
    获取缺口阈值配置

    Args:
        config: 配置字典

    Returns:
        缺口阈值字典
    """
    thresholds = config.get('gap_thresholds', DEFAULT_CONFIG['gap_thresholds'])
    return {
        'full': thresholds.get('full', 0.0),
        'partial': thresholds.get('partial', 0.5),
        'suspected': thresholds.get('suspected', 0.8)
    }


def get_field_mappings(config: Dict[str, Any], ledger_type: Optional[str] = None) -> Dict[str, str]:
    """
    获取字段映射配置

    Args:
        config: 配置字典
        ledger_type: 台账类型（可选，用于获取特定类型的映射）

    Returns:
        字段映射字典
    """
    field_mappings = config.get('field_mappings', {})

    if ledger_type and ledger_type in field_mappings:
        return field_mappings[ledger_type]

    return field_mappings


def get_ledger_configs(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    获取台账配置列表

    Args:
        config: 配置字典

    Returns:
        台账配置列表
    """
    return config.get('ledgers', [])


def get_inspection_list_path(config: Dict[str, Any]) -> Optional[Path]:
    """
    获取飞检清单路径

    Args:
        config: 配置字典

    Returns:
        飞检清单路径，如果未配置则返回 None
    """
    path = config.get('inspection_list')
    if path:
        return Path(path)
    return None


def create_default_config(output_path: Union[str, Path]) -> Path:
    """
    创建默认配置文件

    Args:
        output_path: 输出路径

    Returns:
        创建的配置文件路径
    """
    output_path = Path(output_path)

    config_content = """# 飞检证据链索引器配置文件
# Inspection Evidence Indexer Configuration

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
    #   医嘱内容: order_content
    #   科室: department

  # 计费台账
  - type: billing
    path: ./data/billing.csv

  # 护理记录台账
  - type: nursing
    path: ./data/nursing.csv

  # LIS 检验报告台账
  - type: lis
    path: ./data/lis.csv
    # vendor: ruimei  # LIS 厂商：ruimei, dongruan, xinghe

# 时间窗口配置（小时）
time_window:
  before: 24  # 前推 24 小时
  after: 24   # 后推 24 小时

# 输出配置
output:
  format: both  # cli / excel / both
  path: ./report.xlsx

# 字段映射配置（全局）
field_mappings:
  # 通用字段映射
  patient_id: 患者ID
  department: 科室
  order_time: 医嘱时间

  # 按台账类型配置（可选）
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
    department: 科室

  nursing:
    patient_id: 患者ID
    record_time: 记录时间
    record_type: 记录类型
    nurse_id: 护士ID
    department: 科室

  lis:
    patient_id: 患者ID
    test_time: 检验时间
    test_item: 检验项目
    result: 结果
    result_flag: 结果标识
    department: 科室

# 缺口阈值配置
gap_thresholds:
  full: 0.0      # 匹配率 0% 为完全缺失
  partial: 0.5   # 匹配率 < 50% 为部分缺失
  suspected: 0.8 # 匹配率 < 80% 为可疑
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(config_content)

    return output_path


def get_config_value(
    config: Dict[str, Any],
    key_path: str,
    default: Any = None
) -> Any:
    """
    获取配置值（支持嵌套路径）

    Args:
        config: 配置字典
        key_path: 键路径（用点号分隔，如 'time_window.before'）
        default: 默认值

    Returns:
        配置值
    """
    keys = key_path.split('.')
    value = config

    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default

    return value
