"""
解析器工厂单元测试
测试 parse_inspection_list 的统一入口和自动格式识别功能
"""

import pytest
import pandas as pd
from pathlib import Path
import tempfile
import os
import sys

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from parser_factory import (
    parse_inspection_list,
    _detect_format,
    get_supported_formats,
    is_supported_format,
    UnsupportedFormatError,
    FileNotFoundError,
    ParseError
)


class TestDetectFormat:
    """测试格式检测功能"""

    def test_detect_yaml_format(self):
        """测试检测 YAML 格式"""
        assert _detect_format('test.yaml') == 'yaml'
        assert _detect_format('test.yml') == 'yaml'
        assert _detect_format(Path('/path/to/test.YAML')) == 'yaml'

    def test_detect_excel_format(self):
        """测试检测 Excel 格式"""
        assert _detect_format('test.xlsx') == 'excel'
        assert _detect_format('test.xls') == 'excel'
        assert _detect_format(Path('/path/to/test.XLSX')) == 'excel'

    def test_detect_unsupported_format(self):
        """测试检测不支持的格式"""
        with pytest.raises(UnsupportedFormatError):
            _detect_format('test.txt')
        with pytest.raises(UnsupportedFormatError):
            _detect_format('test.csv')
        with pytest.raises(UnsupportedFormatError):
            _detect_format('test.json')


