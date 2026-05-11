"""
测试飞检清单 YAML 解析器
"""

import pytest
import tempfile
import os
from pathlib import Path

from src.inspection_list_parser import (
    parse_yaml_inspection_list,
    load_field_mappings,
    validate_inspection_list,
    InspectionListItem
)


class TestInspectionListParser:
    """测试 InspectionListParser 类"""

    def test_parse_valid_yaml(self):
        """测试解析有效的 YAML 文件"""
        yaml_content = """
items:
  - id: "001"
    category: "医疗安全"
    description: "医嘱完整性检查"
    required_fields:
      - patient_id
      - order_time
      - order_content
    related_tables:
      - his_orders
    time_window:
      start: "-7d"
      end: "+1d"
  - id: "002"
    category: "医保合规"
    description: "计费一致性检查"
    required_fields:
      - patient_id
      - billing_time
      - amount
    related_tables:
      - billing
  - id: "003"
    category: "病历质量"
    description: "护理记录完整性"
    required_fields:
      - patient_id
      - record_time
    related_tables:
      - nursing_records
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            df = parse_yaml_inspection_list(temp_path)
            assert len(df) == 3
            assert df.iloc[0]['item_id'] == '001'
            assert df.iloc[0]['category'] == '医疗安全'
            assert 'patient_id' in df.iloc[0]['required_fields']
            assert 'his_orders' in df.iloc[0]['related_tables']
        finally:
            os.unlink(temp_path)

    def test_parse_simple_yaml_list(self):
        """测试解析简单 YAML 列表格式"""
        yaml_content = """
- id: "001"
  category: "测试分类"
  description: "测试描述"
  required_fields: patient_id
  related_tables: test_table
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            df = parse_yaml_inspection_list(temp_path)
            assert len(df) == 1
            assert df.iloc[0]['item_id'] == '001'
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """测试文件不存在时抛出异常"""
        with pytest.raises(FileNotFoundError):
            parse_yaml_inspection_list('/nonexistent/path.yaml')

    def test_empty_yaml(self):
        """测试空 YAML 文件抛出异常"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write('')
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="为空"):
                parse_yaml_inspection_list(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validation_success(self):
        """测试验证通过的情况"""
        import pandas as pd
        df = pd.DataFrame({
            'item_id': ['001'],
            'category': ['测试'],
            'description': ['测试描述'],
            'required_fields': [['patient_id']]
        })
        assert validate_inspection_list(df) is True

    def test_validation_missing_column(self):
        """测试验证失败 - 缺少列"""
        import pandas as pd
        df = pd.DataFrame({
            'item_id': ['001'],
            'category': ['测试']
            # 缺少 description 和 required_fields
        })
        with pytest.raises(ValueError, match="缺少必需列"):
            validate_inspection_list(df)

    def test_validation_empty_df(self):
        """测试验证失败 - 空 DataFrame"""
        import pandas as pd
        df = pd.DataFrame()
        with pytest.raises(ValueError, match="为空"):
            validate_inspection_list(df)

    def test_inspection_list_item_to_dict(self):
        """测试 InspectionListItem 转换为字典"""
        item = InspectionListItem(
            item_id='001',
            category='测试',
            description='测试描述',
            required_fields=['field1', 'field2'],
            related_tables=['table1'],
            time_window={'start': '-7d'},
            match_criteria={'exact_match': True}
        )
        d = item.to_dict()
        assert d['item_id'] == '001'
        assert d['category'] == '测试'
        assert len(d['required_fields']) == 2
        assert d['time_window']['start'] == '-7d'


class TestFieldMappings:
    """测试字段映射加载"""

    def test_load_field_mappings(self):
        """测试加载字段映射配置"""
        config_content = """
field_mappings:
  patient_id: patient_id
  order_time: order_time
  his_patient_id: patient_id
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(config_content)
            temp_path = f.name

        try:
            mappings = load_field_mappings(temp_path)
            assert 'patient_id' in mappings
            assert 'his_patient_id' in mappings
        finally:
            os.unlink(temp_path)

    def test_load_nonexistent_config(self):
        """测试加载不存在的配置文件"""
        mappings = load_field_mappings('/nonexistent/config.yaml')
        assert mappings == {}