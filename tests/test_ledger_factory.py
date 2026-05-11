"""
台账加载器工厂单元测试
"""

import pytest
import pandas as pd
import tempfile
import copy
from pathlib import Path

from src.ledger_factory import (
    get_ledger_loader,
    get_supported_ledger_types,
    get_ledger_type_name,
    is_supported_ledger_type,
    register_ledger_loader,
    create_loader_from_config,
    get_all_loader_info,
    LedgerFactoryError,
    UnsupportedLedgerTypeError,
    _LEDGER_REGISTRY,
    _LEDGER_TYPE_NAMES,
)
from src.ledger_loader import (
    BaseLedgerLoader,
    HisOrderLoader,
    LedgerLoaderError,
    FileNotFoundError,
    FormatError,
    ValidationError,
)


class TestGetLedgerLoader:
    """测试 get_ledger_loader 函数"""

    def test_returns_his_orders_loader(self):
        """测试返回 HIS 医嘱加载器"""
        loader = get_ledger_loader('his_orders')
        assert isinstance(loader, HisOrderLoader)
        assert isinstance(loader, BaseLedgerLoader)

    def test_returns_billing_loader(self):
        """测试返回计费加载器"""
        from src.billing_loader import BillingLoader
        loader = get_ledger_loader('billing')
        assert isinstance(loader, BillingLoader)
        assert isinstance(loader, BaseLedgerLoader)

    def test_returns_nursing_loader(self):
        """测试返回护理记录加载器"""
        from src.nursing_loader import NursingLoader
        loader = get_ledger_loader('nursing')
        assert isinstance(loader, NursingLoader)
        assert isinstance(loader, BaseLedgerLoader)

    def test_returns_lis_loader(self):
        """测试返回 LIS 加载器"""
        from src.lis_loader import LisLoader
        loader = get_ledger_loader('lis')
        assert isinstance(loader, LisLoader)
        assert isinstance(loader, BaseLedgerLoader)

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        loader1 = get_ledger_loader('HIS_ORDERS')
        loader2 = get_ledger_loader('His_Orders')
        loader3 = get_ledger_loader('his_orders')

        assert isinstance(loader1, HisOrderLoader)
        assert isinstance(loader2, HisOrderLoader)
        assert isinstance(loader3, HisOrderLoader)

    def test_with_whitespace(self):
        """测试带空格的输入"""
        loader = get_ledger_loader('  his_orders  ')
        assert isinstance(loader, HisOrderLoader)

    def test_with_field_mapping(self):
        """测试自定义字段映射"""
        custom_mapping = {'CustomID': 'patient_id'}
        loader = get_ledger_loader('his_orders', field_mapping=custom_mapping)
        assert isinstance(loader, HisOrderLoader)
        # 验证自定义映射被合并
        assert 'CustomID' in loader.field_mapping
        assert loader.field_mapping['CustomID'] == 'patient_id'

    def test_raises_for_unknown_type(self):
        """测试未知类型抛出异常"""
        with pytest.raises(UnsupportedLedgerTypeError) as exc_info:
            get_ledger_loader('unknown_type')

        assert "不支持的台账类型" in str(exc_info.value)
        assert "unknown_type" in str(exc_info.value)

    def test_raises_for_empty_type(self):
        """测试空类型抛出异常"""
        with pytest.raises(UnsupportedLedgerTypeError):
            get_ledger_loader('')

    def test_error_message_contains_supported_types(self):
        """测试错误消息包含支持的类型列表"""
        with pytest.raises(UnsupportedLedgerTypeError) as exc_info:
            get_ledger_loader('invalid')

        error_msg = str(exc_info.value)
        assert 'his_orders' in error_msg
        assert 'billing' in error_msg
        assert 'nursing' in error_msg
        assert 'lis' in error_msg


class TestGetSupportedLedgerTypes:
    """测试 get_supported_ledger_types 函数"""

    def test_returns_list(self):
        """测试返回列表"""
        types = get_supported_ledger_types()
        assert isinstance(types, list)

    def test_contains_all_types(self):
        """测试包含所有类型"""
        types = get_supported_ledger_types()
        assert 'his_orders' in types
        assert 'billing' in types
        assert 'nursing' in types
        assert 'lis' in types

    def test_has_four_types(self):
        """测试有四种类型"""
        types = get_supported_ledger_types()
        assert len(types) == 4


