"""
LIS/检验报告台账加载器单元测试
"""

import pytest
import pandas as pd
import tempfile
from pathlib import Path

# 处理导入路径
import sys
import os
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# 使用绝对导入
from lis_loader import (
    LisLoader,
    VENDOR_FIELD_MAPPINGS,
)
from ledger_loader import (
    FileNotFoundError,
    FormatError,
    ValidationError,
    LedgerLoaderError,
)


class TestLisLoaderInit:
    """测试 LisLoader 初始化"""

    def test_default_vendor(self):
        """测试默认厂商初始化"""
        loader = LisLoader()
        assert loader.vendor == 'default'

    def test_specific_vendor(self):
        """测试指定厂商初始化"""
        loader = LisLoader(vendor='ruimei')
        assert loader.vendor == 'ruimei'

    def test_invalid_vendor(self):
        """测试无效厂商抛出异常"""
        with pytest.raises(ValueError) as exc_info:
            LisLoader(vendor='invalid_vendor')
        assert '不支持的厂商' in str(exc_info.value)

    def test_custom_field_mapping(self):
        """测试自定义字段映射"""
        custom_mapping = {'CustomID': 'patient_id'}
        loader = LisLoader(field_mapping=custom_mapping)
        assert 'CustomID' in loader.field_mapping
        assert loader.field_mapping['CustomID'] == 'patient_id'

    def test_vendor_field_mapping_override(self):
        """测试自定义映射覆盖厂商映射"""
        custom_mapping = {'PatientID': 'custom_field'}
        loader = LisLoader(vendor='ruimei', field_mapping=custom_mapping)
        assert loader.field_mapping['PatientID'] == 'custom_field'

    def test_supported_vendors_list(self):
        """测试支持的厂商列表"""
        assert 'ruimei' in LisLoader.SUPPORTED_VENDORS
        assert 'neusoft' in LisLoader.SUPPORTED_VENDORS
        assert 'xinghe' in LisLoader.SUPPORTED_VENDORS
        assert 'default' in LisLoader.SUPPORTED_VENDORS


