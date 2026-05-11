"""
飞检证据链索引器 - 命令行入口
Inspection Evidence Indexer CLI

Usage:
    inspection-indexer --inspection-list <path> --ledgers <dir> [options]
    inspection-indexer --config <config.yaml> [options]
    inspection-indexer --help
"""

import sys
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
import click
import yaml
import pandas as pd
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# 处理导入路径 - 支持直接运行和模块导入两种方式
try:
    # 作为模块导入时使用相对导入
    from .parser_factory import parse_inspection_list, is_supported_format, ParserFactoryError
    from .ledger_factory import (
        get_ledger_loader,
        get_supported_ledger_types,
        is_supported_ledger_type,
        get_ledger_type_name,
        UnsupportedLedgerTypeError
    )
    from .index_engine import EvidenceIndexer, IndexEngineError
    from .report_generator import ReportGenerator
    from .exceptions import (
        InspectionIndexerError,
        FileNotFoundError as AppFileNotFoundError,
        FileFormatError,
        ConfigError,
        DataError,
        CLIError as AppCLIError,
        get_error_message,
        error_to_dict
    )
    from .logger import (
        setup_logging,
        get_logger,
        set_verbose,
        LogContext,
        log_operation_start,
        log_operation_end,
        log_data_summary,
        log_exception,
        log_warning_with_context
    )
except ImportError:
    # 直接运行时使用绝对导入
    _current_dir = Path(__file__).parent
    if str(_current_dir) not in sys.path:
        sys.path.insert(0, str(_current_dir))

    from parser_factory import parse_inspection_list, is_supported_format, ParserFactoryError
    from ledger_factory import (
        get_ledger_loader,
        get_supported_ledger_types,
        is_supported_ledger_type,
        get_ledger_type_name,
        UnsupportedLedgerTypeError
    )
    from index_engine import EvidenceIndexer, IndexEngineError
    from report_generator import ReportGenerator
    from exceptions import (
        InspectionIndexerError,
        FileNotFoundError as AppFileNotFoundError,
        FileFormatError,
        ConfigError,
        DataError,
        CLIError as AppCLIError,
        get_error_message,
        error_to_dict
    )
    from logger import (
        setup_logging,
        get_logger,
        set_verbose,
        LogContext,
        log_operation_start,
        log_operation_end,
        log_data_summary,
        log_exception,
        log_warning_with_context
    )


# 版本号
__version__ = "1.0.0"


console = Console()
logger: Optional[logging.Logger] = None


class CLIError(Exception):
    """CLI 异常（兼容旧代码）"""
    pass


def load_ledgers_from_dir(
    ledgers_dir: Path,
    ledger_types: Optional[List[str]] = None,
    verbose: bool = False
) -> Dict[str, pd.DataFrame]:
    """
    从目录加载台账数据

    Args:
        ledgers_dir: 台账目录
        ledger_types: 要加载的台账类型列表（可选，默认加载全部）
        verbose: 是否显示详细日志

    Returns:
        台账数据字典 {类型名: DataFrame}
    """
    global logger
    ledgers: Dict[str, pd.DataFrame] = {}

    if not ledgers_dir.exists():
        error_msg = f"台账目录不存在: {ledgers_dir}"
        if logger:
            logger.error(error_msg)
        raise CLIError(error_msg)

    # 获取支持的台账类型
    supported_types = get_supported_ledger_types()
    if ledger_types:
        # 过滤只加载指定类型
        supported_types = [t for t in supported_types if t in ledger_types]

    if logger:
        log_operation_start(logger, "加载台账数据", 目录=str(ledgers_dir), 类型=",".join(supported_types))

    # 台账文件命名约定：<类型名>.csv 或 <类型名>.xlsx
    for ledger_type in supported_types:
        # 尝试不同的文件扩展名
        for ext in ['.csv', '.xlsx', '.xls']:
            file_path = ledgers_dir / f"{ledger_type}{ext}"
            if file_path.exists():
                try:
                    loader = get_ledger_loader(ledger_type)
                    data = loader.load(file_path)
                    ledgers[ledger_type] = data
                    console.print(f"[green]✓[/green] 加载 {get_ledger_type_name(ledger_type)}: {len(data)} 条记录")
                    if logger:
                        log_data_summary(logger, get_ledger_type_name(ledger_type), len(data), str(file_path))
                    break
                except Exception as e:
                    error_msg = f"加载 {ledger_type} 失败: {e}"
                    console.print(f"[yellow]![/yellow] {error_msg}")
                    if logger:
                        log_warning_with_context(
                            logger,
                            error_msg,
                            context={"台账类型": ledger_type, "文件": str(file_path)},
                            suggestion="检查文件格式和字段映射配置"
                        )

    if logger:
        log_operation_end(logger, "加载台账数据", success=True, 加载成功=len(ledgers))

    return ledgers


