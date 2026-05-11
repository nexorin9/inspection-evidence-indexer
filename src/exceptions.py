"""
飞检证据链索引器 - 统一异常类模块
Inspection Evidence Indexer - Unified Exception Classes

提供统一的异常层次结构，便于错误处理和日志记录
"""

from typing import Optional, List, Any


class InspectionIndexerError(Exception):
    """
    飞检证据链索引器异常基类
    Base exception for all inspection indexer errors

    所有模块特定异常都应继承此类
    """

    def __init__(self, message: str, details: Optional[str] = None):
        """
        初始化异常

        Args:
            message: 错误消息
            details: 详细错误信息（可选）
        """
        self.message = message
        self.details = details
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.details:
            return f"{self.message} - {self.details}"
        return self.message

    def to_dict(self) -> dict:
        """
        转换为字典格式（便于日志记录和 API 返回）

        Returns:
            异常信息字典
        """
        return {
            'error_type': self.__class__.__name__,
            'message': self.message,
            'details': self.details
        }


# =============================================================================
# 文件和 IO 相关异常
# =============================================================================

class IOError(InspectionIndexerError):
    """IO 操作异常基类"""

    def __init__(self, message: str, file_path: Optional[str] = None, details: Optional[str] = None):
        self.file_path = file_path
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['file_path'] = self.file_path
        return result


class FileNotFoundError(IOError):
    """文件不存在"""

    def __init__(self, file_path: str, message: Optional[str] = None):
        msg = message or f"文件不存在: {file_path}"
        super().__init__(msg, file_path)


class FileFormatError(IOError):
    """文件格式错误"""

    def __init__(self, file_path: str, expected_format: Optional[str] = None,
                 actual_format: Optional[str] = None, message: Optional[str] = None):
        self.expected_format = expected_format
        self.actual_format = actual_format
        if not message:
            if expected_format:
                message = f"文件格式错误: 期望 {expected_format}"
                if actual_format:
                    message += f", 实际 {actual_format}"
            else:
                message = f"文件格式错误: {file_path}"
        super().__init__(message, file_path)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['expected_format'] = self.expected_format
        result['actual_format'] = self.actual_format
        return result


class FileParseError(IOError):
    """文件解析错误"""

    def __init__(self, file_path: str, line_number: Optional[int] = None,
                 column: Optional[str] = None, message: Optional[str] = None):
        self.line_number = line_number
        self.column = column
        if not message:
            message = f"解析文件失败: {file_path}"
            if line_number:
                message += f" (行 {line_number})"
            if column:
                message += f" (列: {column})"
        super().__init__(message, file_path)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['line_number'] = self.line_number
        result['column'] = self.column
        return result


# =============================================================================
# 配置相关异常
# =============================================================================

class ConfigError(InspectionIndexerError):
    """配置异常基类"""

    def __init__(self, message: str, config_path: Optional[str] = None,
                 config_key: Optional[str] = None, details: Optional[str] = None):
        self.config_path = config_path
        self.config_key = config_key
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['config_path'] = self.config_path
        result['config_key'] = self.config_key
        return result


class ConfigFileNotFoundError(ConfigError, FileNotFoundError):
    """配置文件不存在"""

    def __init__(self, config_path: str):
        super().__init__(f"配置文件不存在: {config_path}", config_path)


class ConfigParseError(ConfigError):
    """配置文件解析错误"""

    def __init__(self, config_path: str, details: Optional[str] = None):
        super().__init__(f"配置文件解析失败: {config_path}", config_path, details=details)


