"""
计费台账加载器模块
实现住院/门诊计费数据的加载和标准化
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


class BillingLoader(BaseLedgerLoader):
    """
    计费台账加载器
    支持 CSV/Excel 格式的住院/门诊计费数据
    """

    # 计费标准字段
    STANDARD_FIELDS = {
        'patient_id': '患者ID',
        'patient_name': '患者姓名',
        'visit_type': '就诊类型',  # 住院/门诊
        'billing_id': '计费ID',
        'billing_time': '计费时间',
        'item_code': '项目编码',
        'item_name': '项目名称',
        'item_category': '项目类别',  # 药品/检验/检查/治疗/材料等
        'unit_price': '单价',
        'quantity': '数量',
        'unit': '单位',
        'amount': '金额',
        'department': '开单科室',
        'doctor_id': '开单医生ID',
        'doctor_name': '开单医生',
        'billing_status': '计费状态',  # 已计费/已退费/已结算等
        'insurance_type': '医保类型',  # 职工医保/居民医保/自费等
        'settlement_time': '结算时间',
    }

    # 默认字段映射（常见 HIS 计费系统字段名 → 标准字段名）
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

        # 就诊类型
        'VisitType': 'visit_type',
        '就诊类型': 'visit_type',
        '就诊方式': 'visit_type',
        '住院/门诊': 'visit_type',

        # 计费信息
        'BillingID': 'billing_id',
        '计费ID': 'billing_id',
        '计费编号': 'billing_id',
        '费用序号': 'billing_id',
        'BillingTime': 'billing_time',
        '计费时间': 'billing_time',
        '计费日期': 'billing_time',
        '费用日期': 'billing_time',
        '发生时间': 'billing_time',

        # 项目信息
        'ItemCode': 'item_code',
        '项目编码': 'item_code',
        '收费编码': 'item_code',
        'ItemName': 'item_name',
        '项目名称': 'item_name',
        '收费项目': 'item_name',
        '费用名称': 'item_name',
        'ItemCategory': 'item_category',
        '项目类别': 'item_category',
        '费用类别': 'item_category',
        '收费类别': 'item_category',

        # 价格和数量
        'UnitPrice': 'unit_price',
        '单价': 'unit_price',
        '价格': 'unit_price',
        'Quantity': 'quantity',
        '数量': 'quantity',
        '计费数量': 'quantity',
        'Unit': 'unit',
        '单位': 'unit',
        'Amount': 'amount',
        '金额': 'amount',
        '费用金额': 'amount',
        '合计金额': 'amount',

        # 科室医生
        'Department': 'department',
        '开单科室': 'department',
        '科室': 'department',
        'Dept': 'department',
        'DoctorID': 'doctor_id',
        '开单医生ID': 'doctor_id',
        '医生工号': 'doctor_id',
        'DoctorName': 'doctor_name',
        '开单医生': 'doctor_name',
        '医生姓名': 'doctor_name',
        '医师': 'doctor_name',

        # 状态
        'BillingStatus': 'billing_status',
        '计费状态': 'billing_status',
        '费用状态': 'billing_status',
        '状态': 'billing_status',

        # 医保信息
        'InsuranceType': 'insurance_type',
        '医保类型': 'insurance_type',
        '医保类别': 'insurance_type',
        '结算类型': 'insurance_type',
        'SettlementTime': 'settlement_time',
        '结算时间': 'settlement_time',
        '结算日期': 'settlement_time',
    }

    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """
        初始化计费加载器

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
        加载计费台账数据

        Args:
            file_path: 计费文件路径（CSV/Excel）

        Returns:
            DataFrame，包含标准字段的计费数据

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
        df = self._standardize_datetime(df, ['billing_time', 'settlement_time'])

        # 标准化数值字段
        df = self._standardize_numeric(df, ['unit_price', 'quantity', 'amount'])

        # 验证必需字段
        self._validate_required_fields(df, ['patient_id', 'billing_time', 'item_name', 'amount'])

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
        按时间范围过滤计费记录

        Args:
            start_time: 开始时间（ISO 格式字符串）
            end_time: 结束时间（ISO 格式字符串）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data.copy()

        if start_time and 'billing_time' in df.columns:
            start = pd.to_datetime(start_time)
            df = df[df['billing_time'] >= start]

        if end_time and 'billing_time' in df.columns:
            end = pd.to_datetime(end_time)
            df = df[df['billing_time'] <= end]

        return df

    def filter_by_department(self, departments: List[str]) -> pd.DataFrame:
        """
        按科室过滤计费记录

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

    def filter_by_visit_type(self, visit_types: List[str]) -> pd.DataFrame:
        """
        按就诊类型过滤

        Args:
            visit_types: 就诊类型列表（如 ['住院', '门诊']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'visit_type' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['visit_type'].isin(visit_types)].copy()

    def filter_by_item_category(self, categories: List[str]) -> pd.DataFrame:
        """
        按项目类别过滤

        Args:
            categories: 项目类别列表（如 ['药品', '检验', '检查']）

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if 'item_category' not in self._data.columns:
            return self._data.copy()

        return self._data[self._data['item_category'].isin(categories)].copy()

    def filter_by_amount_range(
        self,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None
    ) -> pd.DataFrame:
        """
        按金额范围过滤

        Args:
            min_amount: 最小金额
            max_amount: 最大金额

        Returns:
            过滤后的 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data.copy()

        if min_amount is not None and 'amount' in df.columns:
            df = df[df['amount'] >= min_amount]

        if max_amount is not None and 'amount' in df.columns:
            df = df[df['amount'] <= max_amount]

        return df

    def get_patient_billing(self, patient_id: str) -> pd.DataFrame:
        """
        获取指定患者的所有计费记录

        Args:
            patient_id: 患者ID

        Returns:
            该患者的计费 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        return self._data[self._data['patient_id'] == patient_id].copy()

    def get_statistics(self) -> Dict:
        """
        获取计费统计信息

        Returns:
            统计信息字典
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        df = self._data

        stats = {
            'total_records': len(df),
            'unique_patients': df['patient_id'].nunique() if 'patient_id' in df.columns else 0,
            'total_amount': df['amount'].sum() if 'amount' in df.columns else 0,
            'avg_amount': df['amount'].mean() if 'amount' in df.columns else 0,
        }

        # 按就诊类型统计
        if 'visit_type' in df.columns:
            stats['by_visit_type'] = df['visit_type'].value_counts().to_dict()
            stats['amount_by_visit_type'] = df.groupby('visit_type')['amount'].sum().to_dict() if 'amount' in df.columns else {}

        # 按科室统计
        if 'department' in df.columns:
            stats['by_department'] = df['department'].value_counts().to_dict()
            stats['amount_by_department'] = df.groupby('department')['amount'].sum().to_dict() if 'amount' in df.columns else {}

        # 按项目类别统计
        if 'item_category' in df.columns:
            stats['by_item_category'] = df['item_category'].value_counts().to_dict()
            stats['amount_by_item_category'] = df.groupby('item_category')['amount'].sum().to_dict() if 'amount' in df.columns else {}

        # 按医保类型统计
        if 'insurance_type' in df.columns:
            stats['by_insurance_type'] = df['insurance_type'].value_counts().to_dict()
            stats['amount_by_insurance_type'] = df.groupby('insurance_type')['amount'].sum().to_dict() if 'amount' in df.columns else {}

        # 时间范围
        if 'billing_time' in df.columns:
            stats['time_range'] = {
                'start': df['billing_time'].min().isoformat() if not df['billing_time'].isna().all() else None,
                'end': df['billing_time'].max().isoformat() if not df['billing_time'].isna().all() else None,
            }

        return stats

    def get_top_items(self, top_n: int = 10, by: str = 'amount') -> pd.DataFrame:
        """
        获取计费金额或数量排名前N的项目

        Args:
            top_n: 返回前N项
            by: 排名依据，'amount' 或 'quantity'

        Returns:
            排名前N的项目 DataFrame
        """
        if self._data is None:
            raise LedgerLoaderError("请先调用 load() 加载数据")

        if by not in ['amount', 'quantity']:
            raise ValueError("by 参数必须是 'amount' 或 'quantity'")

        if by not in self._data.columns:
            return pd.DataFrame()

        if 'item_name' not in self._data.columns:
            return pd.DataFrame()

        # 按项目名称聚合
        agg_dict = {by: 'sum'}
        if 'quantity' in self._data.columns and by == 'amount':
            agg_dict['quantity'] = 'sum'

        result = self._data.groupby('item_name').agg(agg_dict).reset_index()
        result = result.sort_values(by=by, ascending=False).head(top_n)

        return result
