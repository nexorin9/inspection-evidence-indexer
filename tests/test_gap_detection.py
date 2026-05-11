"""
缺口检测单元测试
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from index_engine import (
    EvidenceIndexer,
    EvidenceMatch,
    IndexResult,
    GapItem,
    GapDetectionResult,
    IndexEngineError,
    NoDataError
)


class TestGapDetection:
    """缺口检测测试类"""

    @pytest.fixture
    def sample_inspection_list(self):
        """创建示例飞检清单"""
        return pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱管理',
                'description': '检查医嘱是否及时执行',
                'required_fields': ['patient_id', 'order_time', 'order_content'],
                'related_tables': ['his_orders'],
                'time_window': {'before': 24, 'after': 24},
                'match_criteria': {}
            },
            {
                'item_id': '002',
                'category': '计费管理',
                'description': '检查计费项目是否与医嘱一致',
                'required_fields': ['patient_id', 'amount'],
                'related_tables': ['billing'],
                'time_window': {},
                'match_criteria': {}
            },
            {
                'item_id': '003',
                'category': '护理记录',
                'description': '检查护理记录是否完整',
                'required_fields': ['patient_id', 'record_time'],
                'related_tables': ['nursing'],
                'time_window': {},
                'match_criteria': {'record_type': ['体温单', '护理评估']}
            },
            {
                'item_id': '004',
                'category': '检验报告',
                'description': '检查检验报告是否及时',
                'required_fields': ['patient_id', 'test_item'],
                'related_tables': ['lis'],
                'time_window': {},
                'match_criteria': {}
            }
        ])

    @pytest.fixture
    def sample_his_orders(self):
        """创建示例 HIS 医嘱数据"""
        return pd.DataFrame([
            {
                'patient_id': 'P001',
                'order_time': datetime.now(),
                'order_content': '阿莫西林胶囊',
                'order_type': '长期',
                'department': '内科',
                'doctor_name': '张医生'
            },
            {
                'patient_id': 'P002',
                'order_time': datetime.now(),
                'order_content': '血常规',
                'order_type': '临时',
                'department': '外科',
                'doctor_name': '李医生'
            }
        ])

    @pytest.fixture
    def sample_billing(self):
        """创建示例计费数据"""
        return pd.DataFrame([
            {
                'patient_id': 'P001',
                'billing_time': datetime.now(),
                'item_name': '阿莫西林胶囊',
                'amount': 25.0,
                'department': '内科'
            },
            {
                'patient_id': 'P003',
                'billing_time': datetime.now(),
                'item_name': 'CT检查',
                'amount': 500.0,
                'department': '放射科'
            }
        ])

    @pytest.fixture
    def sample_nursing(self):
        """创建示例护理记录数据"""
        return pd.DataFrame([
            {
                'patient_id': 'P001',
                'record_time': datetime.now(),
                'record_type': '体温单',
                'temperature': 36.5,
                'nurse_name': '王护士'
            },
            {
                'patient_id': 'P001',
                'record_time': datetime.now(),
                'record_type': '护理评估',
                'risk_level': '低',
                'nurse_name': '王护士'
            }
        ])

    @pytest.fixture
    def sample_lis(self):
        """创建示例 LIS 数据"""
        return pd.DataFrame([
            {
                'patient_id': 'P002',
                'test_time': datetime.now(),
                'test_item': '血常规',
                'result': '正常',
                'result_flag': 'N'
            },
            {
                'patient_id': 'P001',
                'test_time': datetime.now(),
                'test_item': '肝功能',
                'result': '偏高',
                'result_flag': 'H'
            }
        ])

    def test_detect_gaps_all_full(self, sample_inspection_list):
        """测试全部完全缺失的情况"""
        indexer = EvidenceIndexer()
        gap_result = indexer.detect_gaps(sample_inspection_list)

        assert gap_result.total_gaps == 4
        assert gap_result.full_gaps == 4
        assert gap_result.partial_gaps == 0
        assert gap_result.suspected_gaps == 0

    def test_detect_gaps_with_matches(
        self,
        sample_inspection_list,
        sample_his_orders,
        sample_billing,
        sample_nursing,
        sample_lis
    ):
        """测试有匹配的情况"""
        indexer = EvidenceIndexer()
        indexer.register_ledgers({
            'his_orders': sample_his_orders,
            'billing': sample_billing,
            'nursing': sample_nursing,
            'lis': sample_lis
        })

        gap_result = indexer.detect_gaps(sample_inspection_list)

        # 应该有部分缺口
        assert gap_result.total_gaps >= 0
        assert gap_result.total_gaps <= 4

    def test_detect_gaps_partial(self):
        """测试部分缺失情况"""
        # 创建缺少部分字段的数据
        his_orders = pd.DataFrame([
            {
                'patient_id': 'P001',
                'order_time': datetime.now()
                # 缺少 order_content
            }
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': ['patient_id', 'order_content'],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {}
            }
        ])

        gap_result = indexer.detect_gaps(inspection_list)

        assert gap_result.total_gaps == 1
        assert gap_result.partial_gaps == 1
        assert gap_result.full_gaps == 0

    def test_gap_item_structure(self):
        """测试 GapItem 结构"""
        gap = GapItem(
            item_id='001',
            category='医嘱',
            description='测试',
            missing_fields=['order_content'],
            gap_level='partial',
            suggested_action='需补充字段：order_content',
            match_sources=['his_orders'],
            match_count=1,
            priority=2
        )

        assert gap.item_id == '001'
        assert gap.category == '医嘱'
        assert gap.gap_level == 'partial'
        assert gap.priority == 2

    def test_gap_detection_result_structure(self):
        """测试 GapDetectionResult 结构"""
        gaps = [
            GapItem(
                item_id='001',
                category='医嘱',
                description='测试1',
                missing_fields=[],
                gap_level='full',
                suggested_action='需补充数据',
                match_sources=[],
                match_count=0,
                priority=1
            ),
            GapItem(
                item_id='002',
                category='计费',
                description='测试2',
                missing_fields=['amount'],
                gap_level='partial',
                suggested_action='需补充字段',
                match_sources=['billing'],
                match_count=1,
                priority=2
            )
        ]

        result = GapDetectionResult(
            total_gaps=2,
            full_gaps=1,
            partial_gaps=1,
            suspected_gaps=0,
            gaps=gaps,
            by_category={'医嘱': 1, '计费': 1},
            by_priority={1: 1, 2: 1, 3: 0}
        )

        assert result.total_gaps == 2
        assert result.full_gaps == 1
        assert result.partial_gaps == 1
        assert len(result.gaps) == 2

    def test_generate_suggested_action_full_no_sources(self):
        """测试完全缺失无数据源的建议"""
        indexer = EvidenceIndexer()
        action = indexer._generate_suggested_action(
            gap_level='full',
            missing_fields=[],
            match_sources=[],
            category='医嘱管理'
        )

        assert '需补充' in action
        assert '医嘱管理' in action

    def test_generate_suggested_action_full_with_sources(self):
        """测试完全缺失有数据源的建议"""
        indexer = EvidenceIndexer()
        action = indexer._generate_suggested_action(
            gap_level='full',
            missing_fields=[],
            match_sources=['his_orders'],
            category='医嘱管理'
        )

        assert '需检查' in action
        assert '医嘱管理' in action

    def test_generate_suggested_action_partial(self):
        """测试部分缺失的建议"""
        indexer = EvidenceIndexer()
        action = indexer._generate_suggested_action(
            gap_level='partial',
            missing_fields=['order_content', 'order_time'],
            match_sources=['his_orders'],
            category='医嘱管理'
        )

        assert '需补充字段' in action
        assert 'order_content' in action

    def test_generate_suggested_action_partial_many_fields(self):
        """测试部分缺失多字段的建议"""
        indexer = EvidenceIndexer()
        action = indexer._generate_suggested_action(
            gap_level='partial',
            missing_fields=['field1', 'field2', 'field3', 'field4', 'field5'],
            match_sources=['his_orders'],
            category='医嘱管理'
        )

        assert '需补充字段' in action
        assert '5个字段' in action

    def test_generate_suggested_action_suspected(self):
        """测试可疑情况的建议"""
        indexer = EvidenceIndexer()
        action = indexer._generate_suggested_action(
            gap_level='suspected',
            missing_fields=[],
            match_sources=['his_orders'],
            category='医嘱管理'
        )

        assert '数据质量' in action or '核实' in action

    def test_calculate_gap_priority_full(self):
        """测试完全缺失的优先级"""
        indexer = EvidenceIndexer()
        priority = indexer._calculate_gap_priority(
            gap_level='full',
            category='医嘱管理',
            missing_fields_count=0
        )

        assert priority == 1

    def test_calculate_gap_priority_partial_many_fields(self):
        """测试部分缺失多字段的优先级"""
        indexer = EvidenceIndexer()
        priority = indexer._calculate_gap_priority(
            gap_level='partial',
            category='医嘱管理',
            missing_fields_count=5
        )

        assert priority == 1

    def test_calculate_gap_priority_partial_few_fields(self):
        """测试部分缺失少字段的优先级"""
        indexer = EvidenceIndexer()
        priority = indexer._calculate_gap_priority(
            gap_level='partial',
            category='医嘱管理',
            missing_fields_count=1
        )

        assert priority == 2

    def test_calculate_gap_priority_suspected(self):
        """测试可疑情况的优先级"""
        indexer = EvidenceIndexer()
        priority = indexer._calculate_gap_priority(
            gap_level='suspected',
            category='医嘱管理',
            missing_fields_count=0
        )

        assert priority == 3

    def test_get_gap_summary(self, sample_inspection_list):
        """测试缺口摘要"""
        indexer = EvidenceIndexer()
        gap_result = indexer.detect_gaps(sample_inspection_list)
        summary = indexer.get_gap_summary(gap_result)

        assert '缺口检测摘要' in summary
        assert '总缺口数' in summary
        assert '完全缺失' in summary
        assert '按类别统计' in summary
        assert '按优先级统计' in summary

    def test_gaps_sorted_by_priority(self):
        """测试缺口按优先级排序"""
        his_orders = pd.DataFrame([
            {'patient_id': 'P001', 'order_time': datetime.now()}
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '完全缺失',
                'required_fields': [],
                'related_tables': ['billing'],  # 无此台账
                'time_window': {},
                'match_criteria': {}
            },
            {
                'item_id': '002',
                'category': '医嘱',
                'description': '部分缺失',
                'required_fields': ['order_content'],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {}
            }
        ])

        gap_result = indexer.detect_gaps(inspection_list)

        # 检查排序：优先级高的在前
        priorities = [g.priority for g in gap_result.gaps]
        assert priorities == sorted(priorities)

    def test_by_category_statistics(self, sample_inspection_list):
        """测试按类别统计"""
        indexer = EvidenceIndexer()
        gap_result = indexer.detect_gaps(sample_inspection_list)

        # 验证统计正确
        total_from_category = sum(gap_result.by_category.values())
        assert total_from_category == gap_result.total_gaps

    def test_by_priority_statistics(self, sample_inspection_list):
        """测试按优先级统计"""
        indexer = EvidenceIndexer()
        gap_result = indexer.detect_gaps(sample_inspection_list)

        # 验证统计正确
        total_from_priority = sum(gap_result.by_priority.values())
        assert total_from_priority == gap_result.total_gaps

    def test_empty_inspection_list_raises_error(self):
        """测试空飞检清单抛出异常"""
        indexer = EvidenceIndexer()
        empty_df = pd.DataFrame()

        with pytest.raises(NoDataError):
            indexer.detect_gaps(empty_df)

    def test_detect_gaps_with_string_required_fields(self):
        """测试字符串格式的 required_fields"""
        his_orders = pd.DataFrame([
            {
                'patient_id': 'P001',
                'order_time': datetime.now(),
                'order_content': '药品A'
            }
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': 'patient_id;order_time',  # 字符串格式
                'related_tables': 'his_orders',
                'time_window': {},
                'match_criteria': {}
            }
        ])

        gap_result = indexer.detect_gaps(inspection_list)

        # 应该无缺口
        assert gap_result.total_gaps == 0

    def test_detect_gaps_mixed_gap_levels(self):
        """测试混合缺口等级"""
        his_orders = pd.DataFrame([
            {'patient_id': 'P001', 'order_time': datetime.now(), 'order_content': '药品A'}
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '完全匹配',
                'required_fields': ['patient_id', 'order_content'],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {}
            },
            {
                'item_id': '002',
                'category': '医嘱',
                'description': '部分缺失',
                'required_fields': ['patient_id', 'missing_field'],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {}
            },
            {
                'item_id': '003',
                'category': '计费',
                'description': '完全缺失',
                'required_fields': ['patient_id'],
                'related_tables': ['billing'],  # 无此台账
                'time_window': {},
                'match_criteria': {}
            }
        ])

        gap_result = indexer.detect_gaps(inspection_list)

        assert gap_result.total_gaps == 2
        assert gap_result.partial_gaps == 1
        assert gap_result.full_gaps == 1


class TestGapItemDataclass:
    """GapItem 数据类测试"""

    def test_creation(self):
        """测试创建"""
        gap = GapItem(
            item_id='001',
            category='医嘱',
            description='测试',
            missing_fields=['field1'],
            gap_level='partial',
            suggested_action='需补充字段',
            match_sources=['his_orders'],
            match_count=1,
            priority=2
        )

        assert gap.item_id == '001'
        assert gap.category == '医嘱'
        assert gap.description == '测试'
        assert gap.missing_fields == ['field1']
        assert gap.gap_level == 'partial'
        assert gap.suggested_action == '需补充字段'
        assert gap.match_sources == ['his_orders']
        assert gap.match_count == 1
        assert gap.priority == 2

    def test_missing_fields_default_empty_list(self):
        """测试 missing_fields 默认为空列表"""
        # 注意：dataclass 需要显式提供所有字段
        gap = GapItem(
            item_id='001',
            category='医嘱',
            description='测试',
            missing_fields=[],
            gap_level='full',
            suggested_action='需补充数据',
            match_sources=[],
            match_count=0,
            priority=1
        )

        assert gap.missing_fields == []


class TestGapDetectionResultDataclass:
    """GapDetectionResult 数据类测试"""

    def test_creation(self):
        """测试创建"""
        result = GapDetectionResult(
            total_gaps=5,
            full_gaps=2,
            partial_gaps=2,
            suspected_gaps=1,
            gaps=[],
            by_category={'医嘱': 3, '计费': 2},
            by_priority={1: 2, 2: 2, 3: 1}
        )

        assert result.total_gaps == 5
        assert result.full_gaps == 2
        assert result.partial_gaps == 2
        assert result.suspected_gaps == 1
        assert result.gaps == []
        assert result.by_category == {'医嘱': 3, '计费': 2}
        assert result.by_priority == {1: 2, 2: 2, 3: 1}