class ConfigValidationError(ConfigError):
    """配置验证错误"""

    def __init__(self, config_path: Optional[str], errors: List[str]):
        self.validation_errors = errors
        details = "\n".join(f"  - {e}" for e in errors)
        super().__init__("配置验证失败", config_path, details=details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['validation_errors'] = self.validation_errors
        return result


# =============================================================================
# 数据相关异常
# =============================================================================

class DataError(InspectionIndexerError):
    """数据异常基类"""

    def __init__(self, message: str, data_source: Optional[str] = None,
                 details: Optional[str] = None):
        self.data_source = data_source
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['data_source'] = self.data_source
        return result


class EmptyDataError(DataError):
    """数据为空"""

    def __init__(self, data_source: Optional[str] = None, message: Optional[str] = None):
        if not message:
            message = "数据为空"
            if data_source:
                message = f"{data_source} 数据为空"
        super().__init__(message, data_source)


class MissingFieldError(DataError):
    """缺少必需字段"""

    def __init__(self, missing_fields: List[str], data_source: Optional[str] = None):
        self.missing_fields = missing_fields
        fields_str = ", ".join(missing_fields)
        message = f"缺少必需字段: {fields_str}"
        super().__init__(message, data_source)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['missing_fields'] = self.missing_fields
        return result


class InvalidDataError(DataError):
    """无效数据"""

    def __init__(self, message: str, data_source: Optional[str] = None,
                 field_name: Optional[str] = None, invalid_value: Any = None):
        self.field_name = field_name
        self.invalid_value = invalid_value
        super().__init__(message, data_source)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['field_name'] = self.field_name
        result['invalid_value'] = str(self.invalid_value) if self.invalid_value is not None else None
        return result


# =============================================================================
# 解析器相关异常
# =============================================================================

class ParserError(InspectionIndexerError):
    """解析器异常基类"""

    def __init__(self, message: str, parser_type: Optional[str] = None,
                 file_path: Optional[str] = None, details: Optional[str] = None):
        self.parser_type = parser_type
        self.file_path = file_path
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['parser_type'] = self.parser_type
        result['file_path'] = self.file_path
        return result


class UnsupportedFormatError(ParserError):
    """不支持的文件格式"""

    def __init__(self, file_path: str, format_type: Optional[str] = None,
                 supported_formats: Optional[List[str]] = None):
        self.format_type = format_type
        self.supported_formats = supported_formats or []
        message = f"不支持的文件格式: {format_type or file_path}"
        if self.supported_formats:
            message += f"。支持的格式: {', '.join(self.supported_formats)}"
        super().__init__(message, file_path=file_path)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['format_type'] = self.format_type
        result['supported_formats'] = self.supported_formats
        return result


class YAMLParseError(ParserError):
    """YAML 解析错误"""

    def __init__(self, file_path: str, line_number: Optional[int] = None,
                 details: Optional[str] = None):
        self.line_number = line_number
        message = f"YAML 解析错误: {file_path}"
        if line_number:
            message += f" (行 {line_number})"
        super().__init__(message, parser_type='yaml', file_path=file_path, details=details)


class ExcelParseError(ParserError):
    """Excel 解析错误"""

    def __init__(self, file_path: str, sheet_name: Optional[str] = None,
                 cell_reference: Optional[str] = None, details: Optional[str] = None):
        self.sheet_name = sheet_name
        self.cell_reference = cell_reference
        message = f"Excel 解析错误: {file_path}"
        if sheet_name:
            message += f" (工作表: {sheet_name})"
        if cell_reference:
            message += f" (单元格: {cell_reference})"
        super().__init__(message, parser_type='excel', file_path=file_path, details=details)


# =============================================================================
# 台账加载器相关异常
# =============================================================================

class LedgerLoaderError(InspectionIndexerError):
    """台账加载器异常基类"""

    def __init__(self, message: str, ledger_type: Optional[str] = None,
                 file_path: Optional[str] = None, details: Optional[str] = None):
        self.ledger_type = ledger_type
        self.file_path = file_path
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['ledger_type'] = self.ledger_type
        result['file_path'] = self.file_path
        return result


class UnsupportedLedgerTypeError(LedgerLoaderError):
    """不支持的台账类型"""

    def __init__(self, ledger_type: str, supported_types: Optional[List[str]] = None):
        self.supported_types = supported_types or []
        message = f"不支持的台账类型: {ledger_type}"
        if self.supported_types:
            message += f"。支持的类型: {', '.join(self.supported_types)}"
        super().__init__(message, ledger_type=ledger_type)


class LedgerLoadError(LedgerLoaderError):
    """台账加载错误"""

    def __init__(self, ledger_type: str, file_path: str, details: Optional[str] = None):
        message = f"加载台账失败: {ledger_type}"
        super().__init__(message, ledger_type=ledger_type, file_path=file_path, details=details)


class LedgerValidationError(LedgerLoaderError):
    """台账验证错误"""

    def __init__(self, ledger_type: str, file_path: str, errors: List[str]):
        self.validation_errors = errors
        details = "\n".join(f"  - {e}" for e in errors)
        super().__init__(f"台账验证失败: {ledger_type}", ledger_type=ledger_type,
                        file_path=file_path, details=details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['validation_errors'] = self.validation_errors
        return result


# =============================================================================
# 索引引擎相关异常
# =============================================================================

class IndexEngineError(InspectionIndexerError):
    """索引引擎异常基类"""

    def __init__(self, message: str, item_id: Optional[str] = None,
                 details: Optional[str] = None):
        self.item_id = item_id
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['item_id'] = self.item_id
        return result


class NoDataError(IndexEngineError):
    """数据为空，无法执行索引"""

    def __init__(self, message: str = "没有可索引的数据"):
        super().__init__(message)


class MatchError(IndexEngineError):
    """匹配错误"""

    def __init__(self, item_id: str, match_criteria: Optional[str] = None,
                 details: Optional[str] = None):
        self.match_criteria = match_criteria
        message = f"匹配失败: {item_id}"
        if match_criteria:
            message += f" (条件: {match_criteria})"
        super().__init__(message, item_id=item_id, details=details)


# =============================================================================
# 报告生成相关异常
# =============================================================================

class ReportGeneratorError(InspectionIndexerError):
    """报告生成器异常基类"""

    def __init__(self, message: str, output_path: Optional[str] = None,
                 details: Optional[str] = None):
        self.output_path = output_path
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['output_path'] = self.output_path
        return result


class ExcelExportError(ReportGeneratorError):
    """Excel 导出错误"""

    def __init__(self, output_path: str, details: Optional[str] = None):
        super().__init__(f"Excel 导出失败: {output_path}", output_path=output_path, details=details)


class ReportTemplateError(ReportGeneratorError):
    """报告模板错误"""

    def __init__(self, template_name: str, details: Optional[str] = None):
        self.template_name = template_name
        super().__init__(f"报告模板错误: {template_name}", details=details)


# =============================================================================
# CLI 相关异常
# =============================================================================

class CLIError(InspectionIndexerError):
    """CLI 异常"""

    def __init__(self, message: str, exit_code: int = 1, details: Optional[str] = None):
        self.exit_code = exit_code
        super().__init__(message, details)

    def to_dict(self) -> dict:
        result = super().to_dict()
        result['exit_code'] = self.exit_code
        return result


class InvalidArgumentError(CLIError):
    """无效参数"""

    def __init__(self, argument_name: str, argument_value: Any, message: Optional[str] = None):
        self.argument_name = argument_name
        self.argument_value = argument_value
        if not message:
            message = f"无效参数: {argument_name}={argument_value}"
        super().__init__(message)


class MissingArgumentError(CLIError):
    """缺少必需参数"""

    def __init__(self, argument_name: str, message: Optional[str] = None):
        self.argument_name = argument_name
        if not message:
            message = f"缺少必需参数: {argument_name}"
        super().__init__(message)


# =============================================================================
# 异常处理工具函数
# =============================================================================

def get_error_message(error: Exception, verbose: bool = False) -> str:
    """
    获取错误的用户友好消息

    Args:
        error: 异常对象
        verbose: 是否显示详细信息

    Returns:
        错误消息字符串
    """
    if isinstance(error, InspectionIndexerError):
        if verbose and error.details:
            return str(error)
        return error.message
    return str(error)


def get_error_details(error: Exception) -> Optional[str]:
    """
    获取错误的详细信息

    Args:
        error: 异常对象

    Returns:
        详细信息字符串，如果没有则返回 None
    """
    if isinstance(error, InspectionIndexerError):
        return error.details
    return None


def error_to_dict(error: Exception) -> dict:
    """
    将异常转换为字典

    Args:
        error: 异常对象

    Returns:
        异常信息字典
    """
    if isinstance(error, InspectionIndexerError):
        return error.to_dict()

    return {
        'error_type': error.__class__.__name__,
        'message': str(error),
        'details': None
    }