def load_ledgers_from_config(config: Dict[str, Any], verbose: bool = False) -> Dict[str, pd.DataFrame]:
    """
    从配置加载台账数据

    Args:
        config: 配置字典
        verbose: 是否显示详细日志

    Returns:
        台账数据字典
    """
    global logger
    ledgers: Dict[str, pd.DataFrame] = {}

    ledgers_config = config.get('ledgers', [])
    if not ledgers_config:
        return ledgers

    if logger:
        log_operation_start(logger, "从配置加载台账", 台账数量=len(ledgers_config))

    for ledger_config in ledgers_config:
        ledger_type = ledger_config.get('type')
        file_path = ledger_config.get('path')

        if not ledger_type or not file_path:
            error_msg = f"跳过无效台账配置: {ledger_config}"
            console.print(f"[yellow]![/yellow] {error_msg}")
            if logger:
                log_warning_with_context(logger, error_msg, context={"配置": str(ledger_config)})
            continue

        try:
            field_mapping = ledger_config.get('field_mapping')
            loader = get_ledger_loader(ledger_type, field_mapping=field_mapping)
            data = loader.load(file_path)
            ledgers[ledger_type] = data
            console.print(f"[green]✓[/green] 加载 {get_ledger_type_name(ledger_type)}: {len(data)} 条记录")
            if logger:
                log_data_summary(logger, get_ledger_type_name(ledger_type), len(data), file_path)
        except Exception as e:
            error_msg = f"加载 {ledger_type} 失败: {e}"
            console.print(f"[yellow]![/yellow] {error_msg}")
            if logger:
                log_warning_with_context(
                    logger,
                    error_msg,
                    context={"台账类型": ledger_type, "文件": file_path},
                    suggestion="检查文件格式和字段映射配置"
                )

    if logger:
        log_operation_end(logger, "从配置加载台账", success=True, 加载成功=len(ledgers))

    return ledgers


def run_indexer(
    inspection_list_path: Path,
    ledgers: Dict[str, pd.DataFrame],
    output_path: Optional[Path] = None,
    output_format: str = "both",
    show_details: bool = False,
    time_window: Optional[Dict[str, int]] = None
) -> None:
    """
    执行索引操作

    Args:
        inspection_list_path: 飞检清单路径
        ledgers: 台账数据字典
        output_path: 输出路径
        output_format: 输出格式 (cli/excel/both)
        show_details: 是否显示详细信息
        time_window: 时间窗口配置
    """
    global logger

    # 1. 解析飞检清单
    console.print()
    if logger:
        log_operation_start(logger, "解析飞检清单", 文件=str(inspection_list_path))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("解析飞检清单...", total=None)
        try:
            inspection_list = parse_inspection_list(inspection_list_path)
        except ParserFactoryError as e:
            error_msg = f"解析飞检清单失败: {e}"
            if logger:
                log_exception(logger, e, error_msg)
            raise CLIError(error_msg)

    console.print(f"[green]✓[/green] 飞检清单解析完成: {len(inspection_list)} 个检查项")
    if logger:
        log_data_summary(logger, "飞检清单", len(inspection_list), str(inspection_list_path))

    # 2. 创建索引引擎
    indexer = EvidenceIndexer(time_window_defaults=time_window)

    # 3. 注册台账数据
    for name, data in ledgers.items():
        indexer.register_ledger(name, data)

    # 4. 执行索引
    console.print()
    if logger:
        log_operation_start(logger, "执行证据链索引", 台账数=len(ledgers))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("执行证据链索引...", total=None)
        try:
            index_result = indexer.index(inspection_list)
            gap_result = indexer.detect_gaps(inspection_list)
        except IndexEngineError as e:
            error_msg = f"索引失败: {e}"
            if logger:
                log_exception(logger, e, error_msg)
            raise CLIError(error_msg)

    console.print(f"[green]✓[/green] 索引完成")
    if logger:
        log_operation_end(
            logger,
            "执行证据链索引",
            success=True,
            总条目=index_result.total_items,
            已匹配=index_result.matched_items,
            缺口=index_result.missing_items
        )

    # 5. 生成报告
    report_generator = ReportGenerator(console=console)

    if output_format in ('cli', 'both'):
        console.print()
        report_generator.print_report(index_result, gap_result, show_details)

    if output_format in ('excel', 'both'):
        if output_path is None:
            output_path = Path("report.xlsx")

        try:
            excel_path = report_generator.generate_excel_report(
                index_result,
                gap_result,
                str(output_path)
            )
            console.print()
            console.print(f"[green]✓[/green] Excel 报告已生成: {excel_path}")
        except Exception as e:
            raise CLIError(f"生成 Excel 报告失败: {e}")


