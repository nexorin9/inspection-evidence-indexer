"""
LIS/检验报告台账加载器模块
实现检验报告数据的加载和标准化，支持多厂商格式
"""

from pathlib import Path
from typing import Dict, List, Optional, Union
import pandas as pd

# 支持相对导入和绝对导入
try:
    from .ledger_loader import (
        BaseLedgerLoader,
        LedgerLoaderError,
        FileNotFoundError,
        FormatError,
        ValidationError,
    )
except ImportError:
    from ledger_loader import (
        BaseLedgerLoader,
        LedgerLoaderError,
        FileNotFoundError,
        FormatError,
        ValidationError,
    )


# 多厂商字段映射配置
VENDOR_FIELD_MAPPINGS = {
    # 瑞美检验系统
    'ruimei': {
        'PatientID': 'patient_id',
        '患者ID': 'patient_id',
        '病历号': 'patient_id',
        '住院号': 'patient_id',
        '门诊号': 'patient_id',
        'PatientName': 'patient_name',
        '患者姓名': 'patient_name',
        '姓名': 'patient_name',
        'SampleID': 'sample_id',
        '样本号': 'sample_id',
        '样本编号': 'sample_id',
        'SampleTime': 'sample_time',
        '采样时间': 'sample_time',
        '采样日期': 'sample_time',
        'ReceiveTime': 'receive_time',
        '接收时间': 'receive_time',
        '收样时间': 'receive_time',
        'ReportTime': 'report_time',
        '报告时间': 'report_time',
        '报告日期': 'report_time',
        '审核时间': 'report_time',
        'TestItem': 'test_item',
        '检验项目': 'test_item',
        '项目名称': 'test_item',
        '英文名称': 'test_item_en',
        'TestResult': 'test_result',
        '检验结果': 'test_result',
        '结果': 'test_result',
        'Unit': 'unit',
        '单位': 'unit',
        'ReferenceRange': 'reference_range',
        '参考范围': 'reference_range',
        '参考值': 'reference_range',
        'ResultFlag': 'result_flag',
        '结果标识': 'result_flag',
        '高低标识': 'result_flag',
        '异常标识': 'result_flag',
        'Department': 'department',
        '科室': 'department',
        '送检科室': 'department',
        '申请科室': 'department',
        'Doctor': 'doctor_name',
        '申请医生': 'doctor_name',
        '送检医生': 'doctor_name',
        'Operator': 'operator',
        '检验者': 'operator',
        '操作者': 'operator',
        'Reviewer': 'reviewer',
        '审核者': 'reviewer',
        '审核医生': 'reviewer',
        'Instrument': 'instrument',
        '仪器': 'instrument',
        '设备名称': 'instrument',
        'SampleType': 'sample_type',
        '样本类型': 'sample_type',
        '标本类型': 'sample_type',
    },
    # 东软检验系统
    'neusoft': {
        'PATIENT_ID': 'patient_id',
        '患者ID': 'patient_id',
        '病历号': 'patient_id',
        '住院号': 'patient_id',
        'PATIENT_NAME': 'patient_name',
        '患者姓名': 'patient_name',
        'SAMPLE_NO': 'sample_id',
        '样本号': 'sample_id',
        'SAMPLE_DT': 'sample_time',
        '采样时间': 'sample_time',
        'REPORT_DT': 'report_time',
        '报告时间': 'report_time',
        'ITEM_NAME': 'test_item',
        '检验项目': 'test_item',
        'RESULT': 'test_result',
        '检验结果': 'test_result',
        'UNIT': 'unit',
        '单位': 'unit',
        'REF_RANGE': 'reference_range',
        '参考范围': 'reference_range',
        'ABNORMAL_FLAG': 'result_flag',
        '异常标识': 'result_flag',
        'DEPT_CODE': 'department',
        '科室': 'department',
        'APPLY_DOCTOR': 'doctor_name',
        '申请医生': 'doctor_name',
        'TEST_OPERATOR': 'operator',
        '检验者': 'operator',
        'CHECK_DOCTOR': 'reviewer',
        '审核者': 'reviewer',
    },
    # 杏和检验系统
    'xinghe': {
        'patientId': 'patient_id',
        '患者ID': 'patient_id',
        'patientName': 'patient_name',
        '患者姓名': 'patient_name',
        'sampleNo': 'sample_id',
        '样本号': 'sample_id',
        'collectTime': 'sample_time',
        '采样时间': 'sample_time',
        'reportTime': 'report_time',
        '报告时间': 'report_time',
        'itemName': 'test_item',
        '检验项目': 'test_item',
        'result': 'test_result',
        '检验结果': 'test_result',
        'unit': 'unit',
        '单位': 'unit',
        'refRange': 'reference_range',
        '参考范围': 'reference_range',
        'abnormalFlag': 'result_flag',
        '异常标识': 'result_flag',
        'deptName': 'department',
        '科室': 'department',
        'applyDoctor': 'doctor_name',
        '申请医生': 'doctor_name',
        'tester': 'operator',
        '检验者': 'operator',
        'checker': 'reviewer',
        '审核者': 'reviewer',
    },
    # 通用/默认映射
    'default': {
        'PatientID': 'patient_id',
        '患者ID': 'patient_id',
        '病历号': 'patient_id',
        '住院号': 'patient_id',
        '门诊号': 'patient_id',
        'PatientName': 'patient_name',
        '患者姓名': 'patient_name',
        '姓名': 'patient_name',
        'SampleID': 'sample_id',
        '样本号': 'sample_id',
        '样本编号': 'sample_id',
        'SampleTime': 'sample_time',
        '采样时间': 'sample_time',
        '采样日期': 'sample_time',
        'ReceiveTime': 'receive_time',
        '接收时间': 'receive_time',
        'ReportTime': 'report_time',
        '报告时间': 'report_time',
        '报告日期': 'report_time',
        'TestItem': 'test_item',
        '检验项目': 'test_item',
        '项目名称': 'test_item',
        'TestResult': 'test_result',
        '检验结果': 'test_result',
        '结果': 'test_result',
        'Unit': 'unit',
        '单位': 'unit',
        'ReferenceRange': 'reference_range',
        '参考范围': 'reference_range',
        '参考值': 'reference_range',
        'ResultFlag': 'result_flag',
        '结果标识': 'result_flag',
        '高低标识': 'result_flag',
        '异常标识': 'result_flag',
        'Department': 'department',
        '科室': 'department',
        '送检科室': 'department',
        '申请科室': 'department',
        'Doctor': 'doctor_name',
        '申请医生': 'doctor_name',
        '送检医生': 'doctor_name',
        'Operator': 'operator',
        '检验者': 'operator',
        '操作者': 'operator',
        'Reviewer': 'reviewer',
        '审核者': 'reviewer',
        '审核医生': 'reviewer',
        'Instrument': 'instrument',
        '仪器': 'instrument',
        '设备名称': 'instrument',
        'SampleType': 'sample_type',
        '样本类型': 'sample_type',
        '标本类型': 'sample_type',
    },
}


