"""
台账加载器模块
提供各类医院业务台账的统一加载接口
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Union
import pandas as pd


class LedgerLoaderError(Exception):
    """台账加载器异常基类"""
    pass


class FileNotFoundError(LedgerLoaderError):
    """文件不存在"""
    pass


class FormatError(LedgerLoaderError):
    """格式错误"""
    pass


class ValidationError(LedgerLoaderError):
    """数据验证错误"""
    pass


class BaseLedgerLoader(ABC):
    """
    台账加载器抽象基类
    所有具体台账加载器必须继承此类
    """

    # 标准字段名映射（子类可覆盖）
    STANDARD_FIELDS = {
        'patient_id': '患者ID',
        'patient_name': '患者姓名',
        'record_time': '记录时间',
        'department': '科室',
        'doctor_id': '医生ID',
        'doctor_name': '医生姓名',
    }

    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """
        初始化加载器

        Args:
            field_mapping: 字段名映射字典 {源字段名: 标准字段名}
        """
        self.field_mapping = field_mapping or {}
        self._data: Optional[pd.DataFrame] = None

    @abstractmethod
    def load(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """
        加载台账数据

        Args:
            file_path: 台账文件路径

        Returns:
            DataFrame，包含标准字段的台账数据

        Raises:
            FileNotFoundError: 文件不存在
            FormatError: 格式错误
            ValidationError: 数据验证失败
        """
        pass

    @abstractmethod
    def get_supported_extensions(self) -> List[str]:
        """
        获取支持的文件扩展名列表

        Returns:
            扩展名列表（如 ['.csv', '.xlsx']）
        """
        pass

    def _apply_field_mapping(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        应用字段名映射

        Args:
            df: 原始数据

        Returns:
            映射后的数据
        """
        if not self.field_mapping:
            return df

        # 创建列名映射（只映射存在的列）
        rename_dict = {}
        for src_col, std_col in self.field_mapping.items():
            if src_col in df.columns:
                rename_dict[src_col] = std_col

        if rename_dict:
            df = df.rename(columns=rename_dict)

        return df

    def _validate_required_fields(self, df: pd.DataFrame, required_fields: List[str]) -> None:
        """
        验证必需字段是否存在

        Args:
            df: 数据
            required_fields: 必需字段列表

        Raises:
            ValidationError: 缺少必需字段
        """
        missing = [f for f in required_fields if f not in df.columns]
        if missing:
            raise ValidationError(f"缺少必需字段: {', '.join(missing)}")

    def _standardize_datetime(self, df: pd.DataFrame, datetime_cols: List[str]) -> pd.DataFrame:
        """
        标准化日期时间字段

        Args:
            df: 数据
            datetime_cols: 日期时间字段列表

        Returns:
            标准化后的数据
        """
        for col in datetime_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        return df

    def get_data(self) -> Optional[pd.DataFrame]:
        """
        获取已加载的数据

        Returns:
            DataFrame 或 None（如果未加载）
        """
        return self._data


