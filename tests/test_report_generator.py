"""
报告生成器单元测试
"""

import pytest
from io import StringIO
from dataclasses import dataclass
from typing import List, Dict, Any

from rich.console import Console

from src.index_engine import (
    EvidenceMatch,
    IndexResult,
    GapItem,
    GapDetectionResult
)
from src.report_generator import (
    ReportGenerator,
    generate_cli_report,
    ReportGeneratorError
)


class TestReportGenerator:
    """报告生成器测试"""

    @pytest.fixture
    def sample_match(self) -> EvidenceMatch:
        """创建示例匹配结果"""
        return EvidenceMatch(
            item_id="001",
            category="病历书写",
            description="入院记录书写规范",
            matched=True,
            match_count=5,
            matched_records=[{"patient_id": "P001"}],
            match_sources=["his_orders"],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

    @pytest.fixture
    def sample_partial_match(self) -> EvidenceMatch:
        """创建部分匹配结果"""
        return EvidenceMatch(
            item_id="002",
            category="医嘱执行",
            description="医嘱执行记录完整性",
            matched=True,
            match_count=3,
            matched_records=[{"patient_id": "P002"}],
            match_sources=["his_orders"],
            match_rate=0.6,
            missing_fields=["执行时间", "执行护士"],
            gap_level="partial"
        )

    @pytest.fixture
    def sample_missing_match(self) -> EvidenceMatch:
        """创建缺失匹配结果"""
        return EvidenceMatch(
            item_id="003",
            category="护理记录",
            description="护理评估记录",
            matched=False,
            match_count=0,
            matched_records=[],
            match_sources=[],
            match_rate=0.0,
            missing_fields=["评估时间", "评估内容", "评估结果"],
            gap_level="full"
        )

    @pytest.fixture
    def sample_index_result(
        self,
        sample_match,
        sample_partial_match,
        sample_missing_match
    ) -> IndexResult:
        """创建示例索引结果"""
        return IndexResult(
            total_items=3,
            matched_items=1,
            partial_items=1,
            missing_items=1,
            match_rate=1/3,
            matches=[sample_match, sample_partial_match, sample_missing_match]
        )

    @pytest.fixture
    def sample_gap(self) -> GapItem:
        """创建示例缺口项"""
        return GapItem(
            item_id="002",
            category="医嘱执行",
            description="医嘱执行记录完整性",
            missing_fields=["执行时间", "执行护士"],
            gap_level="partial",
            suggested_action="需补充字段：执行时间、执行护士，已有部分匹配记录",
            match_sources=["his_orders"],
            match_count=3,
            priority=2
        )

    @pytest.fixture
    def sample_full_gap(self) -> GapItem:
        """创建完全缺失缺口项"""
        return GapItem(
            item_id="003",
            category="护理记录",
            description="护理评估记录",
            missing_fields=["评估时间", "评估内容", "评估结果"],
            gap_level="full",
            suggested_action="需补充护理记录相关台账数据，无任何匹配记录",
            match_sources=[],
            match_count=0,
            priority=1
        )

    @pytest.fixture
    def sample_gap_result(self, sample_gap, sample_full_gap) -> GapDetectionResult:
        """创建示例缺口检测结果"""
        return GapDetectionResult(
            total_gaps=2,
            full_gaps=1,
            partial_gaps=1,
            suspected_gaps=0,
            gaps=[sample_full_gap, sample_gap],
            by_category={"护理记录": 1, "医嘱执行": 1},
            by_priority={1: 1, 2: 1, 3: 0}
        )

    def test_init_default_console(self):
        """测试默认初始化"""
        generator = ReportGenerator()
        assert generator.console is not None

    def test_init_custom_console(self):
        """测试自定义 Console 初始化"""
        console = Console()
        generator = ReportGenerator(console=console)
        assert generator.console is console

    def test_generate_summary_text(self, sample_index_result, sample_gap_result):
        """测试摘要文本生成"""
        generator = ReportGenerator()
        summary = generator._generate_summary_text(sample_index_result, sample_gap_result)

        assert "总条目数：3" in summary
        assert "已匹配数：1" in summary
        assert "部分匹配：1" in summary
        assert "缺口数：1" in summary
        assert "完整率：" in summary
        assert "缺口详情" in summary
        assert "完全缺失：1" in summary
        assert "部分缺失：1" in summary

    def test_generate_summary_text_without_gaps(self, sample_index_result):
        """测试无缺口时的摘要文本生成"""
        generator = ReportGenerator()
        summary = generator._generate_summary_text(sample_index_result, None)

        assert "总条目数：3" in summary
        assert "已匹配数：1" in summary
        assert "缺口详情" not in summary

    def test_format_gap_level_none(self):
        """测试无缺口等级格式化"""
        generator = ReportGenerator()
        text = generator._format_gap_level("none")
        assert text.plain == "无缺口"

    def test_format_gap_level_partial(self):
        """测试部分缺失等级格式化"""
        generator = ReportGenerator()
        text = generator._format_gap_level("partial")
        assert text.plain == "部分缺失"

    def test_format_gap_level_full(self):
        """测试完全缺失等级格式化"""
        generator = ReportGenerator()
        text = generator._format_gap_level("full")
        assert text.plain == "完全缺失"

    def test_format_gap_level_suspected(self):
        """测试可疑等级格式化"""
        generator = ReportGenerator()
        text = generator._format_gap_level("suspected")
        assert text.plain == "可疑"

    def test_format_gap_level_unknown(self):
        """测试未知等级格式化"""
        generator = ReportGenerator()
        text = generator._format_gap_level("unknown")
        assert text.plain == "unknown"

    def test_format_priority_high(self):
        """测试高优先级格式化"""
        generator = ReportGenerator()
        text = generator._format_priority(1)
        assert text.plain == "高"

    def test_format_priority_medium(self):
        """测试中优先级格式化"""
        generator = ReportGenerator()
        text = generator._format_priority(2)
        assert text.plain == "中"

    def test_format_priority_low(self):
        """测试低优先级格式化"""
        generator = ReportGenerator()
        text = generator._format_priority(3)
        assert text.plain == "低"

    def test_generate_cli_report(self, sample_index_result, sample_gap_result):
        """测试 CLI 报告生成"""
        generator = ReportGenerator()
        report = generator.generate_cli_report(sample_index_result, sample_gap_result)

        assert report is not None
        assert len(report) > 0

    def test_generate_cli_report_without_gaps(self, sample_index_result):
        """测试无缺口时的 CLI 报告生成"""
        generator = ReportGenerator()
        report = generator.generate_cli_report(sample_index_result, None)

        assert report is not None
        assert len(report) > 0

    def test_generate_cli_report_empty_matches(self):
        """测试空匹配列表的 CLI 报告生成"""
        index_result = IndexResult(
            total_items=0,
            matched_items=0,
            partial_items=0,
            missing_items=0,
            match_rate=0.0,
            matches=[]
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_generate_index_table(self, sample_index_result):
        """测试材料索引表格生成"""
        generator = ReportGenerator()
        table_text = generator._generate_index_table(sample_index_result)

        assert table_text is not None
        assert len(table_text) > 0

    def test_generate_index_table_with_details(self, sample_index_result):
        """测试带详情的材料索引表格生成"""
        generator = ReportGenerator()
        table_text = generator._generate_index_table(sample_index_result, show_details=True)

        assert table_text is not None

    def test_generate_gap_table(self, sample_gap_result):
        """测试缺口清单表格生成"""
        generator = ReportGenerator()
        table_text = generator._generate_gap_table(sample_gap_result)

        assert table_text is not None
        assert len(table_text) > 0

    def test_generate_gap_table_empty(self):
        """测试空缺口清单表格生成"""
        gap_result = GapDetectionResult(
            total_gaps=0,
            full_gaps=0,
            partial_gaps=0,
            suspected_gaps=0,
            gaps=[],
            by_category={},
            by_priority={1: 0, 2: 0, 3: 0}
        )

        generator = ReportGenerator()
        table_text = generator._generate_gap_table(gap_result)

        assert table_text is not None

    def test_print_report(self, sample_index_result, sample_gap_result):
        """测试打印报告"""
        generator = ReportGenerator()
        # 不应抛出异常
        generator.print_report(sample_index_result, sample_gap_result)

    def test_print_report_without_gaps(self, sample_index_result):
        """测试无缺口时打印报告"""
        generator = ReportGenerator()
        # 不应抛出异常
        generator.print_report(sample_index_result)

    def test_long_description_truncation(self):
        """测试长描述截断"""
        long_desc = "这是一个非常长的检查项描述用于测试截断功能是否正常工作"
        match = EvidenceMatch(
            item_id="001",
            category="测试",
            description=long_desc,
            matched=True,
            match_count=1,
            matched_records=[],
            match_sources=[],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

        index_result = IndexResult(
            total_items=1,
            matched_items=1,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=[match]
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_many_missing_fields_truncation(self):
        """测试多缺失字段截断"""
        gap = GapItem(
            item_id="001",
            category="测试",
            description="测试项",
            missing_fields=["字段1", "字段2", "字段3", "字段4", "字段5"],
            gap_level="partial",
            suggested_action="需补充字段",
            match_sources=[],
            match_count=0,
            priority=1
        )

        gap_result = GapDetectionResult(
            total_gaps=1,
            full_gaps=0,
            partial_gaps=1,
            suspected_gaps=0,
            gaps=[gap],
            by_category={"测试": 1},
            by_priority={1: 1, 2: 0, 3: 0}
        )

        generator = ReportGenerator()
        table_text = generator._generate_gap_table(gap_result)

        assert table_text is not None

    def test_long_action_truncation(self):
        """测试长建议操作截断"""
        long_action = "这是一个非常长的建议操作文本用于测试截断功能是否正常工作应该被截断"
        gap = GapItem(
            item_id="001",
            category="测试",
            description="测试项",
            missing_fields=["字段1"],
            gap_level="partial",
            suggested_action=long_action,
            match_sources=[],
            match_count=0,
            priority=2
        )

        gap_result = GapDetectionResult(
            total_gaps=1,
            full_gaps=0,
            partial_gaps=1,
            suspected_gaps=0,
            gaps=[gap],
            by_category={"测试": 1},
            by_priority={1: 0, 2: 1, 3: 0}
        )

        generator = ReportGenerator()
        table_text = generator._generate_gap_table(gap_result)

        assert table_text is not None

    def test_convenience_function(self, sample_index_result, sample_gap_result):
        """测试便捷函数"""
        report = generate_cli_report(sample_index_result, sample_gap_result)
        assert report is not None
        assert len(report) > 0

    def test_multiple_matches(self):
        """测试多个匹配项"""
        matches = [
            EvidenceMatch(
                item_id=f"00{i}",
                category=f"类别{i}",
                description=f"描述{i}",
                matched=i % 2 == 0,
                match_count=i,
                matched_records=[],
                match_sources=[],
                match_rate=1.0 if i % 2 == 0 else 0.0,
                missing_fields=[],
                gap_level="none" if i % 2 == 0 else "full"
            )
            for i in range(10)
        ]

        index_result = IndexResult(
            total_items=10,
            matched_items=5,
            partial_items=0,
            missing_items=5,
            match_rate=0.5,
            matches=matches
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_suspected_gap_level(self):
        """测试可疑缺口等级"""
        gap = GapItem(
            item_id="001",
            category="测试",
            description="测试项",
            missing_fields=[],
            gap_level="suspected",
            suggested_action="数据质量待核实",
            match_sources=["his_orders"],
            match_count=1,
            priority=3
        )

        gap_result = GapDetectionResult(
            total_gaps=1,
            full_gaps=0,
            partial_gaps=0,
            suspected_gaps=1,
            gaps=[gap],
            by_category={"测试": 1},
            by_priority={1: 0, 2: 0, 3: 1}
        )

        generator = ReportGenerator()
        table_text = generator._generate_gap_table(gap_result)

        assert table_text is not None


class TestReportGeneratorEdgeCases:
    """报告生成器边界情况测试"""

    def test_empty_index_result(self):
        """测试空索引结果"""
        index_result = IndexResult(
            total_items=0,
            matched_items=0,
            partial_items=0,
            missing_items=0,
            match_rate=0.0,
            matches=[]
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_all_matched(self):
        """测试全部匹配的情况"""
        matches = [
            EvidenceMatch(
                item_id=f"00{i}",
                category="测试",
                description=f"描述{i}",
                matched=True,
                match_count=1,
                matched_records=[],
                match_sources=["his_orders"],
                match_rate=1.0,
                missing_fields=[],
                gap_level="none"
            )
            for i in range(5)
        ]

        index_result = IndexResult(
            total_items=5,
            matched_items=5,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=matches
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_all_missing(self):
        """测试全部缺失的情况"""
        matches = [
            EvidenceMatch(
                item_id=f"00{i}",
                category="测试",
                description=f"描述{i}",
                matched=False,
                match_count=0,
                matched_records=[],
                match_sources=[],
                match_rate=0.0,
                missing_fields=["字段1"],
                gap_level="full"
            )
            for i in range(5)
        ]

        index_result = IndexResult(
            total_items=5,
            matched_items=0,
            partial_items=0,
            missing_items=5,
            match_rate=0.0,
            matches=matches
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_special_characters_in_description(self):
        """测试描述中的特殊字符"""
        match = EvidenceMatch(
            item_id="001",
            category="测试",
            description="包含[特殊]字符{测试}的描述",
            matched=True,
            match_count=1,
            matched_records=[],
            match_sources=[],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

        index_result = IndexResult(
            total_items=1,
            matched_items=1,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=[match]
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_unicode_characters(self):
        """测试 Unicode 字符"""
        match = EvidenceMatch(
            item_id="001",
            category="病历书写",
            description="入院记录书写规范（含中医内容）",
            matched=True,
            match_count=1,
            matched_records=[],
            match_sources=[],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

        index_result = IndexResult(
            total_items=1,
            matched_items=1,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=[match]
        )

        generator = ReportGenerator()
        report = generator.generate_cli_report(index_result)

        assert report is not None

    def test_empty_missing_fields(self):
        """测试空缺失字段列表"""
        gap = GapItem(
            item_id="001",
            category="测试",
            description="测试项",
            missing_fields=[],
            gap_level="suspected",
            suggested_action="数据质量待核实",
            match_sources=["his_orders"],
            match_count=1,
            priority=3
        )

        gap_result = GapDetectionResult(
            total_gaps=1,
            full_gaps=0,
            partial_gaps=0,
            suspected_gaps=1,
            gaps=[gap],
            by_category={"测试": 1},
            by_priority={1: 0, 2: 0, 3: 1}
        )

        generator = ReportGenerator()
        table_text = generator._generate_gap_table(gap_result)

        assert table_text is not None