class TestGetLedgerTypeName:
    """测试 get_ledger_type_name 函数"""

    def test_his_orders_name(self):
        """测试 HIS 医嘱类型名称"""
        name = get_ledger_type_name('his_orders')
        assert name == 'HIS医嘱台账'

    def test_billing_name(self):
        """测试计费类型名称"""
        name = get_ledger_type_name('billing')
        assert name == '计费台账'

    def test_nursing_name(self):
        """测试护理记录类型名称"""
        name = get_ledger_type_name('nursing')
        assert name == '护理记录台账'

    def test_lis_name(self):
        """测试 LIS 类型名称"""
        name = get_ledger_type_name('lis')
        assert name == 'LIS检验报告台账'

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        name = get_ledger_type_name('HIS_ORDERS')
        assert name == 'HIS医嘱台账'

    def test_raises_for_unknown_type(self):
        """测试未知类型抛出异常"""
        with pytest.raises(UnsupportedLedgerTypeError):
            get_ledger_type_name('unknown')


class TestIsSupportedLedgerType:
    """测试 is_supported_ledger_type 函数"""

    def test_returns_true_for_supported_types(self):
        """测试支持的类型返回 True"""
        assert is_supported_ledger_type('his_orders') is True
        assert is_supported_ledger_type('billing') is True
        assert is_supported_ledger_type('nursing') is True
        assert is_supported_ledger_type('lis') is True

    def test_returns_false_for_unsupported_types(self):
        """测试不支持的类型返回 False"""
        assert is_supported_ledger_type('unknown') is False
        assert is_supported_ledger_type('') is False
        assert is_supported_ledger_type('invalid') is False

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        assert is_supported_ledger_type('HIS_ORDERS') is True
        assert is_supported_ledger_type('His_Orders') is True


class TestRegisterLedgerLoader:
    """测试 register_ledger_loader 函数"""

    def test_registers_new_type(self):
        """测试注册新类型"""
        # 保存原始注册表
        original_registry = copy.copy(_LEDGER_REGISTRY)
        original_names = copy.copy(_LEDGER_TYPE_NAMES)

        # 创建自定义加载器类
        class CustomLoader(BaseLedgerLoader):
            def load(self, file_path):
                return pd.DataFrame()

            def get_supported_extensions(self):
                return ['.csv']

        try:
            # 注册
            register_ledger_loader('custom', CustomLoader, '自定义台账')

            # 验证
            assert is_supported_ledger_type('custom')
            loader = get_ledger_loader('custom')
            assert isinstance(loader, CustomLoader)
            assert get_ledger_type_name('custom') == '自定义台账'
        finally:
            # 恢复原始注册表
            _LEDGER_REGISTRY.clear()
            _LEDGER_REGISTRY.update(original_registry)
            _LEDGER_TYPE_NAMES.clear()
            _LEDGER_TYPE_NAMES.update(original_names)

    def test_overwrites_existing_type(self):
        """测试覆盖已存在的类型"""
        # 保存原始注册表
        original_registry = copy.copy(_LEDGER_REGISTRY)
        original_names = copy.copy(_LEDGER_TYPE_NAMES)

        # 创建自定义加载器类
        class NewLoader(BaseLedgerLoader):
            def load(self, file_path):
                return pd.DataFrame()

            def get_supported_extensions(self):
                return ['.csv']

        try:
            # 注册覆盖
            register_ledger_loader('his_orders', NewLoader)

            # 验证
            loader = get_ledger_loader('his_orders')
            assert isinstance(loader, NewLoader)
        finally:
            # 恢复原始注册表
            _LEDGER_REGISTRY.clear()
            _LEDGER_REGISTRY.update(original_registry)
            _LEDGER_TYPE_NAMES.clear()
            _LEDGER_TYPE_NAMES.update(original_names)