@click.group(invoke_without_command=True)
@click.option('--version', '-v', is_flag=True, help='显示版本号 / Show version number')
@click.pass_context
def cli(ctx: click.Context, version: bool) -> None:
    """
    飞检证据链索引器 (Inspection Evidence Indexer)

    读取院内各系统台账（医嘱、计费、护理记录、检验报告），
    按飞检清单条目自动索引已有材料，标记缺失项，
    输出「材料索引 + 缺口清单」。

    Reads hospital ledger data (orders, billing, nursing records, lab reports),
    automatically indexes existing materials by inspection checklist items,
    marks missing items, and outputs "Material Index + Gap List".

    \b
    快速开始 (Quick Start):
      inspection-indexer run -i inspection.yaml -l ./ledgers

    \b
    常用命令 (Common Commands):
      run       执行证据链索引 / Run evidence chain indexing
      validate  验证飞检清单格式 / Validate inspection list format
      info      显示支持信息 / Show supported formats and types
      example   生成示例文件 / Generate example files

    \b
    示例用法 (Example Usage):
      # 基本用法 - 使用 YAML 清单和台账目录
      # Basic usage - YAML checklist and ledger directory
      inspection-indexer run -i inspection.yaml -l ./ledgers

      # 指定输出格式和路径
      # Specify output format and path
      inspection-indexer run -i inspection.yaml -l ./ledgers -o report.xlsx --format excel

      # 使用配置文件
      # Use configuration file
      inspection-indexer run -c config.yaml

      # 显示详细信息
      # Show verbose output
      inspection-indexer run -i inspection.yaml -l ./ledgers --verbose

      # 只加载特定台账类型
      # Load specific ledger types only
      inspection-indexer run -i inspection.yaml -l ./ledgers --ledger-types his_orders,billing

      # 验证飞检清单格式
      # Validate inspection list format
      inspection-indexer validate -i inspection.yaml

      # 显示支持的格式和台账类型
      # Show supported formats and ledger types
      inspection-indexer info

      # 生成示例文件
      # Generate example files
      inspection-indexer example -o ./examples

    \b
    参数说明 (Parameter Description):
      -i, --inspection-list  飞检清单文件路径 (.yaml/.yml/.xlsx/.xls)
                              Inspection list file path
      -l, --ledgers          台账数据目录路径
                              Ledger data directory path
      -c, --config           配置文件路径 (YAML)
                              Configuration file path
      -o, --output           输出文件路径 (默认: report.xlsx)
                              Output file path (default: report.xlsx)
      -f, --format           输出格式: cli/excel/both (默认: both)
                              Output format: cli/excel/both (default: both)
      -V, --verbose          显示详细日志
                              Show verbose output

    \b
    台账文件命名约定 (Ledger File Naming Convention):
      <台账类型>.csv 或 <台账类型>.xlsx
      <ledger_type>.csv or <ledger_type>.xlsx

      支持的类型 (Supported Types):
        his_orders  - HIS 医嘱台账 / HIS order ledger
        billing     - 计费台账 / Billing ledger
        nursing     - 护理记录台账 / Nursing record ledger
        lis         - LIS 检验报告台账 / LIS lab report ledger

    \b
    更多帮助 (More Help):
      inspection-indexer run --help     查看 run 命令详细帮助
      inspection-indexer validate --help 查看 validate 命令详细帮助
      inspection-indexer --help        查看全局帮助
    """
    if version:
        console.print(f"飞检证据链索引器 v{__version__}")
        console.print(f"Inspection Evidence Indexer v{__version__}")
        ctx.exit()
        return

    if ctx.invoked_subcommand is None:
        # 没有子命令时显示帮助
        console.print(ctx.get_help())


