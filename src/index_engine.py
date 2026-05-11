"""
证据链索引引擎
将台账数据与飞检清单条目匹配，生成材料索引
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Union, Any
import pandas as pd
from datetime import datetime, timedelta


class IndexEngineError(Exception):
    """索引引擎异常基类"""
    pass


class NoDataError(IndexEngineError):
    """数据为空"""
    pass


class InvalidMatchCriteriaError(IndexEngineError):
    """匹配条件无效"""
    pass


@dataclass
class GapItem:
    """缺口项"""
    item_id: str
    category: str
    description: str
    missing_fields: List[str]
    gap_level: str  # 'full' | 'partial' | 'suspected'
    suggested_action: str
    match_sources: List[str]
    match_count: int
    priority: int  # 1-3, 1最高


@dataclass
class GapDetectionResult:
    """缺口检测结果"""
    total_gaps: int
    full_gaps: int
    partial_gaps: int
    suspected_gaps: int
    gaps: List[GapItem]
    by_category: Dict[str, int]
    by_priority: Dict[int, int]


@dataclass
class EvidenceMatch:
    """证据匹配结果"""
    item_id: str
    category: str
    description: str
    matched: bool
    match_count: int
    matched_records: List[Dict[str, Any]]
    match_sources: List[str]
    match_rate: float
    missing_fields: List[str]
    gap_level: str  # 'none' | 'partial' | 'full'


@dataclass
class IndexResult:
    """索引结果"""
    total_items: int
    matched_items: int
    partial_items: int
    missing_items: int
    match_rate: float
    matches: List[EvidenceMatch]


class EvidenceIndexer:
    """
    证据链索引引擎
    将台账数据与飞检清单条目匹配
    """

    def __init__(self, time_window_defaults: Optional[Dict[str, int]] = None):
        """
        初始化索引引擎

        Args:
            time_window_defaults: 时间窗口默认值（小时）
                {'before': 小时数, 'after': 小时数}
        """
        self.time_window_defaults = time_window_defaults or {
            'before': 24,  # 默认前 24 小时
            'after': 24    # 默认后 24 小时
        }
        self._ledgers: Dict[str, pd.DataFrame] = {}

    def register_ledger(self, name: str, data: pd.DataFrame) -> None:
        """
        注册台账数据

        Args:
            name: 台账名称（如 'his_orders', 'billing', 'nursing', 'lis'）
            data: 台账 DataFrame
        """
        self._ledgers[name] = data

    def register_ledgers(self, ledgers: Dict[str, pd.DataFrame]) -> None:
        """
        批量注册台账数据

        Args:
            ledgers: 台账字典 {名称: DataFrame}
        """
        for name, data in ledgers.items():
            self.register_ledger(name, data)

    def index(self, inspection_list: pd.DataFrame) -> IndexResult:
        """
        执行索引操作

        Args:
            inspection_list: 飞检清单 DataFrame

        Returns:
            IndexResult 索引结果

        Raises:
            NoDataError: 数据为空
        """
        if len(inspection_list) == 0:
            raise NoDataError("飞检清单为空")

        matches: List[EvidenceMatch] = []

        for _, item in inspection_list.iterrows():
            match = self._index_item(item)
            matches.append(match)

        # 统计结果
        total = len(matches)
        matched = sum(1 for m in matches if m.matched and m.gap_level == 'none')
        partial = sum(1 for m in matches if m.gap_level == 'partial')
        missing = sum(1 for m in matches if m.gap_level == 'full')

        match_rate = matched / total if total > 0 else 0.0

        return IndexResult(
            total_items=total,
            matched_items=matched,
            partial_items=partial,
            missing_items=missing,
            match_rate=match_rate,
            matches=matches
        )

    def _index_item(self, item: pd.Series) -> EvidenceMatch:
        """
        索引单个检查条目

        Args:
            item: 飞检清单条目

        Returns:
            EvidenceMatch 匹配结果
        """
        item_id = str(item.get('item_id', ''))
        category = str(item.get('category', ''))
        description = str(item.get('description', ''))
        required_fields = item.get('required_fields', [])
        related_tables = item.get('related_tables', [])
        time_window = item.get('time_window', {})
        match_criteria = item.get('match_criteria', {})

        # 确保 required_fields 是列表
        if isinstance(required_fields, str):
            required_fields = [f.strip() for f in required_fields.split(';') if f.strip()]

        # 确保 related_tables 是列表
        if isinstance(related_tables, str):
            related_tables = [t.strip() for t in related_tables.split(';') if t.strip()]

        # 收集匹配记录
        all_matched_records: List[Dict[str, Any]] = []
        all_match_sources: Set[str] = set()
        all_missing_fields: Set[str] = set()

        # 按关联表匹配
        for table_name in related_tables:
            if table_name not in self._ledgers:
                continue

            ledger_data = self._ledgers[table_name]

            if len(ledger_data) == 0:
                continue

            # 执行匹配
            matched_records = self._match_records(
                item_id=item_id,
                ledger_data=ledger_data,
                table_name=table_name,
                match_criteria=match_criteria,
                time_window=time_window
            )

            if matched_records:
                all_matched_records.extend(matched_records)
                all_match_sources.add(table_name)

        # 检查必需字段
        if required_fields:
            for req_field in required_fields:
                field_found = False
                for record in all_matched_records:
                    if req_field in record and record[req_field] is not None:
                        field_found = True
                        break
                if not field_found:
                    all_missing_fields.add(req_field)

        # 计算匹配率和缺口等级
        match_count = len(all_matched_records)
        matched = match_count > 0

        if match_count == 0:
            gap_level = 'full'
        elif len(all_missing_fields) > 0:
            gap_level = 'partial'
        else:
            gap_level = 'none'

        # 计算匹配率
        if required_fields:
            match_rate = 1.0 - (len(all_missing_fields) / len(required_fields))
        else:
            match_rate = 1.0 if matched else 0.0

        return EvidenceMatch(
            item_id=item_id,
            category=category,
            description=description,
            matched=matched,
            match_count=match_count,
            matched_records=all_matched_records[:10],  # 限制返回记录数
            match_sources=list(all_match_sources),
            match_rate=match_rate,
            missing_fields=list(all_missing_fields),
            gap_level=gap_level
        )

    def _match_records(
        self,
        item_id: str,
        ledger_data: pd.DataFrame,
        table_name: str,
        match_criteria: Dict[str, Any],
        time_window: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """
        匹配台账记录

        Args:
            item_id: 检查条目ID
            ledger_data: 台账数据
            table_name: 台账名称
            match_criteria: 匹配条件
            time_window: 时间窗口

        Returns:
            匹配的记录列表
        """
        result_df = ledger_data.copy()

        # 1. 按患者ID匹配
        if 'patient_id' in match_criteria:
            patient_ids = match_criteria['patient_id']
            if isinstance(patient_ids, str):
                patient_ids = [patient_ids]
            result_df = self._match_by_patient_id(result_df, patient_ids)

        # 2. 按时间窗口匹配
        if 'reference_time' in match_criteria and 'time_field' in match_criteria:
            result_df = self._match_by_time_window(
                result_df,
                match_criteria['reference_time'],
                match_criteria['time_field'],
                time_window
            )

        # 3. 按字段值匹配
        if 'field_values' in match_criteria:
            result_df = self._match_by_field_values(result_df, match_criteria['field_values'])

        # 4. 按科室匹配
        if 'department' in match_criteria:
            departments = match_criteria['department']
            if isinstance(departments, str):
                departments = [departments]
            result_df = self._match_by_department(result_df, departments)

        # 5. 按医嘱类型匹配
        if 'order_type' in match_criteria:
            order_types = match_criteria['order_type']
            if isinstance(order_types, str):
                order_types = [order_types]
            result_df = self._match_by_order_type(result_df, order_types)

        # 6. 按项目类别匹配
        if 'item_category' in match_criteria:
            categories = match_criteria['item_category']
            if isinstance(categories, str):
                categories = [categories]
            result_df = self._match_by_item_category(result_df, categories)

        # 7. 按记录类型匹配
        if 'record_type' in match_criteria:
            record_types = match_criteria['record_type']
            if isinstance(record_types, str):
                record_types = [record_types]
            result_df = self._match_by_record_type(result_df, record_types)

        # 8. 按检验项目匹配
        if 'test_items' in match_criteria:
            test_items = match_criteria['test_items']
            if isinstance(test_items, str):
                test_items = [test_items]
            result_df = self._match_by_test_items(result_df, test_items)

        # 转换为记录列表
        records = result_df.to_dict('records')

        # 清理 NaN 值
        cleaned_records = []
        for record in records:
            cleaned = {k: v for k, v in record.items()
                      if not (pd.isna(v) if isinstance(v, float) else False)}
            cleaned['_source_table'] = table_name
            cleaned_records.append(cleaned)

        return cleaned_records

    def _match_by_patient_id(
        self,
        df: pd.DataFrame,
        patient_ids: List[str]
    ) -> pd.DataFrame:
        """
        按患者ID匹配

        Args:
            df: 台账数据
            patient_ids: 患者ID列表

        Returns:
            匹配后的 DataFrame
        """
        if 'patient_id' not in df.columns:
            return df

        return df[df['patient_id'].isin(patient_ids)]

    def _match_by_time_window(
        self,
        df: pd.DataFrame,
        reference_time: str,
        time_field: str,
        time_window: Dict[str, str]
    ) -> pd.DataFrame:
        """
        按时间窗口匹配

        Args:
            df: 台账数据
            reference_time: 参考时间（ISO 格式）
            time_field: 时间字段名
            time_window: 时间窗口 {'before': 小时数, 'after': 小时数}

        Returns:
            匹配后的 DataFrame
        """
        if time_field not in df.columns:
            return df

        try:
            ref_time = pd.to_datetime(reference_time)
        except Exception:
            return df

        # 获取时间窗口
        before_hours = time_window.get('before', self.time_window_defaults['before'])
        after_hours = time_window.get('after', self.time_window_defaults['after'])

        # 计算时间范围
        start_time = ref_time - timedelta(hours=before_hours)
        end_time = ref_time + timedelta(hours=after_hours)

        # 确保时间字段是 datetime 类型
        df = df.copy()
        df[time_field] = pd.to_datetime(df[time_field], errors='coerce')

        # 过滤
        mask = (df[time_field] >= start_time) & (df[time_field] <= end_time)
        return df[mask]

    def _match_by_field_values(
        self,
        df: pd.DataFrame,
        field_values: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        按字段值匹配

        Args:
            df: 台账数据
            field_values: 字段值映射 {字段名: 值或值列表}

        Returns:
            匹配后的 DataFrame
        """
        result_df = df.copy()

        for field_name, field_value in field_values.items():
            if field_name not in result_df.columns:
                continue

            if isinstance(field_value, list):
                result_df = result_df[result_df[field_name].isin(field_value)]
            else:
                result_df = result_df[result_df[field_name] == field_value]

        return result_df

    def _match_by_department(
        self,
        df: pd.DataFrame,
        departments: List[str]
    ) -> pd.DataFrame:
        """
        按科室匹配

        Args:
            df: 台账数据
            departments: 科室列表

        Returns:
            匹配后的 DataFrame
        """
        if 'department' not in df.columns:
            return df

        return df[df['department'].isin(departments)]

    def _match_by_order_type(
        self,
        df: pd.DataFrame,
        order_types: List[str]
    ) -> pd.DataFrame:
        """
        按医嘱类型匹配

        Args:
            df: 台账数据
            order_types: 医嘱类型列表

        Returns:
            匹配后的 DataFrame
        """
        if 'order_type' not in df.columns:
            return df

        return df[df['order_type'].isin(order_types)]

    def _match_by_item_category(
        self,
        df: pd.DataFrame,
        categories: List[str]
    ) -> pd.DataFrame:
        """
        按项目类别匹配

        Args:
            df: 台账数据
            categories: 项目类别列表

        Returns:
            匹配后的 DataFrame
        """
        # 尝试不同的类别字段名
        category_fields = ['item_category', 'order_category', 'category']

        for field in category_fields:
            if field in df.columns:
                return df[df[field].isin(categories)]

        return df

    def _match_by_record_type(
        self,
        df: pd.DataFrame,
        record_types: List[str]
    ) -> pd.DataFrame:
        """
        按记录类型匹配（护理记录）

        Args:
            df: 台账数据
            record_types: 记录类型列表

        Returns:
            匹配后的 DataFrame
        """
        if 'record_type' not in df.columns:
            return df

        return df[df['record_type'].isin(record_types)]

    def _match_by_test_items(
        self,
        df: pd.DataFrame,
        test_items: List[str]
    ) -> pd.DataFrame:
        """
        按检验项目匹配

        Args:
            df: 台账数据
            test_items: 检验项目列表

        Returns:
            匹配后的 DataFrame
        """
        # 尝试不同的检验项目字段名
        item_fields = ['test_item', 'item_name', 'order_content']

        for field in item_fields:
            if field in df.columns:
                # 支持模糊匹配
                pattern = '|'.join(test_items)
                return df[df[field].str.contains(pattern, case=False, na=False)]

        return df

    def get_statistics(self, result: IndexResult) -> Dict[str, Any]:
        """
        获取索引统计信息

        Args:
            result: 索引结果

        Returns:
            统计信息字典
        """
        stats = {
            'total_items': result.total_items,
            'matched_items': result.matched_items,
            'partial_items': result.partial_items,
            'missing_items': result.missing_items,
            'match_rate': result.match_rate,
            'by_category': {},
            'by_gap_level': {
                'none': 0,
                'partial': 0,
                'full': 0
            },
            'by_source': {}
        }

        # 按类别统计
        for match in result.matches:
            category = match.category
            if category not in stats['by_category']:
                stats['by_category'][category] = {
                    'total': 0,
                    'matched': 0,
                    'partial': 0,
                    'missing': 0
                }

            stats['by_category'][category]['total'] += 1
            if match.gap_level == 'none':
                stats['by_category'][category]['matched'] += 1
            elif match.gap_level == 'partial':
                stats['by_category'][category]['partial'] += 1
            else:
                stats['by_category'][category]['missing'] += 1

        # 按缺口等级统计
        for match in result.matches:
            stats['by_gap_level'][match.gap_level] += 1

        # 按数据源统计
        for match in result.matches:
            for source in match.match_sources:
                if source not in stats['by_source']:
                    stats['by_source'][source] = 0
                stats['by_source'][source] += 1

        return stats

    def _detect_gaps(self, index_result: IndexResult) -> GapDetectionResult:
        """
        检测缺口

        Args:
            index_result: 索引结果

        Returns:
            GapDetectionResult 缺口检测结果
        """
        gaps: List[GapItem] = []

        for match in index_result.matches:
            # 只处理有缺口的条目
            if match.gap_level == 'none':
                continue

            # 确定缺口等级（转换为 suspected 如果匹配但字段缺失）
            if match.matched and match.missing_fields:
                gap_level = 'partial'
            elif match.matched:
                gap_level = 'suspected'  # 有匹配但可能数据质量有问题
            else:
                gap_level = 'full'

            # 生成建议操作
            suggested_action = self._generate_suggested_action(
                gap_level=gap_level,
                missing_fields=match.missing_fields,
                match_sources=match.match_sources,
                category=match.category
            )

            # 计算优先级
            priority = self._calculate_gap_priority(
                gap_level=gap_level,
                category=match.category,
                missing_fields_count=len(match.missing_fields)
            )

            gap_item = GapItem(
                item_id=match.item_id,
                category=match.category,
                description=match.description,
                missing_fields=match.missing_fields,
                gap_level=gap_level,
                suggested_action=suggested_action,
                match_sources=match.match_sources,
                match_count=match.match_count,
                priority=priority
            )
            gaps.append(gap_item)

        # 按优先级排序
        gaps.sort(key=lambda x: (x.priority, x.gap_level))

        # 统计
        full_gaps = sum(1 for g in gaps if g.gap_level == 'full')
        partial_gaps = sum(1 for g in gaps if g.gap_level == 'partial')
        suspected_gaps = sum(1 for g in gaps if g.gap_level == 'suspected')

        # 按类别统计
        by_category: Dict[str, int] = {}
        for gap in gaps:
            if gap.category not in by_category:
                by_category[gap.category] = 0
            by_category[gap.category] += 1

        # 按优先级统计
        by_priority: Dict[int, int] = {1: 0, 2: 0, 3: 0}
        for gap in gaps:
            by_priority[gap.priority] += 1

        return GapDetectionResult(
            total_gaps=len(gaps),
            full_gaps=full_gaps,
            partial_gaps=partial_gaps,
            suspected_gaps=suspected_gaps,
            gaps=gaps,
            by_category=by_category,
            by_priority=by_priority
        )

    def detect_gaps(self, inspection_list: pd.DataFrame) -> GapDetectionResult:
        """
        检测缺口（公开接口）

        Args:
            inspection_list: 飞检清单 DataFrame

        Returns:
            GapDetectionResult 缺口检测结果
        """
        index_result = self.index(inspection_list)
        return self._detect_gaps(index_result)

    def _generate_suggested_action(
        self,
        gap_level: str,
        missing_fields: List[str],
        match_sources: List[str],
        category: str
    ) -> str:
        """
        生成建议操作

        Args:
            gap_level: 缺口等级
            missing_fields: 缺失字段列表
            match_sources: 匹配的数据源
            category: 类别

        Returns:
            建议操作文本
        """
        if gap_level == 'full':
            if not match_sources:
                return f"需补充{category}相关台账数据，无任何匹配记录"
            else:
                return f"需检查{category}台账数据完整性，当前无匹配记录"

        elif gap_level == 'partial':
            fields_str = '、'.join(missing_fields[:3])
            if len(missing_fields) > 3:
                fields_str += f"等{len(missing_fields)}个字段"
            return f"需补充字段：{fields_str}，已有部分匹配记录"

        else:  # suspected
            return f"数据质量待核实，建议检查{category}台账数据准确性"

    def _calculate_gap_priority(
        self,
        gap_level: str,
        category: str,
        missing_fields_count: int
    ) -> int:
        """
        计算缺口优先级

        Args:
            gap_level: 缺口等级
            category: 类别
            missing_fields_count: 缺失字段数量

        Returns:
            优先级 1-3（1最高）
        """
        # 完全缺失优先级最高
        if gap_level == 'full':
            return 1

        # 部分缺失根据缺失字段数量判断
        if gap_level == 'partial':
            if missing_fields_count >= 3:
                return 1
            elif missing_fields_count >= 1:
                return 2

        # 可疑情况优先级最低
        return 3

    def get_gap_summary(self, gap_result: GapDetectionResult) -> str:
        """
        获取缺口摘要文本

        Args:
            gap_result: 缺口检测结果

        Returns:
            摘要文本
        """
        lines = [
            f"缺口检测摘要：",
            f"  总缺口数：{gap_result.total_gaps}",
            f"  完全缺失：{gap_result.full_gaps}",
            f"  部分缺失：{gap_result.partial_gaps}",
            f"  可疑数据：{gap_result.suspected_gaps}",
            "",
            "按类别统计："
        ]

        for category, count in sorted(gap_result.by_category.items()):
            lines.append(f"  {category}：{count}")

        lines.append("")
        lines.append("按优先级统计：")
        lines.append(f"  高优先级（需立即处理）：{gap_result.by_priority[1]}")
        lines.append(f"  中优先级（建议处理）：{gap_result.by_priority[2]}")
        lines.append(f"  低优先级（可选处理）：{gap_result.by_priority[3]}")

        return "\n".join(lines)