class HisOrderLoader(BaseLedgerLoader):
    """
    HIS 医嘱台账加载器
    支持 CSV/Excel 格式的医嘱数据
    """

    # HIS 医嘱标准字段
    STANDARD_FIELDS = {
        'patient_id': '患者ID',
        'patient_name': '患者姓名',
        'order_id': '医嘱ID',
        'order_time': '医嘱时间',
        'order_type': '医嘱类型',  # 长期/临时/备用
        'order_category': '医嘱类别',  # 药品/检验/检查/护理/手术等
        'department': '开单科室',
        'ward': '病区',
        'bed_no': '床号',
        'doctor_id': '开单医生ID',
        'doctor_name': '开单医生',
        'order_content': '医嘱内容',
        'dosage': '剂量',
        'unit': '单位',
        'frequency': '频次',
        'route': '给药途径',
        'status': '医嘱状态',  # 已执行/未执行/已停止等
    }

    # 默认字段映射（常见 HIS 系统字段名 → 标准字段名）
    DEFAULT_FIELD_MAPPING = {
        # 患者信息
        'PatientID': 'patient_id',
        '患者ID': 'patient_id',
        '病历号': 'patient_id',
        '住院号': 'patient_id',
        '门诊号': 'patient_id',
        'PatientName': 'patient_name',
        '患者姓名': 'patient_name',
        '姓名': 'patient_name',

        # 医嘱信息
        'OrderID': 'order_id',
        '医嘱ID': 'order_id',
        '医嘱编号': 'order_id',
        'OrderTime': 'order_time',
        '医嘱时间': 'order_time',
        '开嘱时间': 'order_time',
        '医嘱日期': 'order_time',

        # 医嘱类型
        'OrderType': 'order_type',
        '医嘱类型': 'order_type',
        '医嘱性质': 'order_type',
        '长期/临时': 'order_type',

        # 医嘱类别
        'OrderCategory': 'order_category',
        '医嘱类别': 'order_category',
        '医嘱分类': 'order_category',
        '项目类别': 'order_category',

        # 科室病区
        'Department': 'department',
        '开单科室': 'department',
        '科室': 'department',
        'Dept': 'department',
        'Ward': 'ward',
        '病区': 'ward',
        'BedNo': 'bed_no',
        '床号': 'bed_no',
        '床位': 'bed_no',

        # 医生信息
        'DoctorID': 'doctor_id',
        '开单医生ID': 'doctor_id',
        '医生工号': 'doctor_id',
        'DoctorName': 'doctor_name',
        '开单医生': 'doctor_name',
        '医生姓名': 'doctor_name',
        '医师': 'doctor_name',

        # 医嘱内容
        'OrderContent': 'order_content',
        '医嘱内容': 'order_content',
        '项目名称': 'order_content',
        '药品名称': 'order_content',
        '医嘱项目': 'order_content',

        # 剂量
        'Dosage': 'dosage',
        '剂量': 'dosage',
        '用量': 'dosage',
        'Unit': 'unit',
        '单位': 'unit',

        # 频次和途径
        'Frequency': 'frequency',
        '频次': 'frequency',
        '用法': 'frequency',
        'Route': 'route',
        '给药途径': 'route',
        '途径': 'route',

        # 状态
        'Status': 'status',
        '医嘱状态': 'status',
        '状态': 'status',
        '执行状态': 'status',
    }

    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """
        初始化 HIS 医嘱加载器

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
        加载 HIS 医嘱台账数据

        Args:
            file_path: 医嘱文件路径（CSV/Excel）

        Returns:
            DataFrame，包含标准字段的医嘱数据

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
        df = self._standardize_datetime(df, ['order_time'])

        # 验证必需字段
        self._validate_required_fields(df, ['patient_id', 'order_time', 'order_content'])

        # 存储数据
        self._data = df

        return df

    def filter_by_time_range(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> pd.DataFrame:
        """
        按时间范围过滤医嘱

        Args:
            start_time: 开始时间（ISO 格式字符串）
            end_time: 结束时间（ISO 格式字符串）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data.copy()

        if start_time and 'order_time' in df.columns:
            start = pd.to_datetime(start_time)
            df = df[df['order_time'] >= start]

        if end_time and 'order_time' in df.columns:
            end = pd.to_datetime(end_time)
            df = df[df['order_time'] <= end]

        return df

    def filter_by_department(self, departments: List[str]) -> pd.DataFrame:
        """
        按科室过滤医嘱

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

    def filter_by_order_type(self, order_types: List[str]) -> pd.DataFrame:
        """
        按医嘱类型过滤

        Args:
            order_types: 医嘱类型列表（如 ['长期', '临时']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'order_type' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['order_type'].isin(order_types)].copy()

    def get_patient_orders(self, patient_id: str) -> pd.DataFrame:
        """
        获取指定患者的所有医嘱

        Args:
            patient_id: 患者ID

        Returns:
            该患者的医嘱 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        return self._data[self._data['patient_id'] == patient_id].copy()

    def get_statistics(self) -> Dict:
        """
        获取医嘱统计信息

        Returns:
            统计信息字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data

        stats = {
            'total_orders': len(df),
            'unique_patients': df['patient_id'].nunique() if 'patient_id' in df.columns else 0,
        }

        # 按医嘱类型统计
        if 'order_type' in df.columns:
            stats['by_order_type'] = df['order_type'].value_counts().to_dict()

        # 按科室统计
        if 'department' in df.columns:
            stats['by_department'] = df['department'].value_counts().to_dict()

        # 按医嘱类别统计
        if 'order_category' in df.columns:
            stats['by_order_category'] = df['order_category'].value_counts().to_dict()

        # 时间范围
        if 'order_time' in df.columns:
            stats['time_range'] = {
                'start': df['order_time'].min().isoformat() if not df['order_time'].isna().all() else None,
                'end': df['order_time'].max().isoformat() if not df['order_time'].isna().all() else None,
            }

        return stats
