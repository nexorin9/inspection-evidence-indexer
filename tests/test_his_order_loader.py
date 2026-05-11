"""
HIS 医嘱台账加载器单元测试
"""

import pytest
import pandas as pd
import tempfile
import os
from pathlib import Path
import sys

# 添加 src 目录到路径
src_path = Path(__file__).parent.parent / 'src'
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from ledger_loader import (
    BaseLedgerLoader,
    HisOrderLoader,
    LedgerLoaderError,
    FileNotFoundError,
    FormatError,
    ValidationError,
)


class TestHisOrderLoader:
    """HIS 医嘱加载器测试"""

    @pytest.fixture
    def sample_csv_data(self):
        """创建示例 CSV 数据"""
        return """患者ID,患者姓名,医嘱时间,医嘱内容,开单科室,医嘱类型,开单医生
P001,张三,2024-01-15 08:30:00,阿莫西林胶囊,内科,长期,李医生
P001,张三,2024-01-15 09:00:00,血常规检验,检验科,临时,李医生
P002,李四,2024-01-15 10:00:00,头孢克肟片,外科,长期,王医生
P003,王五,2024-01-15 11:00:00,CT检查,放射科,临时,赵医生"""

    @pytest.fixture
    def sample_excel_data(self):
        """创建示例 DataFrame 数据"""
        return pd.DataFrame({
            'PatientID': ['P001', 'P002', 'P003'],
            'PatientName': ['张三', '李四', '王五'],
            'OrderTime': pd.to_datetime(['2024-01-15 08:30:00', '2024-01-15 09:00:00', '2024-01-15 10:00:00']),
            'OrderContent': ['阿莫西林胶囊', '头孢克肟片', 'CT检查'],
            'Department': ['内科', '外科', '放射科'],
            'OrderType': ['长期', '长期', '临时'],
            'DoctorName': ['李医生', '王医生', '赵医生'],
        })

    def test_load_csv_success(self, sample_csv_data):
        """测试成功加载 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            df = loader.load(temp_path)

            assert len(df) == 4
            assert 'patient_id' in df.columns
            assert 'order_time' in df.columns
            assert 'order_content' in df.columns
            assert df['patient_id'].iloc[0] == 'P001'
        finally:
            os.unlink(temp_path)

    def test_load_excel_success(self, sample_excel_data):
        """测试成功加载 Excel 文件"""
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            sample_excel_data.to_excel(temp_path, index=False)

            loader = HisOrderLoader()
            df = loader.load(temp_path)

            assert len(df) == 3
            assert 'patient_id' in df.columns
            assert 'patient_name' in df.columns
            assert df['patient_id'].iloc[0] == 'P001'
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """测试文件不存在异常"""
        loader = HisOrderLoader()
        with pytest.raises(FileNotFoundError):
            loader.load('/nonexistent/path/file.csv')

    def test_unsupported_format(self):
        """测试不支持的文件格式"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            f.write(b'some text')
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            with pytest.raises(FormatError):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_missing_required_fields(self):
        """测试缺少必需字段"""
        # 缺少 order_content 字段
        data = """患者ID,患者姓名,医嘱时间
P001,张三,2024-01-15 08:30:00"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            with pytest.raises(ValidationError):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_field_mapping(self):
        """测试字段映射功能"""
        # 使用自定义字段名
        data = """病历号,姓名,开嘱时间,项目名称
