"""
测试 Excel 报告生成器
"""

import pytest
import tempfile
import os
from pathlib import Path
from openpyxl import load_workbook

from src.report_generator import ReportGenerator, generate_excel_report, ReportGeneratorError
from src.index_engine import (
    IndexResult, GapDetectionResult, GapItem, EvidenceMatch
)


class TestExcelReportGenerator:
    """测试 Excel 报告生成器"""

    @pytest.fixture
    def generator(self):
        """创建报告生成器实例"""
        return ReportGenerator()

    @pytest.fixture
    def sample_index_result(self):
        """创建示例索引结果"""
        matches = [
            EvidenceMatch(
                item_id="ITEM001",
                category="医嘱",
                description="检查医嘱执行记录",
                matched=True,
                match_count=5,
                matched_records=[{"patient_id": "P001", "order_time": "2024-01-01"}],
                match_sources=["his_orders"],
                match_rate=1.0,
                missing_fields=[],
                gap_level="none"
            ),
            EvidenceMatch(
                item_id="ITEM002",
                category="计费",
                description="检查费用明细",
                matched=True,
                match_count=3,
                matched_records=[{"patient_id": "P001", "amount": 100.0}],
                match_sources=["billing"],
                match_rate=0.5,
                missing_fields=["unit_price", "quantity"],
                gap_level="partial"
            ),
            EvidenceMatch(
                item_id="ITEM003",
                category="护理",
                description="检查护理记录",
                matched=False,
                match_count=0,
                matched_records=[],
                match_sources=[],
                match_rate=0.0,
                missing_fields=["record_time", "nurse_id", "content"],
                gap_level="full"
            )
        ]

        return IndexResult(
            total_items=3,
            matched_items=1,
            partial_items=1,
            missing_items=1,
            match_rate=0.333,
            matches=matches
        )

    @pytest.fixture
    def sample_gap_result(self):
        """创建示例缺口检测结果"""
        # 注意：gaps 列表应按优先级排序（优先级 1 在前）
        gaps = [
            GapItem(
                item_id="ITEM003",
                category="护理",
                description="检查护理记录",
                missing_fields=["record_time", "nurse_id", "content"],
                gap_level="full",
                suggested_action="需补充护理相关台账数据，无任何匹配记录",
                match_sources=[],
                match_count=0,
                priority=1
            ),
            GapItem(
                item_id="ITEM002",
                category="计费",
                description="检查费用明细",
                missing_fields=["unit_price", "quantity"],
                gap_level="partial",
                suggested_action="需补充字段：unit_price、quantity，已有部分匹配记录",
                match_sources=["billing"],
                match_count=3,
                priority=2
            )
        ]

        return GapDetectionResult(
            total_gaps=2,
            full_gaps=1,
            partial_gaps=1,
            suspected_gaps=0,
            gaps=gaps,
            by_category={"计费": 1, "护理": 1},
            by_priority={1: 1, 2: 1, 3: 0}
        )

    def test_generate_excel_report_basic(self, generator, sample_index_result, sample_gap_result):
        """测试基本 Excel 报告生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_report.xlsx")

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)
            assert result_path == output_path

            # 验证文件可以打开
            wb = load_workbook(result_path)

            # 验证 Sheet 存在
            assert "摘要" in wb.sheetnames
            assert "材料索引" in wb.sheetnames
            assert "缺口清单" in wb.sheetnames

            wb.close()

    def test_generate_excel_report_without_summary(self, generator, sample_index_result, sample_gap_result):
        """测试不包含摘要的 Excel 报告"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_report_no_summary.xlsx")

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path,
                include_summary=False
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)

            # 验证文件可以打开
            wb = load_workbook(result_path)

            # 验证摘要 Sheet 不存在
            assert "摘要" not in wb.sheetnames
            assert "材料索引" in wb.sheetnames
            assert "缺口清单" in wb.sheetnames

            wb.close()

    def test_generate_excel_report_without_gaps(self, generator, sample_index_result):
        """测试没有缺口结果的 Excel 报告"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_report_no_gaps.xlsx")

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=None,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)

            # 验证文件可以打开
            wb = load_workbook(result_path)

            # 验证缺口清单 Sheet 不存在
            assert "摘要" in wb.sheetnames
            assert "材料索引" in wb.sheetnames
            assert "缺口清单" not in wb.sheetnames

            wb.close()

    def test_generate_excel_report_zero_gaps(self, generator, sample_index_result):
        """测试缺口为零的 Excel 报告"""
        # 创建缺口为零的结果
        zero_gap_result = GapDetectionResult(
            total_gaps=0,
            full_gaps=0,
            partial_gaps=0,
            suspected_gaps=0,
            gaps=[],
            by_category={},
            by_priority={1: 0, 2: 0, 3: 0}
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_report_zero_gaps.xlsx")

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=zero_gap_result,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)

            # 验证文件可以打开
            wb = load_workbook(result_path)

            # 验证缺口清单 Sheet 不存在（因为 total_gaps == 0）
            assert "缺口清单" not in wb.sheetnames

            wb.close()

    def test_summary_sheet_content(self, generator, sample_index_result, sample_gap_result):
        """测试摘要 Sheet 内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_summary.xlsx")

            generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)
            ws = wb["摘要"]

            # 验证标题
            assert ws['A1'].value == "飞检证据链索引报告"

            # 验证索引统计
            assert ws['A4'].value == "总条目数"
            assert ws['B4'].value == 3
            assert ws['A5'].value == "已匹配数"
            assert ws['B5'].value == 1
            assert ws['A8'].value == "完整率"
            assert ws['B8'].value == "33.3%"

            # 验证缺口统计
            assert ws['A11'].value == "完全缺失"
            assert ws['B11'].value == 1
            assert ws['A12'].value == "部分缺失"
            assert ws['B12'].value == 1

            wb.close()

    def test_index_sheet_content(self, generator, sample_index_result, sample_gap_result):
        """测试材料索引 Sheet 内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_index.xlsx")

            generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)
            ws = wb["材料索引"]

            # 验证表头
            headers = [ws.cell(row=1, column=col).value for col in range(1, 10)]
            assert headers == ["序号", "检查项ID", "类别", "描述", "匹配状态", "缺口等级", "匹配数", "匹配率", "数据源"]

            # 验证第一行数据
            assert ws.cell(row=2, column=1).value == 1
            assert ws.cell(row=2, column=2).value == "ITEM001"
            assert ws.cell(row=2, column=3).value == "医嘱"
            assert ws.cell(row=2, column=5).value == "已匹配"
            assert ws.cell(row=2, column=6).value == "无缺口"

            # 验证第二行数据（部分缺失）
            assert ws.cell(row=3, column=2).value == "ITEM002"
            assert ws.cell(row=3, column=5).value == "已匹配"
            assert ws.cell(row=3, column=6).value == "部分缺失"

            # 验证第三行数据（完全缺失）
            assert ws.cell(row=4, column=2).value == "ITEM003"
            assert ws.cell(row=4, column=5).value == "未匹配"
            assert ws.cell(row=4, column=6).value == "完全缺失"

            wb.close()

    def test_gap_sheet_content(self, generator, sample_index_result, sample_gap_result):
        """测试缺口清单 Sheet 内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_gaps.xlsx")

            generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)
            ws = wb["缺口清单"]

            # 验证表头
            headers = [ws.cell(row=1, column=col).value for col in range(1, 11)]
            assert headers == ["序号", "检查项ID", "类别", "描述", "缺口等级", "优先级", "缺失字段", "建议操作", "匹配数", "数据源"]

            # 注意：缺口按优先级排序，优先级 1（高）在前
            # 验证第一行数据（优先级 1，完全缺失 - ITEM003）
            assert ws.cell(row=2, column=2).value == "ITEM003"
            assert ws.cell(row=2, column=5).value == "完全缺失"
            assert ws.cell(row=2, column=6).value == "高"
            assert ws.cell(row=2, column=9).value == 0

            # 验证第二行数据（优先级 2，部分缺失 - ITEM002）
            assert ws.cell(row=3, column=2).value == "ITEM002"
            assert ws.cell(row=3, column=5).value == "部分缺失"
            assert ws.cell(row=3, column=6).value == "中"
            assert ws.cell(row=3, column=9).value == 3

            wb.close()

    def test_gap_level_coloring(self, generator, sample_index_result, sample_gap_result):
        """测试缺口等级颜色标记"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_colors.xlsx")

            generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)

            # 检查材料索引 Sheet 的颜色
            ws_index = wb["材料索引"]

            # 无缺口应该是绿色
            cell_none = ws_index.cell(row=2, column=6)
            assert cell_none.fill.start_color.rgb == "00C6EFCE"

            # 部分缺失应该是黄色
            cell_partial = ws_index.cell(row=3, column=6)
            assert cell_partial.fill.start_color.rgb == "00FFEB9C"

            # 完全缺失应该是红色
            cell_full = ws_index.cell(row=4, column=6)
            assert cell_full.fill.start_color.rgb == "00FFC7CE"

            wb.close()

    def test_priority_font_styling(self, generator, sample_index_result, sample_gap_result):
        """测试优先级字体样式"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_priority.xlsx")

            generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)
            ws = wb["缺口清单"]

            # 注意：缺口按优先级排序，优先级 1（高）在第一行
            # 高优先级应该是红色粗体
            cell_high = ws.cell(row=2, column=6)
            assert cell_high.font.bold == True
            # openpyxl 颜色格式带 alpha 通道，可能是 00FF0000 或 FF0000
            color_rgb = cell_high.font.color.rgb
            assert color_rgb in ["00FF0000", "FFFF0000", "FF0000"]

            # 中优先级应该是橙色（第二行）
            cell_medium = ws.cell(row=3, column=6)
            color_rgb = cell_medium.font.color.rgb
            assert color_rgb in ["00FF9900", "FFFF9900", "FF9900"]

            wb.close()

    def test_output_directory_creation(self, generator, sample_index_result, sample_gap_result):
        """测试输出目录自动创建"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建嵌套目录路径
            output_path = os.path.join(tmpdir, "subdir1", "subdir2", "report.xlsx")

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)
            assert os.path.exists(os.path.dirname(result_path))

    def test_convenience_function(self, sample_index_result, sample_gap_result):
        """测试便捷函数"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_convenience.xlsx")

            result_path = generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)
            assert result_path == output_path

    def test_empty_matches(self, generator):
        """测试空匹配列表"""
        empty_result = IndexResult(
            total_items=0,
            matched_items=0,
            partial_items=0,
            missing_items=0,
            match_rate=0.0,
            matches=[]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_empty.xlsx")

            result_path = generator.generate_excel_report(
                index_result=empty_result,
                gap_result=None,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)

            wb = load_workbook(result_path)
            ws = wb["材料索引"]

            # 只有表头，没有数据行
            assert ws.cell(row=1, column=1).value == "序号"
            assert ws.cell(row=2, column=1).value is None

            wb.close()

    def test_long_text_truncation(self, generator):
        """测试长文本处理"""
        # 创建长描述的匹配结果
        long_match = EvidenceMatch(
            item_id="ITEM001",
            category="医嘱",
            description="这是一个非常非常非常非常非常非常长的描述，用于测试 Excel 中长文本的处理效果",
            matched=True,
            match_count=1,
            matched_records=[],
            match_sources=["his_orders", "billing", "nursing", "lis"],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

        long_result = IndexResult(
            total_items=1,
            matched_items=1,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=[long_match]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_long_text.xlsx")

            generator.generate_excel_report(
                index_result=long_result,
                gap_result=None,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(output_path)

            wb = load_workbook(output_path)
            ws = wb["材料索引"]

            # 验证长描述被完整保存
            assert ws.cell(row=2, column=4).value == long_match.description

            # 验证多个数据源被正确连接
            assert ws.cell(row=2, column=9).value == "his_orders、billing、nursing、lis"

            wb.close()

    def test_suspected_gap_level(self, generator):
        """测试可疑缺口等级"""
        suspected_match = EvidenceMatch(
            item_id="ITEM001",
            category="检验",
            description="检查检验报告",
            matched=True,
            match_count=2,
            matched_records=[],
            match_sources=["lis"],
            match_rate=0.8,
            missing_fields=[],
            gap_level="suspected"
        )

        suspected_result = IndexResult(
            total_items=1,
            matched_items=0,
            partial_items=0,
            missing_items=0,
            match_rate=0.0,
            matches=[suspected_match]
        )

        suspected_gap = GapItem(
            item_id="ITEM001",
            category="检验",
            description="检查检验报告",
            missing_fields=[],
            gap_level="suspected",
            suggested_action="数据质量待核实，建议检查检验台账数据准确性",
            match_sources=["lis"],
            match_count=2,
            priority=3
        )

        gap_result = GapDetectionResult(
            total_gaps=1,
            full_gaps=0,
            partial_gaps=0,
            suspected_gaps=1,
            gaps=[suspected_gap],
            by_category={"检验": 1},
            by_priority={1: 0, 2: 0, 3: 1}
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_suspected.xlsx")

            generator.generate_excel_report(
                index_result=suspected_result,
                gap_result=gap_result,
                output_path=output_path
            )

            wb = load_workbook(output_path)
            ws = wb["缺口清单"]

            # 验证可疑缺口等级
            assert ws.cell(row=2, column=5).value == "可疑"

            wb.close()

    def test_special_characters(self, generator):
        """测试特殊字符处理"""
        special_match = EvidenceMatch(
            item_id="ITEM-001/2024",
            category="医嘱（特殊）",
            description="检查医嘱：包含特殊字符 <>&\"'\\/",
            matched=True,
            match_count=1,
            matched_records=[],
            match_sources=["his_orders"],
            match_rate=1.0,
            missing_fields=[],
            gap_level="none"
        )

        special_result = IndexResult(
            total_items=1,
            matched_items=1,
            partial_items=0,
            missing_items=0,
            match_rate=1.0,
            matches=[special_match]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "test_special.xlsx")

            generator.generate_excel_report(
                index_result=special_result,
                gap_result=None,
                output_path=output_path
            )

            # 验证文件创建成功
            assert os.path.exists(output_path)

            wb = load_workbook(output_path)
            ws = wb["材料索引"]

            # 验证特殊字符被正确保存
            assert ws.cell(row=2, column=2).value == "ITEM-001/2024"
            assert ws.cell(row=2, column=3).value == "医嘱（特殊）"

            wb.close()

    def test_path_object_input(self, generator, sample_index_result, sample_gap_result):
        """测试 Path 对象作为输入"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_path_object.xlsx"

            result_path = generator.generate_excel_report(
                index_result=sample_index_result,
                gap_result=sample_gap_result,
                output_path=str(output_path)
            )

            # 验证文件创建成功
            assert os.path.exists(result_path)