class TestCreateLoaderFromConfig:
    """测试 create_loader_from_config 函数"""

    def test_creates_loader_from_config(self):
        """测试从配置创建加载器"""
        config = {
            'type': 'his_orders',
        }
        loader = create_loader_from_config(config)
        assert isinstance(loader, HisOrderLoader)

    def test_creates_loader_with_field_mapping(self):
        """测试带字段映射的配置"""
        config = {
            'type': 'his_orders',
            'field_mapping': {'CustomID': 'patient_id'},
        }
        loader = create_loader_from_config(config)
        assert isinstance(loader, HisOrderLoader)
        assert 'CustomID' in loader.field_mapping

    def test_raises_for_missing_type(self):
        """测试缺少 type 字段抛出异常"""
        config = {
            'field_mapping': {'CustomID': 'patient_id'},
        }
        with pytest.raises(LedgerFactoryError) as exc_info:
            create_loader_from_config(config)

        assert "缺少 'type' 字段" in str(exc_info.value)

    def test_raises_for_invalid_type(self):
        """测试无效类型抛出异常"""
        config = {
            'type': 'invalid_type',
        }
        with pytest.raises(UnsupportedLedgerTypeError):
            create_loader_from_config(config)


class TestGetAllLoaderInfo:
    """测试 get_all_loader_info 函数"""

    def test_returns_dict(self):
        """测试返回字典"""
        info = get_all_loader_info()
        assert isinstance(info, dict)

    def test_contains_all_types(self):
        """测试包含所有类型"""
        info = get_all_loader_info()
        assert 'his_orders' in info
        assert 'billing' in info
        assert 'nursing' in info
        assert 'lis' in info

    def test_info_has_required_fields(self):
        """测试信息包含必需字段"""
        info = get_all_loader_info()

        for ledger_type, type_info in info.items():
            assert 'type_name' in type_info
            assert 'class_name' in type_info
            assert 'supported_extensions' in type_info
            assert 'standard_fields' in type_info
            # standard_fields 应为列表
            assert isinstance(type_info['standard_fields'], list)

    def test_his_orders_info(self):
        """测试 HIS 医嘱信息"""
        info = get_all_loader_info()
        his_info = info['his_orders']

        assert his_info['type_name'] == 'HIS医嘱台账'
        assert his_info['class_name'] == 'HisOrderLoader'
        assert '.csv' in his_info['supported_extensions']
        assert '.xlsx' in his_info['supported_extensions']
        assert 'patient_id' in his_info['standard_fields']


class TestLoaderIntegration:
    """测试加载器集成功能"""

    def test_his_orders_loader_can_load_file(self):
        """测试 HIS 医嘱加载器可以加载文件"""
        loader = get_ledger_loader('his_orders')

        # 创建临时测试文件（使用 UTF-8 编码）
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("PatientID,OrderTime,OrderContent\n")
            f.write("P001,2024-01-01,ItemA\n")
            f.write("P002,2024-01-02,ItemB\n")
            temp_path = f.name

        try:
            df = loader.load(temp_path)
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'patient_id' in df.columns
        finally:
            Path(temp_path).unlink()

    def test_billing_loader_can_load_file(self):
        """测试计费加载器可以加载文件"""
        from src.billing_loader import BillingLoader
        loader = get_ledger_loader('billing')

        # 创建临时测试文件（使用 UTF-8 编码）
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("PatientID,BillingTime,ItemName,Amount\n")
            f.write("P001,2024-01-01,Exam,100\n")
            f.write("P002,2024-01-02,Treatment,200\n")
            temp_path = f.name

        try:
            df = loader.load(temp_path)
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'patient_id' in df.columns
        finally:
            Path(temp_path).unlink()

    def test_nursing_loader_can_load_file(self):
        """测试护理记录加载器可以加载文件"""
        from src.nursing_loader import NursingLoader
        loader = get_ledger_loader('nursing')

        # 创建临时测试文件（使用 UTF-8 编码）
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("PatientID,RecordTime,RecordType\n")
            f.write("P001,2024-01-01,VitalSigns\n")
            f.write("P002,2024-01-02,Assessment\n")
            temp_path = f.name

        try:
            df = loader.load(temp_path)
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'patient_id' in df.columns
        finally:
            Path(temp_path).unlink()

    def test_lis_loader_can_load_file(self):
        """测试 LIS 加载器可以加载文件"""
        from src.lis_loader import LisLoader
        loader = get_ledger_loader('lis')

        # 创建临时测试文件（使用 UTF-8 编码）
        # 注意：LIS 需要 patient_id, test_item, test_result 字段
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("PatientID,SampleTime,TestItem,TestResult\n")
            f.write("P001,2024-01-01,CBC,Normal\n")
            f.write("P002,2024-01-02,LFT,Abnormal\n")
            temp_path = f.name

        try:
            df = loader.load(temp_path)
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'patient_id' in df.columns
        finally:
            Path(temp_path).unlink()