P001,张三,2024-01-15 08:30:00,阿莫西林胶囊"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            df = loader.load(temp_path)

            assert 'patient_id' in df.columns
            assert 'patient_name' in df.columns
            assert 'order_time' in df.columns
            assert 'order_content' in df.columns
        finally:
            os.unlink(temp_path)

    def test_custom_field_mapping(self):
        """测试自定义字段映射"""
        data = """custom_id,custom_name,custom_time,custom_content
P001,张三,2024-01-15 08:30:00,阿莫西林胶囊"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(data)
            temp_path = f.name

        try:
            custom_mapping = {
                'custom_id': 'patient_id',
                'custom_name': 'patient_name',
                'custom_time': 'order_time',
                'custom_content': 'order_content',
            }
            loader = HisOrderLoader(field_mapping=custom_mapping)
            df = loader.load(temp_path)

            assert 'patient_id' in df.columns
            assert 'patient_name' in df.columns
        finally:
            os.unlink(temp_path)

    def test_filter_by_time_range(self, sample_csv_data):
        """测试按时间范围过滤"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            filtered = loader.filter_by_time_range(
                start_time='2024-01-15 09:00:00',
                end_time='2024-01-15 10:30:00'
            )

            assert len(filtered) == 2  # 09:00 和 10:00 的记录
        finally:
            os.unlink(temp_path)

    def test_filter_by_department(self, sample_csv_data):
        """测试按科室过滤"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            filtered = loader.filter_by_department(['内科', '外科'])

            # 内科 1 条 + 外科 1 条 = 2 条
            assert len(filtered) == 2
        finally:
            os.unlink(temp_path)

    def test_filter_by_order_type(self, sample_csv_data):
        """测试按医嘱类型过滤"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            filtered = loader.filter_by_order_type(['长期'])

            assert len(filtered) == 2  # 2 条长期医嘱
        finally:
            os.unlink(temp_path)

    def test_get_patient_orders(self, sample_csv_data):
        """测试获取指定患者的医嘱"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            patient_orders = loader.get_patient_orders('P001')

            assert len(patient_orders) == 2
            assert all(patient_orders['patient_id'] == 'P001')
        finally:
            os.unlink(temp_path)

    def test_get_statistics(self, sample_csv_data):
        """测试获取统计信息"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            stats = loader.get_statistics()

            assert stats['total_orders'] == 4
            assert stats['unique_patients'] == 3
            assert 'by_department' in stats
            assert 'by_order_type' in stats
        finally:
            os.unlink(temp_path)

    def test_get_data(self, sample_csv_data):
        """测试获取已加载的数据"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(sample_csv_data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            loader.load(temp_path)

            data = loader.get_data()

            assert data is not None
            assert len(data) == 4
        finally:
            os.unlink(temp_path)

    def test_get_data_before_load(self):
        """测试加载前获取数据"""
        loader = HisOrderLoader()
        data = loader.get_data()

        assert data is None

    def test_operations_before_load(self):
        """测试加载前执行操作"""
        loader = HisOrderLoader()

        with pytest.raises(LedgerLoaderError):
            loader.filter_by_time_range()

        with pytest.raises(LedgerLoaderError):
            loader.filter_by_department(['内科'])

        with pytest.raises(LedgerLoaderError):
            loader.get_patient_orders('P001')

        with pytest.raises(LedgerLoaderError):
            loader.get_statistics()

    def test_get_supported_extensions(self):
        """测试获取支持的扩展名"""
        loader = HisOrderLoader()
        extensions = loader.get_supported_extensions()

        assert '.csv' in extensions
        assert '.xlsx' in extensions
        assert '.xls' in extensions

    def test_datetime_standardization(self):
        """测试日期时间标准化"""
        data = """患者ID,医嘱时间,医嘱内容
P001,2024-01-15 08:30:00,阿莫西林胶囊
P002,2024/01/15 09:00:00,头孢克肟片"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            df = loader.load(temp_path)

            assert pd.api.types.is_datetime64_any_dtype(df['order_time'])
        finally:
            os.unlink(temp_path)

    def test_empty_file(self):
        """测试空文件（只有表头）"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("患者ID,患者姓名,医嘱时间,医嘱内容\n")  # 只有表头
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            with pytest.raises(ValidationError):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_chinese_encoding(self):
        """测试中文编码"""
        data = "患者ID,患者姓名,医嘱时间,医嘱内容\nP001,张三,2024-01-15,阿莫西林胶囊"

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(data)
            temp_path = f.name

        try:
            loader = HisOrderLoader()
            df = loader.load(temp_path)

            assert df['patient_name'].iloc[0] == '张三'
            assert df['order_content'].iloc[0] == '阿莫西林胶囊'
        finally:
            os.unlink(temp_path)


class TestBaseLedgerLoader:
    """基类测试"""

    def test_cannot_instantiate_abstract_class(self):
        """测试不能直接实例化抽象类"""
        with pytest.raises(TypeError):
            BaseLedgerLoader()