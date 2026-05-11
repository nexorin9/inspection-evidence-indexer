"""
飞检清单 Excel 格式解析器
读取 Excel 格式的检查条目并转换为结构化数据
"""

from pathlib import Path
from typing import Dict, List, Optional, Union
import pandas as pd


class ExcelParserError(Exception):
    """Excel 解析器异常基类"""
    pass


class SheetNotFoundError(ExcelParserError):
    """指定的工作表不存在"""
    pass


class InvalidColumnError(ExcelParserError):
    """缺少必需的列"""
    pass


def _standardize_column_names(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    """
    将用户配置的列名映射到标准列名

    Args:
        df: 原始 DataFrame
        column_mapping: 列名映射字典 {用户列名: 标准列名}

    Returns:
        列名标准化后的 DataFrame
    """
    if not column_mapping:
        return df

    # 创建映射副本
    df = df.copy()

    # 重命名列
    rename_dict = {user_col: std_col for user_col, std_col in column_mapping.items() if user_col in df.columns}
    df = df.rename(columns=rename_dict)

    return df


def _handle_merged_cells(df: pd.DataFrame) -> pd.DataFrame:
    """
    处理合并单元格，通过向前填充空值实现

    Args:
        df: 包含合并单元格的 DataFrame

    Returns:
        处理后的 DataFrame
    """
    # 向前填充空值（处理合并单元格的情况）
    df = df.ffill()
    return df


def _remove_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    移除空行（基于原始数据，不依赖 ffill）

    Args:
        df: 原始 DataFrame（未经过 ffill 处理）

    Returns:
        移除空行后的 DataFrame
    """
    # 删除全为空的行
    df = df.dropna(how='all')

    return df


def _normalize_row_data(row: pd.Series) -> Dict:
    """
    规范化单行数据

    Args:
        row: 原始行数据

    Returns:
        规范化后的字典
    """
    result = {}

    # item_id - 转为字符串，保留前导零
    item_id = row.get('item_id')
    if item_id is not None:
        # 先转字符串，如果原来是数值如 1.0，则变成 '1'
        # 如果原来是字符串 '001'，则保持 '001'
        item_id = str(item_id).strip()
        # 处理 Excel 存储的数值类型（如 1.0 -> '1'）
        if item_id.endswith('.0') and '.' in item_id:
            item_id = item_id[:-2]
        if item_id == '' or item_id == 'nan':
            item_id = None
    result['item_id'] = item_id

    # category
    category = row.get('category')
    if category is not None:
        category = str(category).strip()
        if category == '' or category == 'nan':
            category = '未分类'
    result['category'] = category or '未分类'

    # description
    description = row.get('description')
    if description is not None:
        description = str(description).strip()
        if description == '' or description == 'nan':
            description = ''
    result['description'] = description or ''

    # required_fields - 处理列表（可能以 string 形式存储如 "['a', 'b']"）
    required_fields = row.get('required_fields')
    if isinstance(required_fields, list):
        result['required_fields'] = [str(f).strip() for f in required_fields if str(f).strip()]
    elif isinstance(required_fields, str):
        # 清理字符串形式列表的引号和空格
        required_fields = required_fields.strip()
        if required_fields.startswith('[') and required_fields.endswith(']'):
            # 处理 Python list string representation: "['a', 'b']"
            import ast
            try:
                parsed = ast.literal_eval(required_fields)
                if isinstance(parsed, list):
                    result['required_fields'] = [str(f).strip() for f in parsed if str(f).strip()]
                else:
                    result['required_fields'] = []
            except (ValueError, SyntaxError):
                # 回退到逗号/分号分隔
                if ';' in required_fields:
                    result['required_fields'] = [f.strip() for f in required_fields.split(';') if f.strip()]
                else:
                    result['required_fields'] = [f.strip() for f in required_fields.split(',') if f.strip()]
        elif ';' in required_fields:
            result['required_fields'] = [f.strip() for f in required_fields.split(';') if f.strip()]
        elif required_fields:
            result['required_fields'] = [f.strip() for f in required_fields.split(',') if f.strip()]
        else:
            result['required_fields'] = []
    else:
        result['required_fields'] = []

    # related_tables - 同样处理字符串形式的列表
    related_tables = row.get('related_tables')
    if isinstance(related_tables, list):
        result['related_tables'] = [str(t).strip() for t in related_tables if str(t).strip()]
    elif isinstance(related_tables, str):
        related_tables = related_tables.strip()
        if related_tables.startswith('[') and related_tables.endswith(']'):
            import ast
            try:
                parsed = ast.literal_eval(related_tables)
                if isinstance(parsed, list):
                    result['related_tables'] = [str(t).strip() for t in parsed if str(t).strip()]
                else:
                    result['related_tables'] = []
            except (ValueError, SyntaxError):
                if ';' in related_tables:
                    result['related_tables'] = [t.strip() for t in related_tables.split(';') if t.strip()]
                else:
                    result['related_tables'] = [t.strip() for t in related_tables.split(',') if t.strip()]
        elif ';' in related_tables:
            result['related_tables'] = [t.strip() for t in related_tables.split(';') if t.strip()]
        elif related_tables:
            result['related_tables'] = [t.strip() for t in related_tables.split(',') if t.strip()]
        else:
            result['related_tables'] = []
    else:
        result['related_tables'] = []

    # time_window
    time_window = row.get('time_window')
    if isinstance(time_window, dict):
        result['time_window'] = time_window
    elif isinstance(time_window, str) and time_window.strip():
        result['time_window'] = {'value': time_window.strip()}
    else:
        result['time_window'] = {}

    # match_criteria
    match_criteria = row.get('match_criteria')
    if isinstance(match_criteria, dict):
        result['match_criteria'] = match_criteria
    else:
        result['match_criteria'] = {}

    return result


def parse_excel_inspection_list(
    filepath: Union[str, Path],
    sheet_name: Optional[str] = None,
    column_mapping: Optional[Dict[str, str]] = None,
    header_row: int = 0
) -> pd.DataFrame:
    """
    解析 Excel 格式的飞检清单文件

    Args:
        filepath: Excel 文件路径
        sheet_name: 工作表名称（如果为 None，读取第一个工作表）
        column_mapping: 列名映射字典 {用户列名: 标准列名}
        header_row: 表头所在行（从 0 开始）

    Returns:
        DataFrame，包含所有检查条目

    Raises:
        FileNotFoundError: 文件不存在
        SheetNotFoundError: 指定的工作表不存在
        InvalidColumnError: 缺少必需列
        ExcelParserError: 其他解析错误
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"飞检清单文件不存在: {filepath}")

    try:
        # 读取 Excel 文件
        if sheet_name:
            df = pd.read_excel(filepath, sheet_name=sheet_name, header=header_row)
        else:
            # 读取第一个工作表
            df = pd.read_excel(filepath, sheet_name=0, header=header_row)

        # 检查是否为空
        if df.empty:
            raise ExcelParserError("Excel 文件为空或没有可读的数据")

        # 标准化列名
        if column_mapping:
            df = _standardize_column_names(df, column_mapping)

        # 检查是否缺少必需列（在标准化之后）
        required_columns = ['item_id', 'category', 'description', 'required_fields']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise InvalidColumnError(f"缺少必需列: {', '.join(missing_columns)}")

        # 先移除全为空的行（这样 ffill 不会把空行的值填充到下一行）
        df = _remove_empty_rows(df)

        # 处理合并单元格（只在有数据的基础上填充）
        df = _handle_merged_cells(df)

        # 移除 item_id 为空的行（在 ffill 之后，因为可能是合并单元格导致的）
        if 'item_id' in df.columns:
            df = df[df['item_id'].notna()]

        # 规范化每行数据
        normalized_data = [_normalize_row_data(row) for _, row in df.iterrows()]

        # 转换为 DataFrame
        result_df = pd.DataFrame(normalized_data)

        return result_df

    except FileNotFoundError:
        raise
    except ValueError as e:
        # 捕获工作表不存在等 ValueError
        if 'Worksheet named' in str(e) and 'not found' in str(e):
            raise SheetNotFoundError(f"工作表不存在: {sheet_name}")
        raise ExcelParserError(f"无法读取 Excel 文件: {e}")
    except SheetNotFoundError:
        raise
    except InvalidColumnError:
        raise
    except Exception as e:
        raise ExcelParserError(f"解析 Excel 文件时发生错误: {e}")


def get_sheet_names(filepath: Union[str, Path]) -> List[str]:
    """
    获取 Excel 文件的所有工作表名称

    Args:
        filepath: Excel 文件路径

    Returns:
        工作表名称列表

    Raises:
        FileNotFoundError: 文件不存在
        ExcelParserError: 无法读取文件
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Excel 文件不存在: {filepath}")

    try:
        xl_file = pd.ExcelFile(filepath)
        return xl_file.sheet_names
    except Exception as e:
        raise ExcelParserError(f"无法读取 Excel 文件: {e}")


def validate_excel_format(df: pd.DataFrame) -> bool:
    """
    验证飞检清单 DataFrame 的格式是否正确

    Args:
        df: 飞检清单 DataFrame

    Returns:
        是否有效

    Raises:
        ValueError: 格式错误
    """
    if df.empty or len(df) == 0:
        raise ValueError("飞检清单为空")

    required_columns = ['item_id', 'category', 'description', 'required_fields']

    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"缺少必需列: {col}")

    # 检查必需列是否有有意义的数据
    # item_id 不能为空
    if df['item_id'].isna().all() or (df['item_id'].astype(str).str.strip() == '').all():
        raise ValueError("必需列 item_id 为空")

    return True