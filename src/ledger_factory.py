"""
台账加载器工厂模块
提供统一的台账加载器创建入口
"""

from typing import Dict, List, Optional, Type, Union

from .ledger_loader import (
    BaseLedgerLoader,
    LedgerLoaderError,
)
from .billing_loader import BillingLoader
from .nursing_loader import NursingLoader
from .lis_loader import LisLoader

# 导入 HisOrderLoader（处理 ledger_loader.py 中定义的情况）
from .ledger_loader import HisOrderLoader


class LedgerFactoryError(Exception):
    """台账加载器工厂异常基类"""
    pass


class UnsupportedLedgerTypeError(LedgerFactoryError):
    """不支持的台账类型"""
    pass


# 支持的台账类型注册表
_LEDGER_REGISTRY: Dict[str, Type[BaseLedgerLoader]] = {
    'his_orders': HisOrderLoader,
    'billing': BillingLoader,
    'nursing': NursingLoader,
    'lis': LisLoader,
}

# 台账类型的中文名称映射
_LEDGER_TYPE_NAMES = {
    'his_orders': 'HIS医嘱台账',
    'billing': '计费台账',
    'nursing': '护理记录台账',
    'lis': 'LIS检验报告台账',
}


def get_ledger_loader(
    ledger_type: str,
    field_mapping: Optional[Dict[str, str]] = None
) -> BaseLedgerLoader:
    """
    获取指定类型的台账加载器实例

    Args:
        ledger_type: 台账类型，支持：
            - 'his_orders': HIS医嘱台账
            - 'billing': 计费台账
            - 'nursing': 护理记录台账
            - 'lis': LIS检验报告台账
        field_mapping: 自定义字段映射（可选）

    Returns:
        对应类型的台账加载器实例

    Raises:
        UnsupportedLedgerTypeError: 不支持的台账类型
    """
    ledger_type = ledger_type.lower().strip()

    if ledger_type not in _LEDGER_REGISTRY:
        supported = ', '.join(get_supported_ledger_types())
        raise UnsupportedLedgerTypeError(
            f"不支持的台账类型: '{ledger_type}'。支持的类型: {supported}"
        )

    loader_class = _LEDGER_REGISTRY[ledger_type]
    return loader_class(field_mapping=field_mapping)


def get_supported_ledger_types() -> List[str]:
    """
    获取支持的台账类型列表

    Returns:
        支持的台账类型列表
    """
    return list(_LEDGER_REGISTRY.keys())


def get_ledger_type_name(ledger_type: str) -> str:
    """
    获取台账类型的中文名称

    Args:
        ledger_type: 台账类型

    Returns:
        中文名称

    Raises:
        UnsupportedLedgerTypeError: 不支持的台账类型
    """
    ledger_type = ledger_type.lower().strip()

    if ledger_type not in _LEDGER_TYPE_NAMES:
        raise UnsupportedLedgerTypeError(
            f"不支持的台账类型: '{ledger_type}'"
        )

    return _LEDGER_TYPE_NAMES[ledger_type]


def is_supported_ledger_type(ledger_type: str) -> bool:
    """
    检查台账类型是否受支持

    Args:
        ledger_type: 台账类型

    Returns:
        是否受支持
    """
    return ledger_type.lower().strip() in _LEDGER_REGISTRY


def register_ledger_loader(
    ledger_type: str,
    loader_class: Type[BaseLedgerLoader],
    type_name: Optional[str] = None
) -> None:
    """
    注册新的台账加载器类型

    Args:
        ledger_type: 台账类型标识
        loader_class: 加载器类
        type_name: 中文名称（可选）
    """
    ledger_type = ledger_type.lower().strip()
    _LEDGER_REGISTRY[ledger_type] = loader_class

    if type_name:
        _LEDGER_TYPE_NAMES[ledger_type] = type_name


def create_loader_from_config(config: Dict) -> BaseLedgerLoader:
    """
    从配置字典创建台账加载器

    Args:
        config: 配置字典，需包含 'type' 字段，可选 'field_mapping' 字段

    Returns:
        台账加载器实例

    Raises:
        LedgerFactoryError: 配置无效
    """
    if 'type' not in config:
        raise LedgerFactoryError("配置缺少 'type' 字段")

    ledger_type = config['type']
    field_mapping = config.get('field_mapping')

    return get_ledger_loader(ledger_type, field_mapping=field_mapping)


def get_all_loader_info() -> Dict[str, Dict]:
    """
    获取所有已注册台账加载器的信息

    Returns:
        台账类型到加载器信息的映射
    """
    info = {}
    for ledger_type, loader_class in _LEDGER_REGISTRY.items():
        # 获取标准字段列表（转换为列表格式）
        standard_fields_dict = getattr(loader_class, 'STANDARD_FIELDS', {})
        standard_fields = list(standard_fields_dict.keys()) if isinstance(standard_fields_dict, dict) else []

        # 获取支持的扩展名（根据加载器类型使用不同的初始化方式）
        # LisLoader 需要 vendor 参数
        if loader_class.__name__ == 'LisLoader':
            loader_instance = loader_class(vendor='default')
        else:
            loader_instance = loader_class(field_mapping=None)

        info[ledger_type] = {
            'type_name': _LEDGER_TYPE_NAMES.get(ledger_type, ledger_type),
            'class_name': loader_class.__name__,
            'supported_extensions': loader_instance.get_supported_extensions(),
            'standard_fields': standard_fields,
        }
    return info
