"""
护理记录台账加载器模块
实现护理记录数据（体温单、护理评估等）的加载和标准化
"""

from pathlib import Path
from typing import Dict, List, Optional, Union
import pandas as pd

from .ledger_loader import (
    BaseLedgerLoader,
    LedgerLoaderError,
    FileNotFoundError,
    FormatError,
    ValidationError,
)


class NursingLoader(BaseLedgerLoader):
    """
    护理记录台账加载器
    支持 CSV/Excel 格式的护理记录数据（体温单、护理评估、护理记录单等）
    """

    # 护理记录标准字段
    STANDARD_FIELDS = {
        'patient_id': '患者ID',
        'patient_name': '患者姓名',
        'record_id': '记录ID',
        'record_time': '记录时间',
        'record_type': '记录类型',  # 体温单/护理评估/护理记录/交接班记录等
        'record_content': '记录内容',
        'department': '科室',
        'ward': '病区',
        'bed_no': '床号',
        'nurse_id': '护士ID',
        'nurse_name': '护士姓名',
        'vital_signs': '生命体征',  # JSON 或结构化字段
        'temperature': '体温',
        'pulse': '脉搏',
        'respiration': '呼吸',
        'blood_pressure': '血压',
        'spo2': '血氧饱和度',
        'pain_score': '疼痛评分',
        'nursing_level': '护理级别',  # 特级/一级/二级/三级
        'diet_type': '饮食类型',
        'activity_level': '活动级别',
        'skin_condition': '皮肤状况',
        'fall_risk': '跌倒风险',
        'pressure_ulcer_risk': '压疮风险',
        'status': '记录状态',
    }

    # 默认字段映射（常见护理系统字段名 → 标准字段名）
    DEFAULT_FIELD_MAPPING = {
        # 患者信息
        'PatientID': 'patient_id',
        '患者ID': 'patient_id',
        '病历号': 'patient_id',
        '住院号': 'patient_id',
        '床号': 'patient_id',  # 部分系统用床号关联
        'PatientName': 'patient_name',
        '患者姓名': 'patient_name',
        '姓名': 'patient_name',

        # 记录信息
        'RecordID': 'record_id',
        '记录ID': 'record_id',
        '护理记录ID': 'record_id',
        'RecordTime': 'record_time',
        '记录时间': 'record_time',
        '测量时间': 'record_time',
        '评估时间': 'record_time',
        '记录日期': 'record_time',
        'RecordType': 'record_type',
        '记录类型': 'record_type',
        '护理记录类型': 'record_type',
        '记录分类': 'record_type',

        # 记录内容
        'RecordContent': 'record_content',
        '记录内容': 'record_content',
        '护理记录': 'record_content',
        '护理内容': 'record_content',
        '备注': 'record_content',

        # 科室病区
        'Department': 'department',
        '科室': 'department',
        'Dept': 'department',
        'Ward': 'ward',
        '病区': 'ward',
        '护理单元': 'ward',
        'BedNo': 'bed_no',
        '床号': 'bed_no',
        '床位': 'bed_no',

        # 护士信息
        'NurseID': 'nurse_id',
        '护士ID': 'nurse_id',
        '护士工号': 'nurse_id',
        '记录人工号': 'nurse_id',
        'NurseName': 'nurse_name',
        '护士姓名': 'nurse_name',
        '护士': 'nurse_name',
        '记录人': 'nurse_name',
        '签名': 'nurse_name',

        # 生命体征
        'Temperature': 'temperature',
        '体温': 'temperature',
        'T': 'temperature',
        'Pulse': 'pulse',
        '脉搏': 'pulse',
        'P': 'pulse',
        'Respiration': 'respiration',
        '呼吸': 'respiration',
        'R': 'respiration',
        'BloodPressure': 'blood_pressure',
        '血压': 'blood_pressure',
        'BP': 'blood_pressure',
        'SpO2': 'spo2',
        '血氧': 'spo2',
        '血氧饱和度': 'spo2',
        'PainScore': 'pain_score',
        '疼痛评分': 'pain_score',
        '疼痛': 'pain_score',

        # 护理评估
        'NursingLevel': 'nursing_level',
        '护理级别': 'nursing_level',
        '护理等级': 'nursing_level',
        'DietType': 'diet_type',
        '饮食类型': 'diet_type',
        '饮食': 'diet_type',
        'ActivityLevel': 'activity_level',
        '活动级别': 'activity_level',
        '活动': 'activity_level',
        'SkinCondition': 'skin_condition',
        '皮肤状况': 'skin_condition',
        '皮肤': 'skin_condition',

        # 风险评估
        'FallRisk': 'fall_risk',
        '跌倒风险': 'fall_risk',
        '跌倒评分': 'fall_risk',
        'PressureUlcerRisk': 'pressure_ulcer_risk',
        '压疮风险': 'pressure_ulcer_risk',
        '压疮评分': 'pressure_ulcer_risk',
        'Braden评分': 'pressure_ulcer_risk',

        # 状态
        'Status': 'status',
        '记录状态': 'status',
        '状态': 'status',
    }

    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """
        初始化护理记录加载器

        Args:
            field_mapping: 自定义字段映射（会覆盖默认映射）
        """
        # 合并默认映射和自定义映射
        merged_mapping = self.DEFAULT_FIELD_MAPPING.copy()
        if field_mapping:
            merged_mapping.update(field_mapping)
        super().__init__(merged_mapping)

    def get_supported_extensions(self) -> List[str]:
        """
        获取支持的文件扩展名

        Returns:
            ['.csv', '.xlsx', '.xls']
        """
        return ['.csv', '.xlsx', '.xls']

    def load(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """
        加载护理记录台账数据

        Args:
            file_path: 护理记录文件路径（CSV/Excel）

        Returns:
            DataFrame，包含标准字段的护理记录数据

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
                raise FormatError(f"不支持的文件格式: {ext}。支持的格式: {', '.join(self.get_supported_extensions())}")
        except Exception as e:
            raise FormatError(f"读取文件失败: {e}")

        # 应用字段映射
        df = self._apply_field_mapping(df)

        # 检查是否为空 DataFrame
        if len(df) == 0:
            raise ValidationError("文件数据为空（只有表头或无数据行）")

        # 标准化日期时间字段
        df = self._standardize_datetime(df, ['record_time'])

        # 标准化数值字段（生命体征）
        df = self._standardize_numeric(df, [
            'temperature', 'pulse', 'respiration', 'spo2', 'pain_score'
        ])

        # 验证必需字段
        self._validate_required_fields(df, ['patient_id', 'record_time'])

        # 存储数据
        self._data = df

        return df

    def _standardize_numeric(self, df: pd.DataFrame, numeric_cols: List[str]) -> pd.DataFrame:
        """
        标准化数值字段

        Args:
            df: 数据
            numeric_cols: 数值字段列表

        Returns:
            标准化后的数据
        """
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        return df

    def filter_by_time_range(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> pd.DataFrame:
        """
        按时间范围过滤护理记录

        Args:
            start_time: 开始时间（ISO 格式字符串）
            end_time: 结束时间（ISO 格式字符串）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data.copy()

        if start_time and 'record_time' in df.columns:
            start = pd.to_datetime(start_time)
            df = df[df['record_time'] >= start]

        if end_time and 'record_time' in df.columns:
            end = pd.to_datetime(end_time)
            df = df[df['record_time'] <= end]

        return df

    def filter_by_department(self, departments: List[str]) -> pd.DataFrame:
        """
        按科室过滤护理记录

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

    def filter_by_ward(self, wards: List[str]) -> pd.DataFrame:
        """
        按病区过滤护理记录

        Args:
            wards: 病区列表

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'ward' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['ward'].isin(wards)].copy()

    def filter_by_record_type(self, record_types: List[str]) -> pd.DataFrame:
        """
        按记录类型过滤

        Args:
            record_types: 记录类型列表（如 ['体温单', '护理评估', '护理记录']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'record_type' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['record_type'].isin(record_types)].copy()

    def filter_by_nursing_level(self, levels: List[str]) -> pd.DataFrame:
        """
        按护理级别过滤

        Args:
            levels: 护理级别列表（如 ['特级', '一级', '二级']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'nursing_level' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['nursing_level'].isin(levels)].copy()

    def filter_by_nurse(self, nurse_ids: List[str]) -> pd.DataFrame:
        """
        按护士过滤

        Args:
            nurse_ids: 护士ID列表

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'nurse_id' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['nurse_id'].isin(nurse_ids)].copy()

    def get_patient_records(self, patient_id: str) -> pd.DataFrame:
        """
        获取指定患者的所有护理记录

        Args:
            patient_id: 患者ID

        Returns:
            该患者的护理记录 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        return self._data[self._data['patient_id'] == patient_id].copy()

    def get_vital_signs_summary(self, patient_id: str) -> Dict:
        """
        获取指定患者的生命体征摘要

        Args:
            patient_id: 患者ID

        Returns:
            生命体征摘要字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        patient_data = self.get_patient_records(patient_id)

        if len(patient_data) == 0:
            return {}

        summary = {'patient_id': patient_id, 'record_count': len(patient_data)}

        # 体温统计
        if 'temperature' in patient_data.columns:
            temp = patient_data['temperature'].dropna()
            if len(temp) > 0:
                summary['temperature'] = {
                    'min': float(temp.min()),
                    'max': float(temp.max()),
                    'mean': float(temp.mean()),
                    'latest': float(temp.iloc[-1]) if len(temp) > 0 else None,
                }

        # 脉搏统计
        if 'pulse' in patient_data.columns:
            pulse = patient_data['pulse'].dropna()
            if len(pulse) > 0:
                summary['pulse'] = {
                    'min': int(pulse.min()),
                    'max': int(pulse.max()),
                    'mean': float(pulse.mean()),
                    'latest': int(pulse.iloc[-1]) if len(pulse) > 0 else None,
                }

        # 呼吸统计
        if 'respiration' in patient_data.columns:
            resp = patient_data['respiration'].dropna()
            if len(resp) > 0:
                summary['respiration'] = {
                    'min': int(resp.min()),
                    'max': int(resp.max()),
                    'mean': float(resp.mean()),
                    'latest': int(resp.iloc[-1]) if len(resp) > 0 else None,
                }

        # 血氧统计
        if 'spo2' in patient_data.columns:
            spo2 = patient_data['spo2'].dropna()
            if len(spo2) > 0:
                summary['spo2'] = {
                    'min': float(spo2.min()),
                    'max': float(spo2.max()),
                    'mean': float(spo2.mean()),
                    'latest': float(spo2.iloc[-1]) if len(spo2) > 0 else None,
                }

        # 疼痛评分统计
        if 'pain_score' in patient_data.columns:
            pain = patient_data['pain_score'].dropna()
            if len(pain) > 0:
                summary['pain_score'] = {
                    'min': int(pain.min()),
                    'max': int(pain.max()),
                    'mean': float(pain.mean()),
                    'latest': int(pain.iloc[-1]) if len(pain) > 0 else None,
                }

        return summary

    def get_statistics(self) -> Dict:
        """
        获取护理记录统计信息

        Returns:
            统计信息字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data

        stats = {
            'total_records': len(df),
            'unique_patients': df['patient_id'].nunique() if 'patient_id' in df.columns else 0,
        }

        # 按记录类型统计
        if 'record_type' in df.columns:
            stats['by_record_type'] = df['record_type'].value_counts().to_dict()

        # 按科室统计
        if 'department' in df.columns:
            stats['by_department'] = df['department'].value_counts().to_dict()

        # 按病区统计
        if 'ward' in df.columns:
            stats['by_ward'] = df['ward'].value_counts().to_dict()

        # 按护理级别统计
        if 'nursing_level' in df.columns:
            stats['by_nursing_level'] = df['nursing_level'].value_counts().to_dict()

        # 按护士统计
        if 'nurse_id' in df.columns:
            stats['unique_nurses'] = df['nurse_id'].nunique()
            stats['records_by_nurse'] = df['nurse_id'].value_counts().to_dict()

        # 时间范围
        if 'record_time' in df.columns:
            stats['time_range'] = {
                'start': df['record_time'].min().isoformat() if not df['record_time'].isna().all() else None,
                'end': df['record_time'].max().isoformat() if not df['record_time'].isna().all() else None,
            }

        # 生命体征异常统计
        if 'temperature' in df.columns:
            temp = df['temperature'].dropna()
            if len(temp) > 0:
                stats['temperature_abnormal'] = {
                    'fever': int((temp >= 37.3).sum()),  # 发热
                    'hypothermia': int((temp < 35.0).sum()),  # 体温过低
                }

        if 'spo2' in df.columns:
            spo2 = df['spo2'].dropna()
            if len(spo2) > 0:
                stats['spo2_abnormal'] = int((spo2 < 90).sum())  # 低氧

        if 'pain_score' in df.columns:
            pain = df['pain_score'].dropna()
            if len(pain) > 0:
                stats['pain_distribution'] = {
                    'none': int((pain == 0).sum()),
                    'mild': int(((pain >= 1) & (pain <= 3)).sum()),
                    'moderate': int(((pain >= 4) & (pain <= 6)).sum()),
                    'severe': int((pain >= 7).sum()),
                }

        return stats

    def get_risk_assessment_summary(self) -> pd.DataFrame:
        """
        获取风险评估汇总

        Returns:
            风险评估汇总 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data

        # 筛选有风险评估字段的记录
        risk_cols = ['fall_risk', 'pressure_ulcer_risk']
        available_cols = [col for col in risk_cols if col in df.columns]

        if not available_cols:
            return pd.DataFrame()

        # 按患者汇总最新风险评估
        result = df.groupby('patient_id').agg({
            'patient_name': 'first',
            'department': 'first',
            'ward': 'first',
            'bed_no': 'first',
            **{col: 'last' for col in available_cols},
            'record_time': 'max'
        }).reset_index()

        return result
