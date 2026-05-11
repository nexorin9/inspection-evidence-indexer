"""
证据链索引引擎单元测试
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
    IndexEngineError,
    NoDataError
)


class TestEvidenceIndexer:
    """EvidenceIndexer 测试类"""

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

    def test_init(self):
        """测试初始化"""
        indexer = EvidenceIndexer()
        assert indexer._ledgers == {}
        assert indexer.time_window_defaults['before'] == 24
        assert indexer.time_window_defaults['after'] == 24

    def test_init_with_custom_time_window(self):
        """测试自定义时间窗口初始化"""
        indexer = EvidenceIndexer(time_window_defaults={'before': 48, 'after': 12})
        assert indexer.time_window_defaults['before'] == 48
        assert indexer.time_window_defaults['after'] == 12

    def test_register_ledger(self, sample_his_orders):
        """测试注册台账"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)
        assert 'his_orders' in indexer._ledgers
        assert len(indexer._ledgers['his_orders']) == 2

    def test_register_ledgers(self, sample_his_orders, sample_billing):
        """测试批量注册台账"""
        indexer = EvidenceIndexer()
        indexer.register_ledgers({
            'his_orders': sample_his_orders,
            'billing': sample_billing
        })
        assert len(indexer._ledgers) == 2

    def test_index_empty_inspection_list(self):
        """测试空飞检清单"""
        indexer = EvidenceIndexer()
        empty_df = pd.DataFrame()
        with pytest.raises(NoDataError):
            indexer.index(empty_df)

    def test_index_no_matching_ledger(self, sample_inspection_list):
        """测试无匹配台账"""
        indexer = EvidenceIndexer()
        result = indexer.index(sample_inspection_list)

        assert result.total_items == 4
        assert result.matched_items == 0
        assert result.missing_items == 4
        assert result.match_rate == 0.0

    def test_index_with_his_orders(self, sample_inspection_list, sample_his_orders):
        """测试 HIS 医嘱匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        result = indexer.index(sample_inspection_list)

        # 第一个条目应该匹配
        assert result.total_items == 4
        assert result.matched_items >= 1

        # 检查第一个匹配结果
        match = result.matches[0]
        assert match.item_id == '001'
        assert match.matched is True
        assert match.match_count == 2
        assert 'his_orders' in match.match_sources

    def test_index_with_multiple_ledgers(
        self,
        sample_inspection_list,
        sample_his_orders,
        sample_billing,
        sample_nursing,
        sample_lis
    ):
        """测试多台账匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledgers({
            'his_orders': sample_his_orders,
            'billing': sample_billing,
            'nursing': sample_nursing,
            'lis': sample_lis
        })

        result = indexer.index(sample_inspection_list)

        assert result.total_items == 4
        # 至少应该有部分匹配
        assert result.matched_items + result.partial_items >= 2

    def test_match_by_patient_id(self, sample_his_orders):
        """测试按患者ID匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {'patient_id': ['P001']}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1
        assert result.matches[0].matched_records[0]['patient_id'] == 'P001'

    def test_match_by_department(self, sample_his_orders):
        """测试按科室匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {'department': ['内科']}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1

    def test_match_by_order_type(self, sample_his_orders):
        """测试按医嘱类型匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {'order_type': ['长期']}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1

    def test_match_by_time_window(self):
        """测试按时间窗口匹配"""
        now = datetime.now()
        his_orders = pd.DataFrame([
            {
                'patient_id': 'P001',
                'order_time': now - timedelta(hours=1),
                'order_content': '药品A'
            },
            {
                'patient_id': 'P001',
                'order_time': now - timedelta(hours=48),
                'order_content': '药品B'
            }
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders'],
                'time_window': {'before': 24, 'after': 24},
                'match_criteria': {
                    'reference_time': now.isoformat(),
                    'time_field': 'order_time'
                }
            }
        ])

        result = indexer.index(inspection_list)

        # 只有 1 条记录在时间窗口内
        assert result.matches[0].match_count == 1

    def test_match_by_record_type(self, sample_nursing):
        """测试按记录类型匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('nursing', sample_nursing)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '护理',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['nursing'],
                'time_window': {},
                'match_criteria': {'record_type': ['体温单']}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1

    def test_match_by_test_items(self, sample_lis):
        """测试按检验项目匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('lis', sample_lis)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '检验',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['lis'],
                'time_window': {},
                'match_criteria': {'test_items': ['血常规']}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1

    def test_gap_level_full(self, sample_inspection_list):
        """测试完全缺失缺口等级"""
        indexer = EvidenceIndexer()
        result = indexer.index(sample_inspection_list)

        # 所有条目都应该是 full 缺口
        for match in result.matches:
            assert match.gap_level == 'full'

    def test_gap_level_none(self, sample_inspection_list, sample_his_orders):
        """测试无缺口等级"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        result = indexer.index(sample_inspection_list)

        # 第一个条目应该无缺口
        match = result.matches[0]
        assert match.gap_level == 'none'
        assert match.match_rate == 1.0

    def test_gap_level_partial(self):
        """测试部分缺失缺口等级"""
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

        result = indexer.index(inspection_list)

        match = result.matches[0]
        assert match.gap_level == 'partial'
        assert 'order_content' in match.missing_fields

    def test_get_statistics(self, sample_inspection_list, sample_his_orders):
        """测试获取统计信息"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        result = indexer.index(sample_inspection_list)
        stats = indexer.get_statistics(result)

        assert stats['total_items'] == 4
        assert 'by_category' in stats
        assert 'by_gap_level' in stats
        assert 'by_source' in stats

    def test_required_fields_as_string(self, sample_his_orders):
        """测试 required_fields 为字符串的情况"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': 'patient_id;order_time',  # 字符串格式
                'related_tables': 'his_orders',  # 字符串格式
                'time_window': {},
                'match_criteria': {}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].gap_level == 'none'

    def test_match_by_field_values(self, sample_his_orders):
        """测试按字段值匹配"""
        indexer = EvidenceIndexer()
        indexer.register_ledger('his_orders', sample_his_orders)

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '医嘱',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders'],
                'time_window': {},
                'match_criteria': {
                    'field_values': {'doctor_name': '张医生'}
                }
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 1

    def test_multiple_related_tables(self):
        """测试多关联表匹配"""
        his_orders = pd.DataFrame([
            {'patient_id': 'P001', 'order_time': datetime.now(), 'order_content': '药品A'}
        ])
        billing = pd.DataFrame([
            {'patient_id': 'P001', 'billing_time': datetime.now(), 'amount': 100.0}
        ])

        indexer = EvidenceIndexer()
        indexer.register_ledgers({
            'his_orders': his_orders,
            'billing': billing
        })

        inspection_list = pd.DataFrame([
            {
                'item_id': '001',
                'category': '综合',
                'description': '测试',
                'required_fields': [],
                'related_tables': ['his_orders', 'billing'],
                'time_window': {},
                'match_criteria': {}
            }
        ])

        result = indexer.index(inspection_list)

        assert result.matches[0].match_count == 2
        assert 'his_orders' in result.matches[0].match_sources
        assert 'billing' in result.matches[0].match_sources


class TestEvidenceMatch:
    """EvidenceMatch 测试类"""

    def test_dataclass_creation(self):
        """测试数据类创建"""
        match = EvidenceMatch(
            item_id='001',
            category='医嘱',
            description='测试',
            matched=True,
            match_count=5,
            matched_records=[{'patient_id': 'P001'}],
            match_sources=['his_orders'],
            match_rate=1.0,
            missing_fields=[],
            gap_level='none'
        )

        assert match.item_id == '001'
        assert match.matched is True
        assert match.gap_level == 'none'


class TestIndexResult:
    """IndexResult 测试类"""

    def test_dataclass_creation(self):
        """测试数据类创建"""
        result = IndexResult(
            total_items=10,
            matched_items=8,
            partial_items=1,
            missing_items=1,
            match_rate=0.8,
            matches=[]
        )

        assert result.total_items == 10
        assert result.match_rate == 0.8
