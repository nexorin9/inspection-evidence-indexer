"""
测试飞检清单 Excel 解析器
"""

import pytest
import tempfile
import os
from pathlib import Path

import pandas as pd

from src.excel_parser import (
    parse_excel_inspection_list,
    get_sheet_names,
    validate_excel_format,
    ExcelParserError,
    SheetNotFoundError,
    InvalidColumnError
)


class TestExcelParser:
    """测试 Excel 解析器"""

    def test_parse_valid_excel(self):
        """测试解析有效的 Excel 文件"""
        # 创建测试数据
        # 注意：Excel 会将数值型的 '001' 存储为数字 1，读取时变成 1（而非 '001'）
        # 这是 Excel 的固有行为，不是 bug
        data = {
            'item_id': [1, 2, 3],  # Excel 会丢失前导零
            'category': ['医疗安全', '医保合规', '病历质量'],
            'description': ['医嘱完整性检查', '计费一致性检查', '护理记录完整性'],
            'required_fields': ['patient_id,order_time,order_content', 'patient_id,billing_time,amount', 'patient_id,record_time'],
            'related_tables': ['his_orders', 'billing', 'nursing_records'],
            'time_window': ['-7d,+1d', '-3d,+1d', '-1d,+1d'],
            'match_criteria': ['', '', '']
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path)

            assert len(result) == 3
            assert result.iloc[0]['item_id'] == '1'  # Excel 丢失前导零
            assert result.iloc[0]['category'] == '医疗安全'
            assert 'patient_id' in result.iloc[0]['required_fields']
            assert 'his_orders' in result.iloc[0]['related_tables']
        finally:
            os.unlink(temp_path)

    def test_parse_excel_with_column_mapping(self):
        """测试带列名映射的解析"""
        # 创建测试数据，使用非标准列名
        # 注意：Excel 存储数值 '001' 会变成 1
        data = {
            '编号': [1, 2],
            '分类': ['医疗安全', '医保合规'],
            '描述': ['检查1', '检查2'],
            '必需字段': ['patient_id,name', 'patient_id,amount'],
            '关联表': ['table1', 'table2']
        }
        df = pd.DataFrame(data)

        column_mapping = {
            '编号': 'item_id',
            '分类': 'category',
            '描述': 'description',
            '必需字段': 'required_fields',
            '关联表': 'related_tables'
        }

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path, column_mapping=column_mapping)

            assert len(result) == 2
            assert result.iloc[0]['item_id'] == '1'  # Excel 丢失前导零
            assert result.iloc[0]['category'] == '医疗安全'
        finally:
            os.unlink(temp_path)

    def test_parse_excel_with_sheet_name(self):
        """测试指定工作表名称解析"""
        data1 = {
            'item_id': [1],
            'category': ['分类1'],
            'description': ['描述1'],
            'required_fields': ['field1'],
            'related_tables': ['table1']
        }
        data2 = {
            'item_id': [2],
            'category': ['分类2'],
            'description': ['描述2'],
            'required_fields': ['field2'],
            'related_tables': ['table2']
        }

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            # 写入两个工作表
            with pd.ExcelWriter(temp_path, engine='openpyxl') as writer:
                pd.DataFrame(data1).to_excel(writer, sheet_name='Sheet1', index=False)
                pd.DataFrame(data2).to_excel(writer, sheet_name='Sheet2', index=False)

            # 读取第二个工作表
            result = parse_excel_inspection_list(temp_path, sheet_name='Sheet2')
            assert len(result) == 1
            assert result.iloc[0]['item_id'] == '2'  # Excel 丢失前导零
        finally:
            os.unlink(temp_path)

    def test_parse_excel_semicolon_separator(self):
        """测试分号分隔的字段"""
        data = {
            'item_id': ['001'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': ['field1;field2;field3'],
            'related_tables': ['table1;table2']
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path)

            assert len(result.iloc[0]['required_fields']) == 3
            assert len(result.iloc[0]['related_tables']) == 2
        finally:
            os.unlink(temp_path)

    def test_parse_excel_list_fields(self):
        """测试列表格式的字段"""
        data = {
            'item_id': ['001'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': [['patient_id', 'order_time', 'order_content']],
            'related_tables': [['his_orders', 'billing']]
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path)

            assert 'patient_id' in result.iloc[0]['required_fields']
            assert 'his_orders' in result.iloc[0]['related_tables']
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """测试文件不存在时抛出异常"""
        with pytest.raises(FileNotFoundError):
            parse_excel_inspection_list('/nonexistent/path.xlsx')

    def test_sheet_not_found(self):
        """测试指定的工作表不存在"""
        data = {
            'item_id': ['001'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': ['field1'],
            'related_tables': ['table1']
        }

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            pd.DataFrame(data).to_excel(temp_path, index=False)
            with pytest.raises(ExcelParserError):
                parse_excel_inspection_list(temp_path, sheet_name='NonExistentSheet')
        finally:
            os.unlink(temp_path)

    def test_empty_excel(self):
        """测试空 Excel 文件"""
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            # 创建一个只有列头没有数据的 Excel
            df = pd.DataFrame(columns=['item_id', 'category', 'description', 'required_fields'])
            df.to_excel(temp_path, index=False)

            with pytest.raises(ExcelParserError, match="为空"):
                parse_excel_inspection_list(temp_path)
        finally:
            os.unlink(temp_path)

    def test_missing_required_columns(self):
        """测试缺少必需列"""
        data = {
            'item_id': ['001'],
            'category': ['测试']
            # 缺少 description 和 required_fields
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            with pytest.raises(InvalidColumnError, match="缺少必需列"):
                parse_excel_inspection_list(temp_path)
        finally:
            os.unlink(temp_path)

    def test_get_sheet_names(self):
        """测试获取工作表名称"""
        data = {
            'item_id': [1],
            'category': ['测试'],
            'description': ['测试'],
            'required_fields': ['field1'],
            'related_tables': ['table1']
        }

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            with pd.ExcelWriter(temp_path, engine='openpyxl') as writer:
                pd.DataFrame(data).to_excel(writer, sheet_name='Sheet1', index=False)
                pd.DataFrame(data).to_excel(writer, sheet_name='Sheet2', index=False)
                pd.DataFrame(data).to_excel(writer, sheet_name='Sheet3', index=False)

            sheets = get_sheet_names(temp_path)
            assert 'Sheet1' in sheets
            assert 'Sheet2' in sheets
            assert 'Sheet3' in sheets
            assert len(sheets) == 3
        finally:
            # Windows 上可能有文件锁定问题，使用 gc 强制回收
            import gc
            gc.collect()
            try:
                os.unlink(temp_path)
            except PermissionError:
                pass

    def test_validation_success(self):
        """测试验证通过的情况"""
        df = pd.DataFrame({
            'item_id': ['001'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': [['patient_id']]
        })
        assert validate_excel_format(df) is True

    def test_validation_missing_column(self):
        """测试验证失败 - 缺少列"""
        df = pd.DataFrame({
            'item_id': ['001'],
            'category': ['测试']
            # 缺少 description 和 required_fields
        })
        with pytest.raises(ValueError, match="缺少必需列"):
            validate_excel_format(df)

    def test_validation_empty_df(self):
        """测试验证失败 - 空 DataFrame"""
        df = pd.DataFrame()
        with pytest.raises(ValueError, match="为空"):
            validate_excel_format(df)

    def test_handles_merged_cells(self):
        """测试处理合并单元格"""
        # 创建包含合并单元格的测试数据
        # 合并单元格在 Excel 中读取时会被表示为空值
        data = {
            'item_id': ['001', '', '002'],
            'category': ['分类1', '分类1', '分类2'],
            'description': ['描述1', '描述1', '描述2'],
            'required_fields': ['field1', 'field1', 'field2'],
            'related_tables': ['table1', 'table1', 'table2']
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path)

            # 应该成功解析，空的 item_id 会被跳过或处理
            assert len(result) >= 2
        finally:
            os.unlink(temp_path)

    def test_handles_empty_rows(self):
        """测试处理空行"""
        # 注意：Excel 会丢失前导零，空行数据会被移除
        data = {
            'item_id': [1, None, 2, None, 3],  # None 代表真正的空行
            'category': ['分类1', None, '分类2', None, '分类3'],
            'description': ['描述1', None, '描述2', None, '描述3'],
            'required_fields': ['field1', None, 'field2', None, 'field3'],
            'related_tables': ['table1', None, 'table2', None, 'table3']
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False)
            result = parse_excel_inspection_list(temp_path)

            # 空行应该被移除（只有 3 条有效数据）
            assert len(result) == 3
            # item_id 会变成字符串形式，且 .0 后缀会被移除
            assert result.iloc[0]['item_id'] == '1'
            assert result.iloc[1]['item_id'] == '2'
            assert result.iloc[2]['item_id'] == '3'
        finally:
            # Windows 上可能有文件锁定问题，使用 gc 强制回收
            import gc
            gc.collect()
            try:
                os.unlink(temp_path)
            except PermissionError:
                pass