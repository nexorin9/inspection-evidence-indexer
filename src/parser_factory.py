"""
清单解析器工厂模块
提供统一的清单解析入口，自动识别 YAML/Excel 格式
"""

from pathlib import Path
from typing import Dict, Optional, Union
import pandas as pd
import sys

# 处理导入路径
_current_dir = Path(__file__).parent
if str(_current_dir) not in sys.path:
    sys.path.insert(0, str(_current_dir))

try:
    from inspection_list_parser import parse_yaml_inspection_list
    from excel_parser import parse_excel_inspection_list, ExcelParserError
except ImportError:
    # 作为模块导入时使用相对导入
    from .inspection_list_parser import parse_yaml_inspection_list
    from .excel_parser import parse_excel_inspection_list, ExcelParserError


class ParserFactoryError(Exception):
    """解析器工厂异常基类"""
    pass


class UnsupportedFormatError(ParserFactoryError):
    """不支持的文件格式"""
    pass


class FileNotFoundError(ParserFactoryError):
    """文件不存在"""
    pass


class ParseError(ParserFactoryError):
    """解析错误"""
    pass


# 支持的文件扩展名映射
SUPPORTED_EXTENSIONS = {
    '.yaml': 'yaml',
    '.yml': 'yaml',
    '.xlsx': 'excel',
    '.xls': 'excel',
}


def _detect_format(file_path: Union[str, Path]) -> str:
    """
    根据文件扩展名自动检测文件格式

    Args:
        file_path: 文件路径

    Returns:
        格式类型: 'yaml' 或 'excel'

    Raises:
        UnsupportedFormatError: 不支持的文件格式
    """
    file_path = Path(file_path)
    ext = file_path.suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        supported = ', '.join(SUPPORTED_EXTENSIONS.keys())
        raise UnsupportedFormatError(
            f"不支持的文件格式: {ext}。支持的格式: {supported}"
        )

    return SUPPORTED_EXTENSIONS[ext]


def parse_inspection_list(
    file_path: Union[str, Path],
    sheet_name: Optional[str] = None,
    column_mapping: Optional[Dict[str, str]] = None,
    header_row: int = 0
) -> pd.DataFrame:
    """
    解析飞检清单文件（自动识别 YAML/Excel 格式）

    Args:
        file_path: 清单文件路径（支持 .yaml, .yml, .xlsx, .xls）
        sheet_name: Excel 工作表名称（仅对 Excel 有效，默认为第一个工作表）
        column_mapping: 列名映射字典 {用户列名: 标准列名}（仅对 Excel 有效）
        header_row: 表头所在行（从 0 开始，仅对 Excel 有效）

    Returns:
        DataFrame，包含所有检查条目

    Raises:
        FileNotFoundError: 文件不存在
        UnsupportedFormatError: 不支持的文件格式
        ParseError: 解析错误

    Examples:
        >>> df = parse_inspection_list('inspection_list.yaml')
        >>> df = parse_inspection_list('inspection_list.xlsx', sheet_name='检查清单')
    """
    file_path = Path(file_path)

    # 检查文件是否存在
    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    # 检测文件格式
    try:
        fmt = _detect_format(file_path)
    except UnsupportedFormatError:
        raise

    # 根据格式调用相应的解析器
    try:
        if fmt == 'yaml':
            return parse_yaml_inspection_list(file_path)
        elif fmt == 'excel':
            return parse_excel_inspection_list(
                file_path,
                sheet_name=sheet_name,
                column_mapping=column_mapping,
                header_row=header_row
            )
        else:
            # 理论上不会到达这里，因为 _detect_format 已经检查了
            raise UnsupportedFormatError(f"未知的格式类型: {fmt}")
    except Exception as e:
        # 包装异常，提供统一的错误接口
        if isinstance(e, (FileNotFoundError, UnsupportedFormatError)):
            raise
        raise ParseError(f"解析文件失败: {e}")


def get_supported_formats() -> Dict[str, list]:
    """
    获取支持的文件格式列表

    Returns:
        格式信息字典
    """
    formats = {
        'yaml': ['.yaml', '.yml'],
        'excel': ['.xlsx', '.xls'],
    }
    return formats


def is_supported_format(file_path: Union[str, Path]) -> bool:
    """
    检查文件格式是否受支持

    Args:
        file_path: 文件路径

    Returns:
        是否支持
    """
    try:
        _detect_format(file_path)
        return True
    except UnsupportedFormatError:
        return False