class LisLoader(BaseLedgerLoader):
    """
    LIS/检验报告台账加载器
    支持 CSV/Excel 格式的检验报告数据，支持多厂商字段映射
    """

    # LIS 标准字段
    STANDARD_FIELDS = {
        'patient_id': '患者ID',
        'patient_name': '患者姓名',
        'sample_id': '样本号',
        'sample_time': '采样时间',
        'receive_time': '接收时间',
        'report_time': '报告时间',
        'test_item': '检验项目',
        'test_item_en': '英文名称',
        'test_result': '检验结果',
        'unit': '单位',
        'reference_range': '参考范围',
        'result_flag': '结果标识',  # H-偏高, L-偏低, N-正常
        'department': '送检科室',
        'doctor_name': '申请医生',
        'operator': '检验者',
        'reviewer': '审核者',
        'instrument': '仪器',
        'sample_type': '样本类型',  # 血/尿/便等
    }

    # 支持的厂商列表
    SUPPORTED_VENDORS = list(VENDOR_FIELD_MAPPINGS.keys())

    def __init__(
        self,
        vendor: str = 'default',
        field_mapping: Optional[Dict[str, str]] = None
    ):
        """
        初始化 LIS 加载器

        Args:
            vendor: 厂商名称（ruimei/neusoft/xinghe/default）
            field_mapping: 自定义字段映射（会覆盖厂商默认映射）
        """
        # 获取厂商映射
        if vendor not in VENDOR_FIELD_MAPPINGS:
            raise ValueError(
                f"不支持的厂商: {vendor}。支持的厂商: {', '.join(self.SUPPORTED_VENDORS)}"
            )

        # 合并厂商映射和自定义映射
        merged_mapping = VENDOR_FIELD_MAPPINGS[vendor].copy()
        if field_mapping:
            merged_mapping.update(field_mapping)

        super().__init__(merged_mapping)
        self.vendor = vendor

    def get_supported_extensions(self) -> List[str]:
        """
        获取支持的文件扩展名

        Returns:
            ['.csv', '.xlsx', '.xls']
        """
        return ['.csv', '.xlsx', '.xls']

    def load(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """
        加载 LIS 检验报告台账数据

        Args:
            file_path: 检验报告文件路径（CSV/Excel）

        Returns:
            DataFrame，包含标准字段的检验报告数据

        Raises:
            FileNotFoundError: 文件不存在
            FormatError: 格式错误或无法解析
            ValidationError: 缺少必需字段
        """
        file_path = Path(file_path)

        # 检查文件是否存在
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        # 根据扩展名选择加载方式
        ext = file_path.suffix.lower()

        try:
            if ext == '.csv':
                df = pd.read_csv(file_path, encoding='utf-8')
            elif ext in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:
                raise FormatError(
                    f"不支持的文件格式: {ext}。支持的格式: {', '.join(self.get_supported_extensions())}"
                )
        except Exception as e:
            raise FormatError(f"读取文件失败: {e}")

        # 应用字段映射
        df = self._apply_field_mapping(df)

        # 检查是否为空 DataFrame
        if len(df) == 0:
            raise ValidationError("文件数据为空（只有表头或无数据行）")

        # 标准化日期时间字段
        df = self._standardize_datetime(
            df, ['sample_time', 'receive_time', 'report_time']
        )

        # 标准化结果标识
        df = self._standardize_result_flag(df)

        # 验证必需字段
        self._validate_required_fields(df, ['patient_id', 'test_item', 'test_result'])

        # 存储数据
        self._data = df

        return df

    def _standardize_result_flag(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化结果标识字段

        Args:
            df: 数据

        Returns:
            标准化后的数据
        """
        if 'result_flag' not in df.columns:
            return df

        # 标准化结果标识（统一为大写）
        df['result_flag'] = df['result_flag'].astype(str).str.upper()

        # 标准化常见标识
        flag_mapping = {
            'HIGH': 'H',
            'HIGH↑': 'H',
            '偏高': 'H',
            '高': 'H',
            '↑': 'H',
            'LOW': 'L',
            'LOW↓': 'L',
            '偏低': 'L',
            '低': 'L',
            '↓': 'L',
            'NORMAL': 'N',
            'NORM': 'N',
            '正常': 'N',
            'PANIC': 'P',  # 危急值
            '危急': 'P',
            'CRITICAL': 'P',
        }

        df['result_flag'] = df['result_flag'].replace(flag_mapping)

        return df

    def filter_by_time_range(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        time_field: str = 'report_time'
    ) -> pd.DataFrame:
        """
        按时间范围过滤检验报告

        Args:
            start_time: 开始时间（ISO 格式字符串）
            end_time: 结束时间（ISO 格式字符串）
            time_field: 时间字段（sample_time/receive_time/report_time）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data.copy()

        if time_field not in df.columns:
            return df

        if start_time:
            start = pd.to_datetime(start_time)
            df = df[df[time_field] >= start]

        if end_time:
            end = pd.to_datetime(end_time)
            df = df[df[time_field] <= end]

        return df

    def filter_by_department(self, departments: List[str]) -> pd.DataFrame:
        """
        按科室过滤检验报告

        Args:
            departments: 科室列表

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'department' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['department'].isin(departments)].copy()

    def filter_by_test_items(self, test_items: List[str]) -> pd.DataFrame:
        """
        按检验项目过滤

        Args:
            test_items: 检验项目列表

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        return self._data[self._data['test_item'].isin(test_items)].copy()

    def filter_by_result_flag(self, flags: List[str]) -> pd.DataFrame:
        """
        按结果标识过滤

        Args:
            flags: 结果标识列表（如 ['H', 'L', 'P']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'result_flag' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['result_flag'].isin(flags)].copy()

    def filter_by_sample_type(self, sample_types: List[str]) -> pd.DataFrame:
        """
        按样本类型过滤

        Args:
            sample_types: 样本类型列表（如 ['血', '尿', '便']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'sample_type' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['sample_type'].isin(sample_types)].copy()

    def get_patient_results(self, patient_id: str) -> pd.DataFrame:
        """
        获取指定患者的所有检验结果

        Args:
            patient_id: 患者ID

        Returns:
            该患者的检验结果 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        return self._data[self._data['patient_id'] == patient_id].copy()

    def get_sample_results(self, sample_id: str) -> pd.DataFrame:
        """
        获取指定样本的所有检验结果

        Args:
            sample_id: 样本号

        Returns:
            该样本的检验结果 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'sample_id' not in self._data.columns:
            raise LedgerLoaderError("数据中缺少样本号字段")

        return self._data[self._data['sample_id'] == sample_id].copy()

    def get_statistics(self) -> Dict:
        """
        获取检验报告统计信息

        Returns:
            统计信息字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data

        stats = {
            'total_records': len(df),
            'unique_patients': df['patient_id'].nunique() if 'patient_id' in df.columns else 0,
            'unique_samples': df['sample_id'].nunique() if 'sample_id' in df.columns else 0,
            'unique_test_items': df['test_item'].nunique() if 'test_item' in df.columns else 0,
        }

        # 按科室统计
        if 'department' in df.columns:
            stats['by_department'] = df['department'].value_counts().to_dict()

        # 按检验项目统计
        if 'test_item' in df.columns:
            stats['by_test_item'] = df['test_item'].value_counts().to_dict()

        # 按样本类型统计
        if 'sample_type' in df.columns:
            stats['by_sample_type'] = df['sample_type'].value_counts().to_dict()

        # 按结果标识统计
        if 'result_flag' in df.columns:
            stats['by_result_flag'] = df['result_flag'].value_counts().to_dict()
            # 异常率
            abnormal_count = df[df['result_flag'].isin(['H', 'L', 'P'])].shape[0]
            stats['abnormal_rate'] = (
                abnormal_count / len(df) * 100 if len(df) > 0 else 0
            )

        # 时间范围
        if 'report_time' in df.columns:
            stats['time_range'] = {
                'start': df['report_time'].min().isoformat() if not df['report_time'].isna().all() else None,
                'end': df['report_time'].max().isoformat() if not df['report_time'].isna().all() else None,
            }

        return stats

    def get_abnormal_results(self) -> pd.DataFrame:
        """
        获取所有异常结果（偏高/偏低/危急值）

        Returns:
            异常结果 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'result_flag' not in self._data.columns:
            return pd.DataFrame()

        return self._data[self._data['result_flag'].isin(['H', 'L', 'P'])].copy()

    def get_critical_values(self) -> pd.DataFrame:
        """
        获取所有危急值

        Returns:
            危急值 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'result_flag' not in self._data.columns:
            return pd.DataFrame()

        return self._data[self._data['result_flag'] == 'P'].copy()

    def get_test_item_summary(self, test_item: str) -> Dict:
        """
        获取指定检验项目的汇总信息

        Args:
            test_item: 检验项目名称

        Returns:
            汇总信息字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data[self._data['test_item'] == test_item]

        if len(df) == 0:
            return {'test_item': test_item, 'count': 0}

        summary = {
            'test_item': test_item,
            'count': len(df),
            'unique_patients': df['patient_id'].nunique() if 'patient_id' in df.columns else 0,
        }

        # 尝试计算数值型结果的统计
        if 'test_result' in df.columns:
            # 尝试转换为数值
            numeric_results = pd.to_numeric(df['test_result'], errors='coerce')
            valid_results = numeric_results.dropna()

            if len(valid_results) > 0:
                summary['numeric_stats'] = {
                    'min': float(valid_results.min()),
                    'max': float(valid_results.max()),
                    'mean': float(valid_results.mean()),
                    'median': float(valid_results.median()),
                    'std': float(valid_results.std()) if len(valid_results) > 1 else 0,
                }

        # 结果标识分布
        if 'result_flag' in df.columns:
            summary['flag_distribution'] = df['result_flag'].value_counts().to_dict()

        return summary