class TestLisLoaderLoad:
    """测试 LisLoader 加载功能"""

    def test_load_csv_file(self):
        """测试加载 CSV 文件"""
        loader = LisLoader()

        # 创建测试 CSV 文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,患者姓名,检验项目,检验结果,单位,参考范围,结果标识\n')
            f.write('P001,张三,WBC,8.5,10^9/L,4-10,N\n')
            f.write('P001,张三,RBC,4.2,10^12/L,3.5-5.5,N\n')
            f.write('P002,李四,WBC,12.5,10^9/L,4-10,H\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert len(df) == 3
            assert 'patient_id' in df.columns
            assert 'test_item' in df.columns
            assert 'test_result' in df.columns
        finally:
            Path(csv_path).unlink()

    def test_load_excel_file(self):
        """测试加载 Excel 文件"""
        loader = LisLoader()

        # 创建测试 Excel 文件
        df_data = pd.DataFrame({
            'PatientID': ['P001', 'P002'],
            '检验项目': ['WBC', 'RBC'],
            '检验结果': ['8.5', '4.2'],
            '单位': ['10^9/L', '10^12/L'],
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            excel_path = f.name
            df_data.to_excel(excel_path, index=False)

        try:
            df = loader.load(excel_path)
            assert len(df) == 2
            assert 'patient_id' in df.columns
            assert 'test_item' in df.columns
        finally:
            Path(excel_path).unlink()

    def test_file_not_found(self):
        """测试文件不存在异常"""
        loader = LisLoader()
        with pytest.raises(FileNotFoundError) as exc_info:
            loader.load('/nonexistent/path/file.csv')
        assert '文件不存在' in str(exc_info.value)

    def test_unsupported_format(self):
        """测试不支持的格式异常"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            txt_path = f.name
            f.write(b'some content')

        try:
            with pytest.raises(FormatError) as exc_info:
                loader.load(txt_path)
            assert '不支持的文件格式' in str(exc_info.value)
        finally:
            Path(txt_path).unlink()

    def test_empty_file(self):
        """测试空文件异常"""
        loader = LisLoader()

        # 创建只有表头的 CSV
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果\n')
            csv_path = f.name

        try:
            with pytest.raises(ValidationError) as exc_info:
                loader.load(csv_path)
            assert '数据为空' in str(exc_info.value)
        finally:
            Path(csv_path).unlink()

    def test_missing_required_fields(self):
        """测试缺少必需字段异常"""
        loader = LisLoader()

        # 创建缺少检验项目的 CSV
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,患者姓名\n')
            f.write('P001,张三\n')
            csv_path = f.name

        try:
            with pytest.raises(ValidationError) as exc_info:
                loader.load(csv_path)
            assert '缺少必需字段' in str(exc_info.value)
        finally:
            Path(csv_path).unlink()

    def test_vendor_ruimei(self):
        """测试瑞美厂商字段映射"""
        loader = LisLoader(vendor='ruimei')

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,SampleID,TestItem,TestResult,ResultFlag\n')
            f.write('P001,S001,WBC,8.5,N\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert 'patient_id' in df.columns
            assert 'sample_id' in df.columns
            assert 'test_item' in df.columns
            assert 'test_result' in df.columns
            assert 'result_flag' in df.columns
        finally:
            Path(csv_path).unlink()

    def test_vendor_neusoft(self):
        """测试东软厂商字段映射"""
        loader = LisLoader(vendor='neusoft')

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PATIENT_ID,ITEM_NAME,RESULT,ABNORMAL_FLAG\n')
            f.write('P001,WBC,8.5,N\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert 'patient_id' in df.columns
            assert 'test_item' in df.columns
            assert 'test_result' in df.columns
            assert 'result_flag' in df.columns
        finally:
            Path(csv_path).unlink()

    def test_vendor_xinghe(self):
        """测试杏和厂商字段映射"""
        loader = LisLoader(vendor='xinghe')

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('patientId,itemName,result,abnormalFlag\n')
            f.write('P001,WBC,8.5,N\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert 'patient_id' in df.columns
            assert 'test_item' in df.columns
            assert 'test_result' in df.columns
            assert 'result_flag' in df.columns
        finally:
            Path(csv_path).unlink()


class TestLisLoaderResultFlagStandardization:
    """测试结果标识标准化"""

    def test_standardize_high_flag(self):
        """测试偏高标识标准化"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果,结果标识\n')
            f.write('P001,WBC,12.5,HIGH\n')
            f.write('P002,RBC,6.0,偏高\n')
            f.write('P003,HGB,180,↑\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert df['result_flag'].iloc[0] == 'H'
            assert df['result_flag'].iloc[1] == 'H'
            assert df['result_flag'].iloc[2] == 'H'
        finally:
            Path(csv_path).unlink()

    def test_standardize_low_flag(self):
        """测试偏低标识标准化"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果,结果标识\n')
            f.write('P001,WBC,2.5,LOW\n')
            f.write('P002,RBC,2.0,偏低\n')
            f.write('P003,HGB,90,↓\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert df['result_flag'].iloc[0] == 'L'
            assert df['result_flag'].iloc[1] == 'L'
            assert df['result_flag'].iloc[2] == 'L'
        finally:
            Path(csv_path).unlink()

    def test_standardize_normal_flag(self):
        """测试正常标识标准化"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果,结果标识\n')
            f.write('P001,WBC,8.5,NORMAL\n')
            f.write('P002,RBC,4.5,正常\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert df['result_flag'].iloc[0] == 'N'
            assert df['result_flag'].iloc[1] == 'N'
        finally:
            Path(csv_path).unlink()

    def test_standardize_panic_flag(self):
        """测试危急值标识标准化"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果,结果标识\n')
            f.write('P001,K,2.0,PANIC\n')
            f.write('P002,GLU,30,危急\n')
            csv_path = f.name

        try:
            df = loader.load(csv_path)
            assert df['result_flag'].iloc[0] == 'P'
            assert df['result_flag'].iloc[1] == 'P'
        finally:
            Path(csv_path).unlink()


class TestLisLoaderFilters:
    """测试 LisLoader 过滤功能"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,样本号,检验项目,检验结果,科室,结果标识,样本类型,报告时间\n')
            f.write('P001,S001,WBC,8.5,内科,N,血,2024-01-01 10:00\n')
            f.write('P001,S001,RBC,4.2,内科,N,血,2024-01-01 10:00\n')
            f.write('P002,S002,WBC,12.5,外科,H,血,2024-01-02 11:00\n')
            f.write('P002,S002,RBC,3.0,外科,L,血,2024-01-02 11:00\n')
            f.write('P003,S003,GLU,5.5,内科,N,血,2024-01-03 12:00\n')
            f.write('P004,S004,UA,600,外科,H,尿,2024-01-04 13:00\n')
            csv_path = f.name

        loader.load(csv_path)
        yield loader
        Path(csv_path).unlink()

    def test_filter_by_department(self, sample_data):
        """测试按科室过滤"""
        df = sample_data.filter_by_department(['内科'])
        assert len(df) == 3
        assert all(df['department'] == '内科')

    def test_filter_by_test_items(self, sample_data):
        """测试按检验项目过滤"""
        df = sample_data.filter_by_test_items(['WBC', 'RBC'])
        assert len(df) == 4

    def test_filter_by_result_flag(self, sample_data):
        """测试按结果标识过滤"""
        df = sample_data.filter_by_result_flag(['H', 'L'])
        assert len(df) == 3

    def test_filter_by_sample_type(self, sample_data):
        """测试按样本类型过滤"""
        df = sample_data.filter_by_sample_type(['血'])
        assert len(df) == 5

    def test_filter_by_time_range(self, sample_data):
        """测试按时间范围过滤"""
        df = sample_data.filter_by_time_range(
            start_time='2024-01-02',
            end_time='2024-01-03 23:59:59'
        )
        assert len(df) == 3

    def test_filter_by_time_range_with_field(self, sample_data):
        """测试按指定时间字段过滤"""
        df = sample_data.filter_by_time_range(
            start_time='2024-01-03',
            time_field='report_time'
        )
        assert len(df) == 2

    def test_filter_without_data_raises_error(self):
        """测试未加载数据时过滤抛出异常"""
        loader = LisLoader()
        with pytest.raises(LedgerLoaderError):
            loader.filter_by_department(['内科'])


class TestLisLoaderQueries:
    """测试 LisLoader 查询功能"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,样本号,检验项目,检验结果,结果标识\n')
            f.write('P001,S001,WBC,8.5,N\n')
            f.write('P001,S001,RBC,4.2,N\n')
            f.write('P001,S002,GLU,5.5,N\n')
            f.write('P002,S003,WBC,12.5,H\n')
            f.write('P002,S003,RBC,3.0,L\n')
            f.write('P003,S004,K,2.0,P\n')
            csv_path = f.name

        loader.load(csv_path)
        yield loader
        Path(csv_path).unlink()

    def test_get_patient_results(self, sample_data):
        """测试获取患者结果"""
        df = sample_data.get_patient_results('P001')
        assert len(df) == 3
        assert all(df['patient_id'] == 'P001')

    def test_get_sample_results(self, sample_data):
        """测试获取样本结果"""
        df = sample_data.get_sample_results('S001')
        assert len(df) == 2
        assert all(df['sample_id'] == 'S001')

    def test_get_sample_results_missing_field(self):
        """测试缺少样本号字段时获取样本结果"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果\n')
            f.write('P001,WBC,8.5\n')
            csv_path = f.name

        loader.load(csv_path)
        with pytest.raises(LedgerLoaderError):
            loader.get_sample_results('S001')
        Path(csv_path).unlink()

    def test_get_abnormal_results(self, sample_data):
        """测试获取异常结果"""
        df = sample_data.get_abnormal_results()
        assert len(df) == 3
        assert all(df['result_flag'].isin(['H', 'L', 'P']))

    def test_get_critical_values(self, sample_data):
        """测试获取危急值"""
        df = sample_data.get_critical_values()
        assert len(df) == 1
        assert df['result_flag'].iloc[0] == 'P'

    def test_get_abnormal_results_no_flag_field(self):
        """测试缺少结果标识字段时获取异常结果"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果\n')
            f.write('P001,WBC,8.5\n')
            csv_path = f.name

        loader.load(csv_path)
        df = loader.get_abnormal_results()
        assert len(df) == 0
        Path(csv_path).unlink()

    def test_get_test_item_summary(self, sample_data):
        """测试获取检验项目汇总"""
        summary = sample_data.get_test_item_summary('WBC')
        assert summary['test_item'] == 'WBC'
        assert summary['count'] == 2
        assert summary['unique_patients'] == 2
        assert 'numeric_stats' in summary
        assert summary['numeric_stats']['min'] == 8.5
        assert summary['numeric_stats']['max'] == 12.5

    def test_get_test_item_summary_nonexistent(self, sample_data):
        """测试获取不存在项目的汇总"""
        summary = sample_data.get_test_item_summary('NONEXISTENT')
        assert summary['count'] == 0

    def test_query_without_data_raises_error(self):
        """测试未加载数据时查询抛出异常"""
        loader = LisLoader()
        with pytest.raises(LedgerLoaderError):
            loader.get_patient_results('P001')


class TestLisLoaderStatistics:
    """测试 LisLoader 统计功能"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,样本号,检验项目,检验结果,科室,结果标识,样本类型,报告时间\n')
            f.write('P001,S001,WBC,8.5,内科,N,血,2024-01-01\n')
            f.write('P001,S001,RBC,4.2,内科,N,血,2024-01-01\n')
            f.write('P002,S002,WBC,12.5,外科,H,血,2024-01-02\n')
            f.write('P002,S002,RBC,3.0,外科,L,血,2024-01-02\n')
            f.write('P003,S003,GLU,5.5,内科,N,血,2024-01-03\n')
            f.write('P004,S004,UA,600,外科,H,尿,2024-01-04\n')
            csv_path = f.name

        loader.load(csv_path)
        yield loader
        Path(csv_path).unlink()

    def test_get_statistics(self, sample_data):
        """测试获取统计信息"""
        stats = sample_data.get_statistics()
        assert stats['total_records'] == 6
        assert stats['unique_patients'] == 4
        assert stats['unique_samples'] == 4
        assert stats['unique_test_items'] == 4

    def test_statistics_by_department(self, sample_data):
        """测试按科室统计"""
        stats = sample_data.get_statistics()
        assert 'by_department' in stats
        assert stats['by_department']['内科'] == 3
        assert stats['by_department']['外科'] == 3

    def test_statistics_by_test_item(self, sample_data):
        """测试按检验项目统计"""
        stats = sample_data.get_statistics()
        assert 'by_test_item' in stats
        assert stats['by_test_item']['WBC'] == 2

    def test_statistics_by_result_flag(self, sample_data):
        """测试按结果标识统计"""
        stats = sample_data.get_statistics()
        assert 'by_result_flag' in stats
        assert stats['by_result_flag']['H'] == 2
        assert stats['by_result_flag']['L'] == 1
        assert stats['by_result_flag']['N'] == 3

    def test_statistics_abnormal_rate(self, sample_data):
        """测试异常率计算"""
        stats = sample_data.get_statistics()
        # 异常结果: H(2) + L(1) = 3, 总数 6
        assert stats['abnormal_rate'] == 50.0

    def test_statistics_by_sample_type(self, sample_data):
        """测试按样本类型统计"""
        stats = sample_data.get_statistics()
        assert 'by_sample_type' in stats
        assert stats['by_sample_type']['血'] == 5
        assert stats['by_sample_type']['尿'] == 1

    def test_statistics_time_range(self, sample_data):
        """测试时间范围统计"""
        stats = sample_data.get_statistics()
        assert 'time_range' in stats
        assert stats['time_range']['start'] is not None
        assert stats['time_range']['end'] is not None

    def test_statistics_without_data_raises_error(self):
        """测试未加载数据时获取统计抛出异常"""
        loader = LisLoader()
        with pytest.raises(LedgerLoaderError):
            loader.get_statistics()


class TestLisLoaderSupportedExtensions:
    """测试支持的文件扩展名"""

    def test_get_supported_extensions(self):
        """测试获取支持的扩展名"""
        loader = LisLoader()
        extensions = loader.get_supported_extensions()
        assert '.csv' in extensions
        assert '.xlsx' in extensions
        assert '.xls' in extensions


class TestLisLoaderGetData:
    """测试获取已加载数据"""

    def test_get_data_after_load(self):
        """测试加载后获取数据"""
        loader = LisLoader()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write('PatientID,检验项目,检验结果\n')
            f.write('P001,WBC,8.5\n')
            csv_path = f.name

        loader.load(csv_path)
        df = loader.get_data()
        assert df is not None
        assert len(df) == 1
        Path(csv_path).unlink()

    def test_get_data_before_load(self):
        """测试加载前获取数据"""
        loader = LisLoader()
        df = loader.get_data()
        assert df is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])