@cli.command('run')
@click.option(
    '--inspection-list', '-i',
    type=click.Path(exists=True, path_type=Path),
    help='飞检清单文件路径（支持 .yaml/.yml/.xlsx/.xls）/ Inspection list file path'
)
@click.option(
    '--ledgers', '-l',
    type=click.Path(exists=True, path_type=Path),
    help='台账数据目录路径 / Ledger data directory path'
)
@click.option(
    '--config', '-c',
    type=click.Path(exists=True, path_type=Path),
    help='配置文件路径（YAML 格式）/ Configuration file path (YAML format)'
)
@click.option(
    '--output', '-o',
    type=click.Path(path_type=Path),
    default=Path('report.xlsx'),
    help='输出文件路径（默认: report.xlsx）/ Output file path (default: report.xlsx)'
)
@click.option(
    '--format', '-f', 'output_format',
    type=click.Choice(['cli', 'excel', 'both'], case_sensitive=False),
    default='both',
    help='输出格式: cli（控制台表格）, excel（Excel 文件）, both（两者）/ Output format'
)
@click.option(
    '--verbose', '-V',
    is_flag=True,
    help='显示详细日志 / Show verbose output'
)
@click.option(
    '--time-window-before',
    type=int,
    default=24,
    help='时间窗口前推小时数（默认: 24）/ Hours to look back in time window (default: 24)'
)
@click.option(
    '--time-window-after',
    type=int,
    default=24,
    help='时间窗口后推小时数（默认: 24）/ Hours to look forward in time window (default: 24)'
)
@click.option(
    '--ledger-types',
    type=str,
    help='要加载的台账类型（逗号分隔，如: his_orders,billing,nursing,lis）/ Ledger types to load'
)
def run(
    inspection_list: Optional[Path],
    ledgers: Optional[Path],
    config: Optional[Path],
    output: Path,
    output_format: str,
    verbose: bool,
    time_window_before: int,
    time_window_after: int,
    ledger_types: Optional[str]
) -> None:
    """
    执行证据链索引 (Run Evidence Chain Indexing)

    必须指定飞检清单路径（--inspection-list）和台账目录（--ledgers），
    或使用配置文件（--config）。

    Must specify inspection list path (--inspection-list) and ledger directory
    (--ledgers), or use configuration file (--config).

    \b
    示例 (Examples):
      # 基本用法
      inspection-indexer run -i inspection.yaml -l ./ledgers

      # 只输出 Excel 报告
      inspection-indexer run -i inspection.yaml -l ./ledgers -o report.xlsx --format excel

      # 使用配置文件
      inspection-indexer run -c config.yaml

      # 显示详细信息
      inspection-indexer run -i inspection.yaml -l ./ledgers --verbose

      # 自定义时间窗口
      inspection-indexer run -i inspection.yaml -l ./ledgers --time-window-before 48 --time-window-after 12

      # 只加载特定台账
      inspection-indexer run -i inspection.yaml -l ./ledgers --ledger-types his_orders,billing
    """
    global logger

    try:
        # 初始化日志配置
        log_dir = Path.cwd() / "logs"
        logger = setup_logging(
            log_dir=log_dir if verbose else None,
            verbose=verbose,
            log_level=logging.DEBUG if verbose else logging.INFO
        )

        if verbose:
            logger.debug("详细日志模式已启用")

        # 解析台账类型列表
        ledger_types_list = None
        if ledger_types:
            ledger_types_list = [t.strip().lower() for t in ledger_types.split(',')]

        # 时间窗口配置
        time_window = {
            'before': time_window_before,
            'after': time_window_after
        }

        # 从配置文件加载
        if config:
            console.print(f"[cyan]配置文件:[/cyan] {config}")
            logger.info(f"使用配置文件: {config}")

            with open(config, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)

            # 从配置获取飞检清单路径
            inspection_list_path = config_data.get('inspection_list')
            if inspection_list_path:
                inspection_list_path = Path(inspection_list_path)
            else:
                error_msg = "配置文件缺少 'inspection_list' 字段"
                logger.error(error_msg)
                raise CLIError(error_msg)

            # 从配置加载台账
            ledgers_data = load_ledgers_from_config(config_data, verbose)

            # 执行索引
            run_indexer(
                inspection_list_path=inspection_list_path,
                ledgers=ledgers_data,
                output_path=output,
                output_format=output_format,
                show_details=verbose,
                time_window=time_window
            )

        # 从命令行参数加载
        elif inspection_list and ledgers:
            console.print(f"[cyan]飞检清单:[/cyan] {inspection_list}")
            console.print(f"[cyan]台账目录:[/cyan] {ledgers}")
            logger.info(f"飞检清单: {inspection_list}")
            logger.info(f"台账目录: {ledgers}")

            # 加载台账数据
            ledgers_data = load_ledgers_from_dir(ledgers, ledger_types_list, verbose)

            if not ledgers_data:
                error_msg = "未找到任何台账数据"
                logger.error(error_msg)
                raise CLIError(error_msg)

            # 执行索引
            run_indexer(
                inspection_list_path=inspection_list,
                ledgers=ledgers_data,
                output_path=output,
                output_format=output_format,
                show_details=verbose,
                time_window=time_window
            )

        else:
            error_msg = (
                "必须指定飞检清单路径（--inspection-list）和台账目录（--ledgers），"
                "或使用配置文件（--config）"
            )
            logger.error(error_msg)
            raise CLIError(error_msg)

    except CLIError as e:
        console.print(f"[red]错误:[/red] {e}")
        if logger:
            logger.error(f"CLI 错误: {e}")
        sys.exit(1)
    except InspectionIndexerError as e:
        error_msg = get_error_message(e, verbose)
        console.print(f"[red]错误:[/red] {error_msg}")
        if logger:
            log_exception(logger, e, "应用错误", include_traceback=verbose)
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]未预期的错误:[/red] {e}")
        if logger:
            log_exception(logger, e, "未预期的错误", include_traceback=True)
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command('validate')
@click.option(
    '--inspection-list', '-i',
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help='飞检清单文件路径 / Inspection list file path'
)
def validate(inspection_list: Path) -> None:
    """
    验证飞检清单格式 (Validate Inspection List Format)

    检查飞检清单文件格式是否正确，并显示解析结果摘要。

    Validates inspection list file format and shows parsing result summary.

    \b
    示例 (Examples):
      inspection-indexer validate -i inspection.yaml
      inspection-indexer validate -i inspection.xlsx
    """
    try:
        console.print(f"[cyan]验证飞检清单:[/cyan] {inspection_list}")

        # 检查文件格式
        if not is_supported_format(inspection_list):
            console.print("[red]错误:[/red] 不支持的文件格式")
            console.print("支持的格式: .yaml, .yml, .xlsx, .xls")
            sys.exit(1)

        # 解析文件
        data = parse_inspection_list(inspection_list)

        # 显示摘要
        console.print(f"[green]✓[/green] 格式验证通过")
        console.print()
        console.print(f"检查项数量: {len(data)}")

        if len(data) > 0:
            # 显示列信息
            console.print(f"列: {', '.join(data.columns.tolist())}")

            # 显示前几行
            console.print()
            console.print("[cyan]前 5 条记录:[/cyan]")
            for idx, row in data.head(5).iterrows():
                item_id = row.get('item_id', 'N/A')
                category = row.get('category', 'N/A')
                description = row.get('description', 'N/A')
                console.print(f"  {item_id} | {category} | {description[:30]}...")

    except ParserFactoryError as e:
        console.print(f"[red]验证失败:[/red] {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]未预期的错误:[/red] {e}")
        sys.exit(1)


