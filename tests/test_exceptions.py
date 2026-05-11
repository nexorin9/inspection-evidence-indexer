"""
测试异常类模块
"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
src_dir = Path(__file__).parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from exceptions import (
    InspectionIndexerError,
    IOError,
    FileNotFoundError,
    FileFormatError,
    FileParseError,
    ConfigError,
    ConfigFileNotFoundError,
    ConfigParseError,
    ConfigValidationError,
    DataError,
    EmptyDataError,
    MissingFieldError,
    InvalidDataError,
    ParserError,
    UnsupportedFormatError,
    YAMLParseError,
    ExcelParseError,
    LedgerLoaderError,
    UnsupportedLedgerTypeError,
    LedgerLoadError,
    LedgerValidationError,
    IndexEngineError,
    NoDataError,
    MatchError,
    ReportGeneratorError,
    ExcelExportError,
    ReportTemplateError,
    CLIError,
    InvalidArgumentError,
    MissingArgumentError,
    get_error_message,
    get_error_details,
    error_to_dict
)


class TestInspectionIndexerError:
    """测试基础异常类"""

    def test_basic_error(self):
        """测试基本错误"""
        error = InspectionIndexerError("测试错误")
        assert str(error) == "测试错误"
        assert error.message == "测试错误"
        assert error.details is None

    def test_error_with_details(self):
        """测试带详细信息的错误"""
        error = InspectionIndexerError("测试错误", details="详细信息")
        assert str(error) == "测试错误 - 详细信息"
        assert error.message == "测试错误"
        assert error.details == "详细信息"

    def test_to_dict(self):
        """测试转换为字典"""
        error = InspectionIndexerError("测试错误", details="详细信息")
        result = error.to_dict()
        assert result['error_type'] == 'InspectionIndexerError'
        assert result['message'] == '测试错误'
        assert result['details'] == '详细信息'


class TestFileErrors:
    """测试文件相关异常"""

    def test_file_not_found_error(self):
        """测试文件不存在错误"""
        error = FileNotFoundError("/path/to/file.txt")
        assert "文件不存在" in str(error)
        assert error.file_path == "/path/to/file.txt"

    def test_file_not_found_error_custom_message(self):
        """测试自定义消息的文件不存在错误"""
        error = FileNotFoundError("/path/to/file.txt", message="自定义消息")
        assert str(error) == "自定义消息"
        assert error.file_path == "/path/to/file.txt"

    def test_file_format_error(self):
        """测试文件格式错误"""
        error = FileFormatError("/path/to/file.txt", expected_format="yaml", actual_format="json")
        assert "yaml" in str(error)
        assert "json" in str(error)
        assert error.expected_format == "yaml"
        assert error.actual_format == "json"

    def test_file_parse_error(self):
        """测试文件解析错误"""
        error = FileParseError("/path/to/file.txt", line_number=10, column="name")
        assert "行 10" in str(error)
        assert "列: name" in str(error)

    def test_file_parse_error_to_dict(self):
        """测试文件解析错误转换为字典"""
        error = FileParseError("/path/to/file.txt", line_number=10, column="name")
        result = error.to_dict()
        assert result['line_number'] == 10
        assert result['column'] == 'name'


class TestConfigErrors:
    """测试配置相关异常"""

    def test_config_error(self):
        """测试配置错误"""
        error = ConfigError("配置错误", config_path="/path/to/config.yaml", config_key="time_window")
        assert error.config_path == "/path/to/config.yaml"
        assert error.config_key == "time_window"

    def test_config_file_not_found_error(self):
        """测试配置文件不存在错误"""
        error = ConfigFileNotFoundError("/path/to/config.yaml")
        assert "配置文件不存在" in str(error)
        assert error.config_path == "/path/to/config.yaml"

    def test_config_validation_error(self):
        """测试配置验证错误"""
        errors = ["缺少字段 time_window", "字段 format 无效"]
        error = ConfigValidationError("/path/to/config.yaml", errors)
        assert "缺少字段 time_window" in str(error)
        assert error.validation_errors == errors

    def test_config_validation_error_to_dict(self):
        """测试配置验证错误转换为字典"""
        errors = ["缺少字段 time_window"]
        error = ConfigValidationError("/path/to/config.yaml", errors)
        result = error.to_dict()
        assert result['validation_errors'] == errors


class TestDataErrors:
    """测试数据相关异常"""

    def test_empty_data_error(self):
        """测试数据为空错误"""
        error = EmptyDataError("台账数据")
        assert "台账数据" in str(error)
        assert "数据为空" in str(error)

    def test_missing_field_error(self):
        """测试缺少字段错误"""
        error = MissingFieldError(["patient_id", "order_time"], data_source="his_orders")
        assert "patient_id" in str(error)
        assert "order_time" in str(error)
        assert error.missing_fields == ["patient_id", "order_time"]

    def test_invalid_data_error(self):
        """测试无效数据错误"""
        error = InvalidDataError("无效的日期格式", data_source="his_orders",
                                field_name="order_time", invalid_value="2024-13-45")
        assert error.field_name == "order_time"
        assert error.invalid_value == "2024-13-45"


class TestParserErrors:
    """测试解析器相关异常"""

    def test_unsupported_format_error(self):
        """测试不支持的格式错误"""
        error = UnsupportedFormatError("/path/to/file.txt", format_type=".txt",
                                       supported_formats=[".yaml", ".xlsx"])
        assert ".txt" in str(error)
        assert ".yaml" in str(error)
        assert ".xlsx" in str(error)

    def test_yaml_parse_error(self):
        """测试 YAML 解析错误"""
        error = YAMLParseError("/path/to/file.yaml", line_number=10, details="无效的 YAML 语法")
        assert "YAML 解析错误" in str(error)
        assert "行 10" in str(error)
        assert error.parser_type == 'yaml'

    def test_excel_parse_error(self):
        """测试 Excel 解析错误"""
        error = ExcelParseError("/path/to/file.xlsx", sheet_name="Sheet1", cell_reference="A1")
        assert "Excel 解析错误" in str(error)
        assert "Sheet1" in str(error)
        assert "A1" in str(error)


class TestLedgerErrors:
    """测试台账加载器相关异常"""

    def test_unsupported_ledger_type_error(self):
        """测试不支持的台账类型错误"""
        error = UnsupportedLedgerTypeError("unknown_type", supported_types=["his_orders", "billing"])
        assert "unknown_type" in str(error)
        assert "his_orders" in str(error)

    def test_ledger_load_error(self):
        """测试台账加载错误"""
        error = LedgerLoadError("his_orders", "/path/to/file.csv", details="文件格式错误")
        assert "his_orders" in str(error)
        assert error.ledger_type == "his_orders"

    def test_ledger_validation_error(self):
        """测试台账验证错误"""
        errors = ["缺少字段 patient_id", "缺少字段 order_time"]
        error = LedgerValidationError("his_orders", "/path/to/file.csv", errors)
        assert "台账验证失败" in str(error)
        assert error.validation_errors == errors


class TestIndexEngineErrors:
    """测试索引引擎相关异常"""

    def test_no_data_error(self):
        """测试数据为空错误"""
        error = NoDataError()
        assert "没有可索引的数据" in str(error)

    def test_no_data_error_custom_message(self):
        """测试自定义消息的数据为空错误"""
        error = NoDataError("飞检清单为空")
        assert "飞检清单为空" in str(error)

    def test_match_error(self):
        """测试匹配错误"""
        error = MatchError("item_001", match_criteria="patient_id=123", details="无匹配记录")
        assert "item_001" in str(error)
        assert "patient_id=123" in str(error)
        assert error.item_id == "item_001"


class TestReportErrors:
    """测试报告生成相关异常"""

    def test_excel_export_error(self):
        """测试 Excel 导出错误"""
        error = ExcelExportError("/path/to/report.xlsx", details="磁盘空间不足")
        assert "Excel 导出失败" in str(error)
        assert error.output_path == "/path/to/report.xlsx"

    def test_report_template_error(self):
        """测试报告模板错误"""
        error = ReportTemplateError("summary_template", details="模板文件不存在")
        assert "报告模板错误" in str(error)
        assert error.template_name == "summary_template"


class TestCLIErrors:
    """测试 CLI 相关异常"""

    def test_cli_error(self):
        """测试 CLI 错误"""
        error = CLIError("参数错误", exit_code=2)
        assert error.exit_code == 2

    def test_invalid_argument_error(self):
        """测试无效参数错误"""
        error = InvalidArgumentError("format", "pdf")
        assert "format" in str(error)
        assert error.argument_name == "format"
        assert error.argument_value == "pdf"

    def test_missing_argument_error(self):
        """测试缺少参数错误"""
        error = MissingArgumentError("inspection-list")
        assert "inspection-list" in str(error)
        assert error.argument_name == "inspection-list"


class TestUtilityFunctions:
    """测试工具函数"""

    def test_get_error_message(self):
        """测试获取错误消息"""
        error = InspectionIndexerError("测试错误", details="详细信息")
        assert get_error_message(error) == "测试错误"
        assert get_error_message(error, verbose=True) == "测试错误 - 详细信息"

    def test_get_error_message_standard_exception(self):
        """测试获取标准异常消息"""
        error = ValueError("标准异常")
        assert get_error_message(error) == "标准异常"

    def test_get_error_details(self):
        """测试获取错误详细信息"""
        error = InspectionIndexerError("测试错误", details="详细信息")
        assert get_error_details(error) == "详细信息"

    def test_get_error_details_none(self):
        """测试获取无详细信息的错误"""
        error = ValueError("标准异常")
        assert get_error_details(error) is None

    def test_error_to_dict(self):
        """测试错误转换为字典"""
        error = MissingFieldError(["patient_id", "order_time"], data_source="his_orders")
        result = error_to_dict(error)
        assert result['error_type'] == 'MissingFieldError'
        assert result['missing_fields'] == ["patient_id", "order_time"]
        assert result['data_source'] == "his_orders"

    def test_error_to_dict_standard_exception(self):
        """测试标准异常转换为字典"""
        error = ValueError("标准异常")
        result = error_to_dict(error)
        assert result['error_type'] == 'ValueError'
        assert result['message'] == '标准异常'
        assert result['details'] is None


class TestExceptionInheritance:
    """测试异常继承关系"""

    def test_file_not_found_inheritance(self):
        """测试文件不存在异常继承"""
        error = FileNotFoundError("/path/to/file.txt")
        assert isinstance(error, IOError)
        assert isinstance(error, InspectionIndexerError)

    def test_config_file_not_found_inheritance(self):
        """测试配置文件不存在异常继承"""
        error = ConfigFileNotFoundError("/path/to/config.yaml")
        assert isinstance(error, ConfigError)
        assert isinstance(error, InspectionIndexerError)

    def test_all_errors_inherit_from_base(self):
        """测试所有异常都继承自基类"""
        errors = [
            FileNotFoundError("/path"),
            FileFormatError("/path"),
            ConfigError("test"),
            DataError("test"),
            ParserError("test"),
            LedgerLoaderError("test"),
            IndexEngineError("test"),
            ReportGeneratorError("test"),
            CLIError("test")
        ]
        for error in errors:
            assert isinstance(error, InspectionIndexerError)
