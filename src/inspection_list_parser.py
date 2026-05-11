"""
飞检清单 YAML 格式解析器
读取检查条目并转换为结构化数据
"""

import yaml
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd


class InspectionListItem:
    """飞检清单条目结构"""

    def __init__(
        self,
        item_id: str,
        category: str,
        description: str,
        required_fields: List[str],
        related_tables: List[str],
        time_window: Optional[Dict[str, str]] = None,
        match_criteria: Optional[Dict[str, any]] = None
    ):
        self.item_id = item_id
        self.category = category
        self.description = description
        self.required_fields = required_fields
        self.related_tables = related_tables
        self.time_window = time_window or {}
        self.match_criteria = match_criteria or {}

    def to_dict(self) -> Dict:
        return {
            'item_id': self.item_id,
            'category': self.category,
            'description': self.description,
            'required_fields': self.required_fields,
            'related_tables': self.related_tables,
            'time_window': self.time_window,
            'match_criteria': self.match_criteria
        }


def parse_yaml_inspection_list(filepath: str | Path) -> pd.DataFrame:
    """
    解析 YAML 格式的飞检清单文件

    Args:
        filepath: YAML 文件路径

    Returns:
        DataFrame，包含所有检查条目

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 格式错误
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"飞检清单文件不存在: {filepath}")

    with open(filepath, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    if not data:
        raise ValueError("YAML 文件为空")

    items = []
    inspection_data = data if isinstance(data, list) else data.get('items', [])

    for idx, item in enumerate(inspection_data):
        if not isinstance(item, dict):
            continue

        item_id = item.get('id') or item.get('item_id') or str(idx + 1)
        category = item.get('category', '未分类')
        description = item.get('description', '')
        required_fields = item.get('required_fields', [])
        related_tables = item.get('related_tables', [])
        time_window = item.get('time_window', {})
        match_criteria = item.get('match_criteria', {})

        # 如果 required_fields 是字符串，转换为列表
        if isinstance(required_fields, str):
            required_fields = [required_fields]

        # 如果 related_tables 是字符串，转换为列表
        if isinstance(related_tables, str):
            related_tables = [related_tables]

        inspection_item = InspectionListItem(
            item_id=str(item_id),
            category=str(category),
            description=str(description),
            required_fields=required_fields,
            related_tables=related_tables,
            time_window=time_window,
            match_criteria=match_criteria
        )
        items.append(inspection_item)

    # 转换为 DataFrame
    df = pd.DataFrame([item.to_dict() for item in items])
    return df


def load_field_mappings(config_path: str | Path) -> Dict[str, str]:
    """
    从 YAML 配置文件加载字段映射

    Args:
        config_path: 配置文件路径

    Returns:
        字段映射字典
    """
    config_path = Path(config_path)
    if not config_path.exists():
        return {}

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config.get('field_mappings', {})


def validate_inspection_list(df: pd.DataFrame) -> bool:
    """
    验证飞检清单 DataFrame 的格式是否正确

    Args:
        df: 飞检清单 DataFrame

    Returns:
        是否有效

    Raises:
        ValueError: 格式错误
    """
    if len(df) == 0:
        raise ValueError("飞检清单为空")

    required_columns = ['item_id', 'category', 'description', 'required_fields']

    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"缺少必需列: {col}")

    return True