@cli.command('info')
def info() -> None:
    """
    显示支持的格式和台账类型信息 (Show Supported Formats and Ledger Types)

    显示飞检清单支持的文件格式和台账类型列表。

    Shows supported inspection list formats and ledger types.
    """
    console.print("[bold cyan]飞检证据链索引器[/bold cyan] v" + __version__)
    console.print()

    # 支持的飞检清单格式
    console.print("[bold]支持的飞检清单格式:[/bold]")
    console.print("  YAML: .yaml, .yml")
    console.print("  Excel: .xlsx, .xls")
    console.print()

    # 支持的台账类型
    console.print("[bold]支持的台账类型:[/bold]")
    for ledger_type in get_supported_ledger_types():
        type_name = get_ledger_type_name(ledger_type)
        console.print(f"  {ledger_type}: {type_name}")
    console.print()

    # 台账文件命名约定
    console.print("[bold]台账文件命名约定:[/bold]")
    console.print("  <台账类型>.csv 或 <台账类型>.xlsx")
    console.print("  例如: his_orders.csv, billing.xlsx, nursing.csv, lis.xlsx")


@cli.command('example')
@click.option(
    '--output-dir', '-o',
    type=click.Path(path_type=Path),
    default=Path('.'),
    help='输出目录（默认: 当前目录）/ Output directory (default: current directory)'
)
def example(output_dir: Path) -> None:
    """
    生成示例配置文件和飞检清单 (Generate Example Files)

    创建示例 YAML 配置文件和飞检清单，便于快速上手。

    Creates example YAML configuration file and inspection list for quick start.

    \b
    示例 (Examples):
      # 在当前目录生成示例文件
      inspection-indexer example

      # 指定输出目录
      inspection-indexer example -o ./examples
    """
    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        # 示例配置文件
        config_path = output_dir / "config.example.yaml"
        config_content = """# 飞检证据链索引器配置文件示例
# Inspection Evidence Indexer Configuration Example

# 飞检清单文件路径
inspection_list: ./data/inspection_list.yaml

# 台账数据配置
ledgers:
  # HIS 医嘱台账
  - type: his_orders
    path: ./data/his_orders.csv
    # field_mapping:  # 可选：自定义字段映射
    #   患者ID: patient_id
    #   医嘱时间: order_time

  # 计费台账
  - type: billing
    path: ./data/billing.csv

  # 护理记录台账
  - type: nursing
    path: ./data/nursing.csv

  # LIS 检验报告台账
  - type: lis
    path: ./data/lis.csv

# 时间窗口配置（小时）
time_window:
  before: 24  # 前推 24 小时
  after: 24   # 后推 24 小时

# 输出配置
output:
  format: both  # cli / excel / both
  path: ./report.xlsx
"""
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)
        console.print(f"[green]✓[/green] 创建示例配置文件: {config_path}")

        # 示例飞检清单
        inspection_path = output_dir / "inspection_list.example.yaml"
        inspection_content = """# 飞检清单示例
# Inspection List Example

items:
  # 检查项 1：医嘱与计费一致性
  - item_id: "1"
    category: "医嘱计费"
    description: "检查医嘱与计费记录的一致性"
    required_fields:
      - patient_id
      - order_time
      - order_content
      - amount
    related_tables:
      - his_orders
      - billing
    time_window:
      before: 24
      after: 24

  # 检查项 2：护理记录完整性
  - item_id: "2"
    category: "护理记录"
    description: "检查护理记录是否完整"
    required_fields:
      - patient_id
      - record_time
      - record_type
      - nurse_id
    related_tables:
      - nursing

  # 检查项 3：检验报告匹配
  - item_id: "3"
    category: "检验报告"
    description: "检查检验报告是否与医嘱匹配"
    required_fields:
      - patient_id
      - test_time
      - test_item
      - result
    related_tables:
      - lis
      - his_orders

  # 检查项 4：体温单记录
  - item_id: "4"
    category: "护理记录"
    description: "检查体温单记录是否按时填写"
    required_fields:
      - patient_id
      - record_time
      - temperature
    related_tables:
      - nursing
    match_criteria:
      record_type:
        - 体温单
        - 生命体征

  # 检查项 5：危急值报告
  - item_id: "5"
    category: "检验报告"
    description: "检查危急值是否及时报告和处理"
    required_fields:
      - patient_id
      - test_time
      - test_item
      - result_flag
    related_tables:
      - lis
    match_criteria:
      result_flag: P  # P 表示危急值
"""
        with open(inspection_path, 'w', encoding='utf-8') as f:
            f.write(inspection_content)
        console.print(f"[green]✓[/green] 创建示例飞检清单: {inspection_path}")

        console.print()
        console.print("[cyan]使用方法:[/cyan]")
        console.print(f"  1. 复制 {config_path} 为 config.yaml 并修改配置")
        console.print(f"  2. 复制 {inspection_path} 为 inspection_list.yaml 并修改检查项")
        console.print(f"  3. 运行: inspection-indexer run -c config.yaml")

    except Exception as e:
        console.print(f"[red]创建示例文件失败:[/red] {e}")
        sys.exit(1)


# 主入口
def main() -> None:
    """主入口函数"""
    cli()


if __name__ == '__main__':
    main()
