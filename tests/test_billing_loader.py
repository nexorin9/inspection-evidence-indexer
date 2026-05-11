"""
计费台账加载器单元测试
"""

import os
import tempfile
from pathlib import Path
import pytest
import pandas as pd

from src.billing_loader import BillingLoader
from src.ledger_loader import (
    LedgerLoaderError,
    FileNotFoundError,
    FormatError,
    ValidationError,
)


class TestBillingLoader:
    """BillingLoader 测试类"""

    def setup_method(self):
        """每个测试方法前执行"""
        self.loader = BillingLoader()
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        """每个测试方法后执行"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    # ==================== 基础功能测试 ====================

    def test_get_supported_extensions(self):
        """测试获取支持的扩展名"""
        extensions = self.loader.get_supported_extensions()
        assert '.csv' in extensions
        assert '.xlsx' in extensions
        assert '.xls' in extensions

    def test_load_csv_file(self):
        """测试加载 CSV 文件"""
        # 创建测试 CSV 文件
        csv_path = os.path.join(self.temp_dir, 'test_billing.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01 10:00:00', '2024-01-02 11:00:00', '2024-01-03 12:00:00'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        # 加载文件
        result = self.loader.load(csv_path)

        assert len(result) == 3
        assert 'patient_id' in result.columns
        assert 'billing_time' in result.columns
        assert 'item_name' in result.columns
        assert 'amount' in result.columns

    def test_load_excel_file(self):
        """测试加载 Excel 文件"""
        # 创建测试 Excel 文件
        excel_path = os.path.join(self.temp_dir, 'test_billing.xlsx')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02'],
            '项目名称': ['检验费', '检查费'],
            '金额': [100.0, 200.0],
        })
        df.to_excel(excel_path, index=False)

        # 加载文件
        result = self.loader.load(excel_path)

        assert len(result) == 2
        assert 'patient_id' in result.columns

    def test_field_mapping(self):
        """测试字段映射"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'test_mapping.csv')
        df = pd.DataFrame({
            'PatientID': ['P001'],
            'BillingTime': ['2024-01-01'],
            'ItemName': ['检验费'],
            'Amount': [100.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        # 加载文件
        result = self.loader.load(csv_path)

        assert 'patient_id' in result.columns
        assert 'billing_time' in result.columns
        assert 'item_name' in result.columns
        assert 'amount' in result.columns

    def test_custom_field_mapping(self):
        """测试自定义字段映射"""
        # 创建测试文件（使用非标准字段名）
        csv_path = os.path.join(self.temp_dir, 'test_custom.csv')
        df = pd.DataFrame({
            'custom_patient': ['P001'],
            'custom_time': ['2024-01-01'],
            'custom_item': ['检验费'],
            'custom_amount': [100.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        # 使用自定义映射
        custom_mapping = {
            'custom_patient': 'patient_id',
            'custom_time': 'billing_time',
            'custom_item': 'item_name',
            'custom_amount': 'amount',
        }
        loader = BillingLoader(field_mapping=custom_mapping)
        result = loader.load(csv_path)

        assert 'patient_id' in result.columns
        assert 'billing_time' in result.columns

    # ==================== 异常处理测试 ====================

    def test_file_not_found(self):
        """测试文件不存在异常"""
        with pytest.raises(FileNotFoundError) as exc_info:
            self.loader.load('/nonexistent/path/billing.csv')
        assert '文件不存在' in str(exc_info.value)

    def test_unsupported_format(self):
        """测试不支持的格式"""
        # 创建不支持的格式文件
        txt_path = os.path.join(self.temp_dir, 'test.txt')
        with open(txt_path, 'w') as f:
            f.write('some content')

        with pytest.raises(FormatError) as exc_info:
            self.loader.load(txt_path)
        assert '不支持的文件格式' in str(exc_info.value)

    def test_empty_file(self):
        """测试空文件"""
        # 创建空 CSV 文件（只有表头）
        csv_path = os.path.join(self.temp_dir, 'empty.csv')
        df = pd.DataFrame({
            '患者ID': [],
            '计费时间': [],
            '项目名称': [],
            '金额': [],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        with pytest.raises(ValidationError) as exc_info:
            self.loader.load(csv_path)
        assert '数据为空' in str(exc_info.value)

    def test_missing_required_fields(self):
        """测试缺少必需字段"""
        # 创建缺少必需字段的文件
        csv_path = os.path.join(self.temp_dir, 'missing_fields.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '项目名称': ['检验费'],
            # 缺少计费时间和金额
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        with pytest.raises(ValidationError) as exc_info:
            self.loader.load(csv_path)
        assert '缺少必需字段' in str(exc_info.value)

    def test_format_error_invalid_csv(self):
        """测试格式错误的 CSV"""
        # 创建格式错误的文件
        csv_path = os.path.join(self.temp_dir, 'invalid.csv')
        with open(csv_path, 'w') as f:
            f.write('invalid,csv\ndata\n"unclosed quote')

        # pandas 可能会读取成功（取决于错误处理），所以这里主要测试不会崩溃
        try:
            self.loader.load(csv_path)
        except (FormatError, ValidationError):
            pass  # 预期的异常

    # ==================== 过滤功能测试 ====================

    def test_filter_by_time_range(self):
        """测试按时间范围过滤"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'time_filter.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01', '2024-01-15', '2024-01-31'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        # 过滤时间范围
        result = self.loader.filter_by_time_range(
            start_time='2024-01-10',
            end_time='2024-01-20'
        )

        assert len(result) == 1
        assert result.iloc[0]['patient_id'] == 'P002'

    def test_filter_by_department(self):
        """测试按科室过滤"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'dept_filter.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
            '开单科室': ['内科', '外科', '内科'],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.filter_by_department(['内科'])

        assert len(result) == 2
        assert all(result['department'] == '内科')

    def test_filter_by_visit_type(self):
        """测试按就诊类型过滤"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'visit_filter.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
            '就诊类型': ['住院', '门诊', '住院'],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.filter_by_visit_type(['住院'])

        assert len(result) == 2
        assert all(result['visit_type'] == '住院')

    def test_filter_by_item_category(self):
        """测试按项目类别过滤"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'category_filter.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
            '项目类别': ['检验', '检查', '药品'],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.filter_by_item_category(['检验', '药品'])

        assert len(result) == 2

    def test_filter_by_amount_range(self):
        """测试按金额范围过滤"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'amount_filter.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002', 'P003'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.filter_by_amount_range(min_amount=120.0, max_amount=180.0)

        assert len(result) == 1
        assert result.iloc[0]['amount'] == 150.0

    def test_filter_without_load(self):
        """测试未加载数据时调用过滤方法"""
        with pytest.raises(LedgerLoaderError) as exc_info:
            self.loader.filter_by_time_range()
        assert '请先调用 load()' in str(exc_info.value)

    # ==================== 查询功能测试 ====================

    def test_get_patient_billing(self):
        """测试获取患者计费记录"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'patient_billing.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P001', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.get_patient_billing('P001')

        assert len(result) == 2
        assert all(result['patient_id'] == 'P001')

    def test_get_statistics(self):
        """测试获取统计信息"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'stats.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P001', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检查费', '药品费'],
            '金额': [100.0, 200.0, 150.0],
            '就诊类型': ['住院', '住院', '门诊'],
            '项目类别': ['检验', '检查', '药品'],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        stats = self.loader.get_statistics()

        assert stats['total_records'] == 3
        assert stats['unique_patients'] == 2
        assert stats['total_amount'] == 450.0
        assert stats['avg_amount'] == 150.0
        assert 'by_visit_type' in stats
        assert 'by_item_category' in stats

    def test_get_top_items_by_amount(self):
        """测试获取金额排名前N的项目"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'top_items.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P001', 'P002', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04'],
            '项目名称': ['检验费', '检验费', '检查费', '药品费'],
            '金额': [100.0, 150.0, 200.0, 300.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.get_top_items(top_n=2, by='amount')

        assert len(result) == 2
        # 药品费 300，检验费 250（100+150），检查费 200
        assert result.iloc[0]['item_name'] == '药品费'
        assert result.iloc[0]['amount'] == 300.0

    def test_get_top_items_by_quantity(self):
        """测试获取数量排名前N的项目"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'top_qty.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P001', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02', '2024-01-03'],
            '项目名称': ['检验费', '检验费', '检查费'],
            '金额': [100.0, 150.0, 200.0],
            '数量': [5, 3, 10],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        result = self.loader.get_top_items(top_n=2, by='quantity')

        assert len(result) == 2

    def test_get_top_items_invalid_by(self):
        """测试无效的排名依据"""
        csv_path = os.path.join(self.temp_dir, 'invalid_by.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01'],
            '项目名称': ['检验费'],
            '金额': [100.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        with pytest.raises(ValueError) as exc_info:
            self.loader.get_top_items(by='invalid')
        assert "必须是 'amount' 或 'quantity'" in str(exc_info.value)

    # ==================== 数据类型测试 ====================

    def test_datetime_standardization(self):
        """测试日期时间标准化"""
        # 创建测试文件
        csv_path = os.path.join(self.temp_dir, 'datetime.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01 10:30:00'],
            '项目名称': ['检验费'],
            '金额': [100.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        result = self.loader.load(csv_path)

        assert pd.api.types.is_datetime64_any_dtype(result['billing_time'])

    def test_numeric_standardization(self):
        """测试数值标准化"""
        # 创建测试文件（金额为字符串）
        csv_path = os.path.join(self.temp_dir, 'numeric.csv')
        df = pd.DataFrame({
            '患者ID': ['P001', 'P002'],
            '计费时间': ['2024-01-01', '2024-01-02'],
            '项目名称': ['检验费', '检查费'],
            '金额': ['100.5', '200.8'],
            '数量': ['5', '10'],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        result = self.loader.load(csv_path)

        assert pd.api.types.is_numeric_dtype(result['amount'])
        assert pd.api.types.is_numeric_dtype(result['quantity'])

    def test_get_data(self):
        """测试获取已加载的数据"""
        csv_path = os.path.join(self.temp_dir, 'get_data.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01'],
            '项目名称': ['检验费'],
            '金额': [100.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        data = self.loader.get_data()
        assert data is not None
        assert len(data) == 1

    def test_get_data_before_load(self):
        """测试加载前获取数据"""
        loader = BillingLoader()
        assert loader.get_data() is None

    # ==================== 边界情况测试 ====================

    def test_filter_with_missing_column(self):
        """测试过滤时缺少相关列"""
        csv_path = os.path.join(self.temp_dir, 'no_dept.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01'],
            '项目名称': ['检验费'],
            '金额': [100.0],
            # 没有 department 列
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        self.loader.load(csv_path)

        # 过滤不存在的列，应返回全部数据
        result = self.loader.filter_by_department(['内科'])
        assert len(result) == 1

    def test_large_amount_values(self):
        """测试大金额值"""
        csv_path = os.path.join(self.temp_dir, 'large.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01'],
            '项目名称': ['手术费'],
            '金额': [999999.99],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        result = self.loader.load(csv_path)

        assert result.iloc[0]['amount'] == 999999.99

    def test_special_characters_in_item_name(self):
        """测试项目名称中的特殊字符"""
        csv_path = os.path.join(self.temp_dir, 'special.csv')
        df = pd.DataFrame({
            '患者ID': ['P001'],
            '计费时间': ['2024-01-01'],
            '项目名称': ['CT检查（增强）+三维重建'],
            '金额': [500.0],
        })
        df.to_csv(csv_path, index=False, encoding='utf-8')

        result = self.loader.load(csv_path)

        assert result.iloc[0]['item_name'] == 'CT检查（增强）+三维重建'