class TestParseInspectionList:
    """测试统一解析入口"""

    def test_parse_yaml_file(self, tmp_path):
        """测试解析 YAML 文件"""
        yaml_content = """
items:
  - id: "1"
    category: "病历书写"
    description: "入院记录是否在24小时内完成"
    required_fields: ["admission_time", "record_time"]
    related_tables: ["emr_admission"]
  - id: "2"
    category: "医嘱执行"
    description: "长期医嘱是否有停止时间"
    required_fields: ["order_time", "stop_time"]
    related_tables: ["his_orders"]
"""
        yaml_file = tmp_path / "inspection.yaml"
        yaml_file.write_text(yaml_content, encoding='utf-8')

        df = parse_inspection_list(yaml_file)

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'item_id' in df.columns
        assert 'category' in df.columns
        assert 'description' in df.columns
        assert df.iloc[0]['item_id'] == '1'
        assert df.iloc[0]['category'] == '病历书写'

    def test_parse_excel_file(self, tmp_path):
        """测试解析 Excel 文件"""
        # 创建测试数据
        data = {
            'item_id': ['1', '2', '3'],
            'category': ['病历书写', '医嘱执行', '费用管理'],
            'description': ['测试1', '测试2', '测试3'],
            'required_fields': ['field1', 'field2', 'field3'],
            'related_tables': ['table1', 'table2', 'table3']
        }
        df_input = pd.DataFrame(data)

        excel_file = tmp_path / "inspection.xlsx"
        df_input.to_excel(excel_file, index=False)

        df = parse_inspection_list(excel_file)

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert 'item_id' in df.columns
        assert 'category' in df.columns

    def test_file_not_found(self):
        """测试文件不存在时的异常"""
        with pytest.raises(FileNotFoundError):
            parse_inspection_list('non_existent_file.yaml')

    def test_unsupported_format(self, tmp_path):
        """测试不支持的文件格式"""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("test content")

        with pytest.raises(UnsupportedFormatError):
            parse_inspection_list(txt_file)

    def test_excel_with_sheet_name(self, tmp_path):
        """测试指定 Excel 工作表"""
        # 创建多工作表的 Excel 文件
        data1 = {
            'item_id': ['1'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': ['field1'],
            'related_tables': ['table1']
        }
        data2 = {
            'item_id': ['2'],
            'category': ['测试2'],
            'description': ['测试描述2'],
            'required_fields': ['field2'],
            'related_tables': ['table2']
        }

        excel_file = tmp_path / "multi_sheet.xlsx"
        with pd.ExcelWriter(excel_file) as writer:
            pd.DataFrame(data1).to_excel(writer, sheet_name='Sheet1', index=False)
            pd.DataFrame(data2).to_excel(writer, sheet_name='Sheet2', index=False)

        # 读取第一个工作表
        df1 = parse_inspection_list(excel_file, sheet_name='Sheet1')
        assert len(df1) == 1
        assert df1.iloc[0]['item_id'] == '1'

        # 读取第二个工作表
        df2 = parse_inspection_list(excel_file, sheet_name='Sheet2')
        assert len(df2) == 1
        assert df2.iloc[0]['item_id'] == '2'

    def test_excel_with_column_mapping(self, tmp_path):
        """测试 Excel 列名映射"""
        # 使用非标准列名
        data = {
            '序号': ['1', '2'],
            '类别': ['病历', '医嘱'],
            '描述': ['测试1', '测试2'],
            '必需字段': ['f1', 'f2'],
            '关联表': ['t1', 't2']
        }
        df_input = pd.DataFrame(data)

        excel_file = tmp_path / "mapped.xlsx"
        df_input.to_excel(excel_file, index=False)

        column_mapping = {
            '序号': 'item_id',
            '类别': 'category',
            '描述': 'description',
            '必需字段': 'required_fields',
            '关联表': 'related_tables'
        }

        df = parse_inspection_list(excel_file, column_mapping=column_mapping)

        assert 'item_id' in df.columns
        assert 'category' in df.columns
        assert df.iloc[0]['item_id'] == '1'
        assert df.iloc[0]['category'] == '病历'


class TestUtilityFunctions:
    """测试工具函数"""

    def test_get_supported_formats(self):
        """测试获取支持的格式列表"""
        formats = get_supported_formats()

        assert 'yaml' in formats
        assert 'excel' in formats
        assert '.yaml' in formats['yaml']
        assert '.yml' in formats['yaml']
        assert '.xlsx' in formats['excel']
        assert '.xls' in formats['excel']

    def test_is_supported_format(self):
        """测试格式支持检查"""
        assert is_supported_format('test.yaml') is True
        assert is_supported_format('test.yml') is True
        assert is_supported_format('test.xlsx') is True
        assert is_supported_format('test.xls') is True
        assert is_supported_format('test.txt') is False
        assert is_supported_format('test.csv') is False
        assert is_supported_format('test.json') is False

    def test_is_supported_format_with_path(self, tmp_path):
        """测试使用 Path 对象的格式支持检查"""
        yaml_file = tmp_path / "test.yaml"
        yaml_file.write_text("test")

        assert is_supported_format(yaml_file) is True


class TestEdgeCases:
    """测试边界情况"""

    def test_empty_yaml_file(self, tmp_path):
        """测试空 YAML 文件"""
        yaml_file = tmp_path / "empty.yaml"
        yaml_file.write_text("", encoding='utf-8')

        with pytest.raises(ParseError):
            parse_inspection_list(yaml_file)

    def test_yaml_with_invalid_format(self, tmp_path):
        """测试格式错误的 YAML 文件"""
        yaml_file = tmp_path / "invalid.yaml"
        yaml_file.write_text("invalid: yaml: content: [", encoding='utf-8')

        with pytest.raises(ParseError):
            parse_inspection_list(yaml_file)

    def test_excel_with_header_row(self, tmp_path):
        """测试指定表头行的 Excel 文件"""
        # 创建带空行的 Excel（表头在第2行）
        import openpyxl
        excel_file = tmp_path / "header_row.xlsx"

        wb = openpyxl.Workbook()
        ws = wb.active
        ws['A1'] = '这是说明'
        ws['A2'] = 'item_id'
        ws['B2'] = 'category'
        ws['C2'] = 'description'
        ws['D2'] = 'required_fields'
        ws['E2'] = 'related_tables'
        ws['A3'] = '1'
        ws['B3'] = '测试'
        ws['C3'] = '描述'
        ws['D3'] = 'field1'
        ws['E3'] = 'table1'
        wb.save(excel_file)

        df = parse_inspection_list(excel_file, header_row=1)

        assert len(df) == 1
        assert df.iloc[0]['item_id'] == '1'

    def test_case_insensitive_extension(self, tmp_path):
        """测试大小写不敏感的文件扩展名"""
        yaml_content = """
items:
  - id: "1"
    category: "测试"
    description: "测试描述"
    required_fields: ["field1"]
    related_tables: ["table1"]
"""
        # 测试大写扩展名
        yaml_upper = tmp_path / "test.YAML"
        yaml_upper.write_text(yaml_content, encoding='utf-8')

        df = parse_inspection_list(yaml_upper)
        assert len(df) == 1

        # 测试混合大小写
        yaml_mixed = tmp_path / "test.Yaml"
        yaml_mixed.write_text(yaml_content, encoding='utf-8')

        df = parse_inspection_list(yaml_mixed)
        assert len(df) == 1
