"""
报告生成器
生成 CLI 表格和 Excel 格式的报告
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from .index_engine import IndexResult, GapDetectionResult, GapItem, EvidenceMatch


class ReportGeneratorError(Exception):
    """报告生成器异常基类"""
    pass


class ReportGenerator:
    """
    报告生成器
    生成 CLI 表格和 Excel 格式的报告
    """

    def __init__(self, console: Optional[Console] = None):
        """
        初始化报告生成器

        Args:
            console: Rich Console 实例（可选）
        """
        self.console = console or Console()

    def generate_cli_report(
        self,
        index_result: IndexResult,
        gap_result: Optional[GapDetectionResult] = None,
        show_details: bool = False
    ) -> str:
        """
        生成 CLI 格式报告

        Args:
            index_result: 索引结果
            gap_result: 缺口检测结果（可选）
            show_details: 是否显示详细匹配记录

        Returns:
            报告文本
        """
        lines = []

        # 1. 摘要面板
        summary_text = self._generate_summary_text(index_result, gap_result)
        lines.append(summary_text)

        # 2. 材料索引表格
        index_table = self._generate_index_table(index_result, show_details)
        lines.append(index_table)

        # 3. 缺口清单表格（如果有）
        if gap_result and gap_result.total_gaps > 0:
            gap_table = self._generate_gap_table(gap_result)
            lines.append(gap_table)

        return "\n".join(lines)

    def _generate_summary_text(
        self,
        index_result: IndexResult,
        gap_result: Optional[GapDetectionResult]
    ) -> str:
        """
        生成摘要文本

        Args:
            index_result: 索引结果
            gap_result: 缺口检测结果

        Returns:
            摘要文本
        """
        # 计算完整率
        complete_rate = index_result.match_rate * 100

        # 构建摘要
        summary_lines = [
            f"总条目数：{index_result.total_items}",
            f"已匹配数：{index_result.matched_items}",
            f"部分匹配：{index_result.partial_items}",
            f"缺口数：{index_result.missing_items}",
            f"完整率：{complete_rate:.1f}%"
        ]

        if gap_result:
            summary_lines.extend([
                "",
                f"缺口详情：",
                f"  完全缺失：{gap_result.full_gaps}",
                f"  部分缺失：{gap_result.partial_gaps}",
                f"  可疑数据：{gap_result.suspected_gaps}"
            ])

        return "\n".join(summary_lines)

    def _generate_index_table(
        self,
        index_result: IndexResult,
        show_details: bool = False
    ) -> str:
        """
        生成材料索引表格

        Args:
            index_result: 索引结果
            show_details: 是否显示详细信息

        Returns:
            表格文本
        """
        table = Table(
            title="材料索引",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
            title_style="bold yellow"
        )

        # 表头
        table.add_column("序号", style="dim", width=6)
        table.add_column("检查项ID", style="cyan", width=12)
        table.add_column("类别", style="green", width=15)
        table.add_column("描述", width=30)
        table.add_column("匹配状态", width=12)
        table.add_column("缺口等级", width=10)
        table.add_column("匹配数", justify="right", width=8)

        # 添加数据行
        for idx, match in enumerate(index_result.matches, 1):
            # 匹配状态
            if match.matched:
                status = Text("已匹配", style="green")
            else:
                status = Text("未匹配", style="red")

            # 缺口等级（带颜色）
            gap_level = self._format_gap_level(match.gap_level)

            # 描述截断
            description = match.description
            if len(description) > 28:
                description = description[:25] + "..."

            table.add_row(
                str(idx),
                match.item_id,
                match.category,
                description,
                status,
                gap_level,
                str(match.match_count)
            )

        # 渲染表格
        with self.console.capture() as capture:
            self.console.print(table)

        return capture.get()

    def _generate_gap_table(self, gap_result: GapDetectionResult) -> str:
        """
        生成缺口清单表格

        Args:
            gap_result: 缺口检测结果

        Returns:
            表格文本
        """
        table = Table(
            title="缺口清单",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
            title_style="bold yellow"
        )

        # 表头
        table.add_column("序号", style="dim", width=6)
        table.add_column("检查项ID", style="cyan", width=12)
        table.add_column("类别", style="green", width=15)
        table.add_column("缺口等级", width=10)
        table.add_column("优先级", width=8)
        table.add_column("缺失字段", width=25)
        table.add_column("建议操作", width=35)

        # 添加数据行
        for idx, gap in enumerate(gap_result.gaps, 1):
            # 缺口等级（带颜色）
            gap_level = self._format_gap_level(gap.gap_level)

            # 优先级（带颜色）
            priority = self._format_priority(gap.priority)

            # 缺失字段
            missing_fields = "、".join(gap.missing_fields[:3])
            if len(gap.missing_fields) > 3:
                missing_fields += f"..."

            # 建议操作截断
            action = gap.suggested_action
            if len(action) > 33:
                action = action[:30] + "..."

            table.add_row(
                str(idx),
                gap.item_id,
                gap.category,
                gap_level,
                priority,
                missing_fields,
                action
            )

        # 渲染表格
        with self.console.capture() as capture:
            self.console.print(table)

        return capture.get()

    def _format_gap_level(self, gap_level: str) -> Text:
        """
        格式化缺口等级

        Args:
            gap_level: 缺口等级

        Returns:
            带颜色的文本
        """
        if gap_level == "none":
            return Text("无缺口", style="green")
        elif gap_level == "partial":
            return Text("部分缺失", style="yellow")
        elif gap_level == "full":
            return Text("完全缺失", style="red bold")
        elif gap_level == "suspected":
            return Text("可疑", style="magenta")
        else:
            return Text(gap_level)

    def _format_priority(self, priority: int) -> Text:
        """
        格式化优先级

        Args:
            priority: 优先级（1-3）

        Returns:
            带颜色的文本
        """
        if priority == 1:
            return Text("高", style="red bold")
        elif priority == 2:
            return Text("中", style="yellow")
        else:
            return Text("低", style="dim")

    def print_report(
        self,
        index_result: IndexResult,
        gap_result: Optional[GapDetectionResult] = None,
        show_details: bool = False
    ) -> None:
        """
        打印报告到控制台

        Args:
            index_result: 索引结果
            gap_result: 缺口检测结果
            show_details: 是否显示详细信息
        """
        # 1. 摘要面板
        summary_text = self._generate_summary_text(index_result, gap_result)
        self.console.print(Panel(
            summary_text,
            title="[bold cyan]飞检证据链索引报告[/bold cyan]",
            border_style="cyan",
            padding=(1, 2)
        ))

        # 2. 材料索引表格
        self.console.print()
        index_table = Table(
            title="材料索引",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
            title_style="bold yellow"
        )

        index_table.add_column("序号", style="dim", width=6)
        index_table.add_column("检查项ID", style="cyan", width=12)
        index_table.add_column("类别", style="green", width=15)
        index_table.add_column("描述", width=30)
        index_table.add_column("匹配状态", width=12)
        index_table.add_column("缺口等级", width=10)
        index_table.add_column("匹配数", justify="right", width=8)

        for idx, match in enumerate(index_result.matches, 1):
            status = Text("已匹配", style="green") if match.matched else Text("未匹配", style="red")
            gap_level = self._format_gap_level(match.gap_level)
            description = match.description[:28] + "..." if len(match.description) > 28 else match.description

            index_table.add_row(
                str(idx),
                match.item_id,
                match.category,
                description,
                status,
                gap_level,
                str(match.match_count)
            )

        self.console.print(index_table)

        # 3. 缺口清单表格
        if gap_result and gap_result.total_gaps > 0:
            self.console.print()
            gap_table = Table(
                title="缺口清单",
                box=box.ROUNDED,
                show_header=True,
                header_style="bold cyan",
                title_style="bold yellow"
            )

            gap_table.add_column("序号", style="dim", width=6)
            gap_table.add_column("检查项ID", style="cyan", width=12)
            gap_table.add_column("类别", style="green", width=15)
            gap_table.add_column("缺口等级", width=10)
            gap_table.add_column("优先级", width=8)
            gap_table.add_column("缺失字段", width=25)
            gap_table.add_column("建议操作", width=35)

            for idx, gap in enumerate(gap_result.gaps, 1):
                gap_level = self._format_gap_level(gap.gap_level)
                priority = self._format_priority(gap.priority)
                missing_fields = "、".join(gap.missing_fields[:3])
                if len(gap.missing_fields) > 3:
                    missing_fields += "..."
                action = gap.suggested_action[:33] + "..." if len(gap.suggested_action) > 33 else gap.suggested_action

                gap_table.add_row(
                    str(idx),
                    gap.item_id,
                    gap.category,
                    gap_level,
                    priority,
                    missing_fields,
                    action
                )

            self.console.print(gap_table)

        # 4. 按类别统计
        if gap_result and gap_result.by_category:
            self.console.print()
            self.console.print("[bold cyan]按类别统计缺口：[/bold cyan]")
            for category, count in sorted(gap_result.by_category.items()):
                self.console.print(f"  {category}：{count}")

        # 5. 按优先级统计
        if gap_result and gap_result.by_priority:
            self.console.print()
            self.console.print("[bold cyan]按优先级统计缺口：[/bold cyan]")
            self.console.print(f"  高优先级（需立即处理）：[red]{gap_result.by_priority[1]}[/red]")
            self.console.print(f"  中优先级（建议处理）：[yellow]{gap_result.by_priority[2]}[/yellow]")
            self.console.print(f"  低优先级（可选处理）：[dim]{gap_result.by_priority[3]}[/dim]")

    def generate_excel_report(
        self,
        index_result: IndexResult,
        gap_result: Optional[GapDetectionResult] = None,
        output_path: str = "report.xlsx",
        include_summary: bool = True
    ) -> str:
        """
        生成 Excel 格式报告

        Args:
            index_result: 索引结果
            gap_result: 缺口检测结果
            output_path: 输出文件路径
            include_summary: 是否包含摘要 Sheet

        Returns:
            输出文件路径

        Raises:
            ReportGeneratorError: 生成报告失败
        """
        try:
            # 确保输出目录存在
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # 创建工作簿
            wb = Workbook()

            # 1. 摘要 Sheet
            if include_summary:
                ws_summary = wb.active
                ws_summary.title = "摘要"
                self._write_summary_sheet(ws_summary, index_result, gap_result)

            # 2. 材料索引 Sheet
            ws_index = wb.create_sheet(title="材料索引")
            self._write_index_sheet(ws_index, index_result)

            # 3. 缺口清单 Sheet
            if gap_result and gap_result.total_gaps > 0:
                ws_gaps = wb.create_sheet(title="缺口清单")
                self._write_gap_sheet(ws_gaps, gap_result)

            # 保存文件
            wb.save(output_path)
            return str(output_path)

        except Exception as e:
            raise ReportGeneratorError(f"生成 Excel 报告失败: {e}")

    def _write_summary_sheet(
        self,
        ws,
        index_result: IndexResult,
        gap_result: Optional[GapDetectionResult]
    ) -> None:
        """
        写入摘要 Sheet

        Args:
            ws: 工作表
            index_result: 索引结果
            gap_result: 缺口检测结果
        """
        # 标题样式
        title_font = Font(bold=True, size=14)
        header_font = Font(bold=True, size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font_white = Font(bold=True, size=11, color="FFFFFF")

        # 标题
        ws['A1'] = "飞检证据链索引报告"
        ws['A1'].font = title_font
        ws.merge_cells('A1:D1')

        # 索引统计
        ws['A3'] = "索引统计"
        ws['A3'].font = header_font

        stats_data = [
            ("总条目数", index_result.total_items),
            ("已匹配数", index_result.matched_items),
            ("部分匹配", index_result.partial_items),
            ("缺口数", index_result.missing_items),
            ("完整率", f"{index_result.match_rate * 100:.1f}%")
        ]

        for idx, (label, value) in enumerate(stats_data, start=4):
            ws[f'A{idx}'] = label
            ws[f'B{idx}'] = value

        # 缺口统计
        if gap_result:
            ws['A10'] = "缺口详情"
            ws['A10'].font = header_font

            gap_stats = [
                ("完全缺失", gap_result.full_gaps),
                ("部分缺失", gap_result.partial_gaps),
                ("可疑数据", gap_result.suspected_gaps)
            ]

            for idx, (label, value) in enumerate(gap_stats, start=11):
                ws[f'A{idx}'] = label
                ws[f'B{idx}'] = value

            # 按类别统计
            row = 15  # 初始化 row
            if gap_result.by_category:
                ws['A15'] = "按类别统计缺口"
                ws['A15'].font = header_font

                row = 16
                for category, count in sorted(gap_result.by_category.items()):
                    ws[f'A{row}'] = category
                    ws[f'B{row}'] = count
                    row += 1

            # 按优先级统计
            if gap_result.by_priority:
                ws[f'A{row + 1}'] = "按优先级统计缺口"
                ws[f'A{row + 1}'].font = header_font

                priority_labels = {1: "高优先级", 2: "中优先级", 3: "低优先级"}
                row += 2
                for priority, count in gap_result.by_priority.items():
                    ws[f'A{row}'] = priority_labels.get(priority, f"优先级{priority}")
                    ws[f'B{row}'] = count
                    row += 1

        # 调整列宽
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15

    def _write_index_sheet(
        self,
        ws,
        index_result: IndexResult
    ) -> None:
        """
        写入材料索引 Sheet

        Args:
            ws: 工作表
            index_result: 索引结果
        """
        # 样式定义
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # 表头
        headers = ["序号", "检查项ID", "类别", "描述", "匹配状态", "缺口等级", "匹配数", "匹配率", "数据源"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border

        # 数据行
        for idx, match in enumerate(index_result.matches, start=2):
            # 匹配状态
            status = "已匹配" if match.matched else "未匹配"

            # 缺口等级
            gap_level_map = {
                "none": "无缺口",
                "partial": "部分缺失",
                "full": "完全缺失"
            }
            gap_level = gap_level_map.get(match.gap_level, match.gap_level)

            # 匹配率
            match_rate_str = f"{match.match_rate * 100:.1f}%"

            # 数据源
            sources = "、".join(match.match_sources) if match.match_sources else "-"

            # 写入数据
            row_data = [
                idx - 1,
                match.item_id,
                match.category,
                match.description,
                status,
                gap_level,
                match.match_count,
                match_rate_str,
                sources
            ]

            for col, value in enumerate(row_data, start=1):
                cell = ws.cell(row=idx, column=col, value=value)
                cell.border = thin_border
                cell.alignment = Alignment(vertical='center')

                # 缺口等级着色
                if col == 6:  # 缺口等级列
                    if match.gap_level == "none":
                        cell.fill = green_fill
                    elif match.gap_level == "partial":
                        cell.fill = yellow_fill
                    elif match.gap_level == "full":
                        cell.fill = red_fill

        # 调整列宽
        column_widths = [8, 15, 15, 40, 12, 12, 10, 10, 20]
        for col, width in enumerate(column_widths, start=1):
            ws.column_dimensions[chr(64 + col)].width = width

    def _write_gap_sheet(
        self,
        ws,
        gap_result: GapDetectionResult
    ) -> None:
        """
        写入缺口清单 Sheet

        Args:
            ws: 工作表
            gap_result: 缺口检测结果
        """
        # 样式定义
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
        yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        magenta_fill = PatternFill(start_color="E2B0FF", end_color="E2B0FF", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # 表头
        headers = ["序号", "检查项ID", "类别", "描述", "缺口等级", "优先级", "缺失字段", "建议操作", "匹配数", "数据源"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border

        # 数据行
        for idx, gap in enumerate(gap_result.gaps, start=2):
            # 缺口等级
            gap_level_map = {
                "full": "完全缺失",
                "partial": "部分缺失",
                "suspected": "可疑"
            }
            gap_level = gap_level_map.get(gap.gap_level, gap.gap_level)

            # 优先级
            priority_map = {1: "高", 2: "中", 3: "低"}
            priority = priority_map.get(gap.priority, str(gap.priority))

            # 缺失字段
            missing_fields = "、".join(gap.missing_fields) if gap.missing_fields else "-"

            # 数据源
            sources = "、".join(gap.match_sources) if gap.match_sources else "-"

            # 写入数据
            row_data = [
                idx - 1,
                gap.item_id,
                gap.category,
                gap.description,
                gap_level,
                priority,
                missing_fields,
                gap.suggested_action,
                gap.match_count,
                sources
            ]

            for col, value in enumerate(row_data, start=1):
                cell = ws.cell(row=idx, column=col, value=value)
                cell.border = thin_border
                cell.alignment = Alignment(vertical='center', wrap_text=True)

                # 缺口等级着色
                if col == 5:  # 缺口等级列
                    if gap.gap_level == "full":
                        cell.fill = red_fill
                    elif gap.gap_level == "partial":
                        cell.fill = yellow_fill
                    elif gap.gap_level == "suspected":
                        cell.fill = magenta_fill

                # 优先级着色
                if col == 6:  # 优先级列
                    if gap.priority == 1:
                        cell.font = Font(bold=True, color="FF0000")
                    elif gap.priority == 2:
                        cell.font = Font(color="FF9900")

        # 调整列宽
        column_widths = [8, 15, 15, 35, 12, 10, 25, 40, 10, 20]
        for col, width in enumerate(column_widths, start=1):
            ws.column_dimensions[chr(64 + col)].width = width

        # 设置行高（适应多行文本）
        for row in range(2, len(gap_result.gaps) + 2):
            ws.row_dimensions[row].height = 30


def generate_cli_report(
    index_result: IndexResult,
    gap_result: Optional[GapDetectionResult] = None,
    show_details: bool = False
) -> str:
    """
    生成 CLI 格式报告（便捷函数）

    Args:
        index_result: 索引结果
        gap_result: 缺口检测结果
        show_details: 是否显示详细信息

    Returns:
        报告文本
    """
    generator = ReportGenerator()
    return generator.generate_cli_report(index_result, gap_result, show_details)


def generate_excel_report(
    index_result: IndexResult,
    gap_result: Optional[GapDetectionResult] = None,
    output_path: str = "report.xlsx",
    include_summary: bool = True
) -> str:
    """
    生成 Excel 格式报告（便捷函数）

    Args:
        index_result: 索引结果
        gap_result: 缺口检测结果
        output_path: 输出文件路径
        include_summary: 是否包含摘要 Sheet

    Returns:
        输出文件路径
    """
    generator = ReportGenerator()
    return generator.generate_excel_report(index_result, gap_result, output_path, include_summary)
