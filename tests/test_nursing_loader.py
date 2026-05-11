"""
护理记录台账加载器单元测试
"""

import os
import tempfile
import pytest
import pandas as pd

# 处理导入路径
try:
    from src.nursing_loader import NursingLoader
    from src.ledger_loader import (
        LedgerLoaderError,
        FileNotFoundError,
        FormatError,
        ValidationError,
    )
except ImportError:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.nursing_loader import NursingLoader
    from src.ledger_loader import (
        LedgerLoaderError,
        FileNotFoundError,
        FormatError,
        ValidationError,
    )


class TestNursingLoader:
    """护理记录加载器测试"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.loader = NursingLoader()
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        """每个测试方法后清理"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def _create_csv_file(self, filename: str, content: str) -> str:
        """创建临时 CSV 文件"""
        filepath = os.path.join(self.temp_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return filepath

    def _create_excel_file(self, filename: str, data: dict) -> str:
        """创建临时 Excel 文件"""
        filepath = os.path.join(self.temp_dir, filename)
        df = pd.DataFrame(data)
        df.to_excel(filepath, index=False)
        return filepath

    # ========== 基础功能测试 ==========

    def test_get_supported_extensions(self):
        """测试支持的文件扩展名"""
        extensions = self.loader.get_supported_extensions()
        assert '.csv' in extensions
        assert '.xlsx' in extensions
        assert '.xls' in extensions
        assert len(extensions) == 3

    def test_load_csv_basic(self):
        """测试 CSV 基础加载"""
        content = """患者ID,患者姓名,记录时间,记录类型,体温,脉搏,呼吸
P001,张三,2024-01-15 08:00:00,体温单,36.5,72,18
P001,张三,2024-01-15 12:00:00,体温单,36.8,75,19
P002,李四,2024-01-15 08:00:00,体温单,37.2,80,20"""
        filepath = self._create_csv_file('test_nursing.csv', content)

        df = self.loader.load(filepath)

        assert len(df) == 3
        assert 'patient_id' in df.columns
        assert 'patient_name' in df.columns
        assert 'record_time' in df.columns
        assert 'temperature' in df.columns

    def test_load_excel_basic(self):
        """测试 Excel 基础加载"""
        data = {
            '患者ID': ['P001', 'P001', 'P002'],
            '患者姓名': ['张三', '张三', '李四'],
            '记录时间': ['2024-01-15 08:00', '2024-01-15 12:00', '2024-01-15 08:00'],
            '记录类型': ['体温单', '体温单', '护理评估'],
            '体温': [36.5, 36.8, 37.2],
            '脉搏': [72, 75, 80],
        }
        filepath = self._create_excel_file('test_nursing.xlsx', data)

        df = self.loader.load(filepath)

        assert len(df) == 3
        assert 'patient_id' in df.columns
        assert 'temperature' in df.columns

    def test_field_mapping(self):
        """测试字段映射"""
        content = """PatientID,PatientName,RecordTime,RecordType,Temperature,Pulse
P001,张三,2024-01-15 08:00:00,体温单,36.5,72"""
        filepath = self._create_csv_file('test_mapping.csv', content)

        df = self.loader.load(filepath)

        assert 'patient_id' in df.columns
        assert 'patient_name' in df.columns
        assert 'record_time' in df.columns
        assert 'record_type' in df.columns
        assert 'temperature' in df.columns
        assert 'pulse' in df.columns

    def test_custom_field_mapping(self):
        """测试自定义字段映射"""
        custom_mapping = {
            '病人号': 'patient_id',
            '护士编号': 'nurse_id',
        }
        loader = NursingLoader(field_mapping=custom_mapping)

        content = """病人号,护士编号,记录时间
P001,N001,2024-01-15 08:00:00"""
        filepath = self._create_csv_file('test_custom.csv', content)

        df = loader.load(filepath)

        assert 'patient_id' in df.columns
        assert 'nurse_id' in df.columns

    def test_datetime_standardization(self):
        """测试日期时间标准化"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5"""
        filepath = self._create_csv_file('test_datetime.csv', content)

        df = self.loader.load(filepath)

        assert pd.api.types.is_datetime64_any_dtype(df['record_time'])

    def test_numeric_standardization(self):
        """测试数值字段标准化"""
        content = """患者ID,记录时间,体温,脉搏,血氧饱和度
P001,2024-01-15 08:00:00,36.5,72,98"""
        filepath = self._create_csv_file('test_numeric.csv', content)

        df = self.loader.load(filepath)

        assert pd.api.types.is_numeric_dtype(df['temperature'])
        assert pd.api.types.is_numeric_dtype(df['pulse'])
        assert pd.api.types.is_numeric_dtype(df['spo2'])

    # ========== 异常处理测试 ==========

    def test_file_not_found(self):
        """测试文件不存在异常"""
        with pytest.raises(FileNotFoundError):
            self.loader.load('/nonexistent/path/file.csv')

    def test_unsupported_format(self):
        """测试不支持的格式"""
        filepath = os.path.join(self.temp_dir, 'test.txt')
        with open(filepath, 'w') as f:
            f.write('some content')

        with pytest.raises(FormatError):
            self.loader.load(filepath)

    def test_empty_file(self):
        """测试空文件"""
        filepath = self._create_csv_file('empty.csv', '')

        with pytest.raises(FormatError):
            self.loader.load(filepath)

    def test_header_only_file(self):
        """测试只有表头的文件"""
        content = """患者ID,记录时间"""
        filepath = self._create_csv_file('header_only.csv', content)

        with pytest.raises(ValidationError):
            self.loader.load(filepath)

    def test_missing_required_fields(self):
        """测试缺少必需字段"""
        content = """患者姓名,体温
张三,36.5"""
        filepath = self._create_csv_file('missing_fields.csv', content)

        with pytest.raises(ValidationError):
            self.loader.load(filepath)

    # ========== 过滤功能测试 ==========

    def test_filter_by_time_range(self):
        """测试时间范围过滤"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5
P001,2024-01-16 08:00:00,36.8
P001,2024-01-17 08:00:00,37.0"""
        filepath = self._create_csv_file('test_time.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_time_range(
            start_time='2024-01-16',
            end_time='2024-01-17 23:59:59'
        )

        assert len(filtered) == 2

    def test_filter_by_department(self):
        """测试科室过滤"""
        content = """患者ID,记录时间,科室,体温
P001,2024-01-15 08:00:00,内科,36.5
P002,2024-01-15 08:00:00,外科,36.8
P003,2024-01-15 08:00:00,内科,37.0"""
        filepath = self._create_csv_file('test_dept.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_department(['内科'])

        assert len(filtered) == 2

    def test_filter_by_ward(self):
        """测试病区过滤"""
        content = """患者ID,记录时间,病区,体温
P001,2024-01-15 08:00:00,一病区,36.5
P002,2024-01-15 08:00:00,二病区,36.8
P003,2024-01-15 08:00:00,一病区,37.0"""
        filepath = self._create_csv_file('test_ward.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_ward(['一病区'])

        assert len(filtered) == 2

    def test_filter_by_record_type(self):
        """测试记录类型过滤"""
        content = """患者ID,记录时间,记录类型
P001,2024-01-15 08:00:00,体温单
P001,2024-01-15 09:00:00,护理评估
P001,2024-01-15 10:00:00,护理记录"""
        filepath = self._create_csv_file('test_type.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_record_type(['体温单', '护理评估'])

        assert len(filtered) == 2

    def test_filter_by_nursing_level(self):
        """测试护理级别过滤"""
        content = """患者ID,记录时间,护理级别
P001,2024-01-15 08:00:00,一级
P002,2024-01-15 08:00:00,二级
P003,2024-01-15 08:00:00,特级"""
        filepath = self._create_csv_file('test_level.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_nursing_level(['特级', '一级'])

        assert len(filtered) == 2

    def test_filter_by_nurse(self):
        """测试护士过滤"""
        content = """患者ID,记录时间,护士ID
P001,2024-01-15 08:00:00,N001
P002,2024-01-15 08:00:00,N002
P003,2024-01-15 08:00:00,N001"""
        filepath = self._create_csv_file('test_nurse.csv', content)

        self.loader.load(filepath)
        filtered = self.loader.filter_by_nurse(['N001'])

        assert len(filtered) == 2

    def test_filter_without_load(self):
        """测试未加载时过滤"""
        with pytest.raises(LedgerLoaderError):
            self.loader.filter_by_time_range()

    # ========== 查询功能测试 ==========

    def test_get_patient_records(self):
        """测试获取患者记录"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5
P001,2024-01-15 12:00:00,36.8
P002,2024-01-15 08:00:00,37.0"""
        filepath = self._create_csv_file('test_patient.csv', content)

        self.loader.load(filepath)
        patient_records = self.loader.get_patient_records('P001')

        assert len(patient_records) == 2

    def test_get_vital_signs_summary(self):
        """测试生命体征摘要"""
        content = """患者ID,记录时间,体温,脉搏,血氧饱和度,疼痛评分
P001,2024-01-15 08:00:00,36.5,72,98,0
P001,2024-01-15 12:00:00,36.8,75,97,2
P001,2024-01-15 16:00:00,37.0,78,96,3"""
        filepath = self._create_csv_file('test_vital.csv', content)

        self.loader.load(filepath)
        summary = self.loader.get_vital_signs_summary('P001')

        assert summary['patient_id'] == 'P001'
        assert summary['record_count'] == 3
        assert 'temperature' in summary
        assert summary['temperature']['min'] == 36.5
        assert summary['temperature']['max'] == 37.0
        assert 'pulse' in summary
        assert 'spo2' in summary
        assert 'pain_score' in summary

    def test_get_statistics(self):
        """测试统计信息"""
        content = """患者ID,记录时间,科室,记录类型,护理级别,体温
P001,2024-01-15 08:00:00,内科,体温单,一级,36.5
P001,2024-01-15 12:00:00,内科,体温单,一级,36.8
P002,2024-01-15 08:00:00,外科,护理评估,二级,37.2
P003,2024-01-15 08:00:00,内科,护理记录,特级,38.0"""
        filepath = self._create_csv_file('test_stats.csv', content)

        self.loader.load(filepath)
        stats = self.loader.get_statistics()

        assert stats['total_records'] == 4
        assert stats['unique_patients'] == 3
        assert 'by_department' in stats
        assert stats['by_department']['内科'] == 3
        assert 'by_record_type' in stats
        assert 'by_nursing_level' in stats
        assert 'temperature_abnormal' in stats
        assert stats['temperature_abnormal']['fever'] == 1  # 38.0 >= 37.3

    def test_get_risk_assessment_summary(self):
        """测试风险评估汇总"""
        content = """患者ID,患者姓名,科室,病区,床号,记录时间,跌倒风险,压疮风险
P001,张三,内科,一病区,01,2024-01-15 08:00:00,低,低
P001,张三,内科,一病区,01,2024-01-15 12:00:00,中,低
P002,李四,外科,二病区,02,2024-01-15 08:00:00,高,中"""
        filepath = self._create_csv_file('test_risk.csv', content)

        self.loader.load(filepath)
        summary = self.loader.get_risk_assessment_summary()

        assert len(summary) == 2
        assert 'patient_id' in summary.columns
        assert 'fall_risk' in summary.columns
        assert 'pressure_ulcer_risk' in summary.columns
        # P001 的最新风险评估应该是第二条记录的值
        p001_row = summary[summary['patient_id'] == 'P001']
        assert p001_row['fall_risk'].iloc[0] == '中'

    # ========== 边界情况测试 ==========

    def test_missing_optional_field_filter(self):
        """测试缺少可选字段时的过滤"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5"""
        filepath = self._create_csv_file('test_optional.csv', content)

        self.loader.load(filepath)

        # 科室字段不存在，应返回完整数据
        filtered = self.loader.filter_by_department(['内科'])
        assert len(filtered) == 1

        # 病区字段不存在
        filtered = self.loader.filter_by_ward(['一病区'])
        assert len(filtered) == 1

        # 记录类型字段不存在
        filtered = self.loader.filter_by_record_type(['体温单'])
        assert len(filtered) == 1

    def test_empty_patient_records(self):
        """测试空患者记录"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5"""
        filepath = self._create_csv_file('test_empty_patient.csv', content)

        self.loader.load(filepath)
        patient_records = self.loader.get_patient_records('P999')

        assert len(patient_records) == 0

    def test_empty_vital_signs_summary(self):
        """测试空生命体征摘要"""
        content = """患者ID,记录时间,体温
P001,2024-01-15 08:00:00,36.5"""
        filepath = self._create_csv_file('test_empty_vital.csv', content)

        self.loader.load(filepath)
        summary = self.loader.get_vital_signs_summary('P999')

        assert summary == {}

    def test_multiple_record_types(self):
        """测试多种记录类型"""
        content = """患者ID,记录时间,记录类型,体温,脉搏,疼痛评分
P001,2024-01-15 08:00:00,体温单,36.5,72,
P001,2024-01-15 09:00:00,护理评估,,80,2
P001,2024-01-15 10:00:00,护理记录,,,"""
        filepath = self._create_csv_file('test_multi_type.csv', content)

        df = self.loader.load(filepath)

        assert len(df) == 3
        # 验证不同记录类型的数据
        temp_records = df[df['record_type'] == '体温单']
        assert temp_records['temperature'].iloc[0] == 36.5

    def test_blood_pressure_field(self):
        """测试血压字段"""
        content = """患者ID,记录时间,血压
P001,2024-01-15 08:00:00,120/80"""
        filepath = self._create_csv_file('test_bp.csv', content)

        df = self.loader.load(filepath)

        assert 'blood_pressure' in df.columns
        assert df['blood_pressure'].iloc[0] == '120/80'

    def test_pain_score_distribution(self):
        """测试疼痛评分分布统计"""
        content = """患者ID,记录时间,疼痛评分
P001,2024-01-15 08:00:00,0
P002,2024-01-15 08:00:00,2
P003,2024-01-15 08:00:00,5
P004,2024-01-15 08:00:00,8"""
        filepath = self._create_csv_file('test_pain.csv', content)

        self.loader.load(filepath)
        stats = self.loader.get_statistics()

        assert 'pain_distribution' in stats
        assert stats['pain_distribution']['none'] == 1  # 0
        assert stats['pain_distribution']['mild'] == 1  # 1-3
        assert stats['pain_distribution']['moderate'] == 1  # 4-6
        assert stats['pain_distribution']['severe'] == 1  # 7+