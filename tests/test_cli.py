"""
CLI 入口单元测试
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import pandas as pd
import yaml
from click.testing import CliRunner

# 使用模块导入方式
import sys
_project_dir = Path(__file__).parent.parent
if str(_project_dir) not in sys.path:
    sys.path.insert(0, str(_project_dir))

# 导入 CLI 模块（作为 src.cli 导入）
from src.cli import cli as cli_app, CLIError, load_ledgers_from_dir, load_ledgers_from_config


class TestCLIHelp:
    """CLI 帮助测试"""

    def test_version_flag(self):
        """测试 --version 参数"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['--version'])
        assert result.exit_code == 0
        assert '飞检证据链索引器' in result.output
        assert 'v1.0.0' in result.output

    def test_help_flag(self):
        """测试 --help 参数"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['--help'])
        assert result.exit_code == 0
        assert '飞检证据链索引器' in result.output
        assert 'Inspection Evidence Indexer' in result.output

    def test_run_help(self):
        """测试 run 子命令帮助"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['run', '--help'])
        assert result.exit_code == 0
        assert '--inspection-list' in result.output
        assert '--ledgers' in result.output
        assert '--config' in result.output
        assert '--output' in result.output
        assert '--format' in result.output
        assert '--verbose' in result.output

    def test_validate_help(self):
        """测试 validate 子命令帮助"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['validate', '--help'])
        assert result.exit_code == 0
        assert '--inspection-list' in result.output

    def test_info_command(self):
        """测试 info 子命令"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['info'])
        assert result.exit_code == 0
        assert '支持的飞检清单格式' in result.output
        assert '支持的台账类型' in result.output
        assert 'his_orders' in result.output
        assert 'billing' in result.output


class TestValidateCommand:
    """validate 子命令测试"""

    def test_validate_yaml_inspection_list(self):
        """测试验证 YAML 格式飞检清单"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试 YAML 文件
            yaml_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "测试"
    description: "测试检查项"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            yaml_path.write_text(yaml_content, encoding='utf-8')

            result = runner.invoke(cli_app, ['validate', '-i', str(yaml_path)])
            assert result.exit_code == 0
            assert '格式验证通过' in result.output
            assert '检查项数量' in result.output

    def test_validate_excel_inspection_list(self):
        """测试验证 Excel 格式飞检清单"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试 Excel 文件
            excel_path = Path(tmpdir) / 'inspection.xlsx'
            df = pd.DataFrame({
                'item_id': ['1', '2'],
                'category': ['测试', '测试'],
                'description': ['检查项1', '检查项2'],
                'required_fields': ['patient_id', 'patient_id'],
                'related_tables': ['his_orders', 'billing']
            })
            df.to_excel(excel_path, index=False)

            result = runner.invoke(cli_app, ['validate', '-i', str(excel_path)])
            assert result.exit_code == 0
            assert '格式验证通过' in result.output

    def test_validate_unsupported_format(self):
        """测试验证不支持的格式"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建不支持的格式文件
            txt_path = Path(tmpdir) / 'inspection.txt'
            txt_path.write_text('test', encoding='utf-8')

            result = runner.invoke(cli_app, ['validate', '-i', str(txt_path)])
            assert result.exit_code == 1
            assert '不支持的文件格式' in result.output

    def test_validate_file_not_found(self):
        """测试验证文件不存在"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['validate', '-i', 'nonexistent.yaml'])
        # Click 会自动处理文件不存在的情况
        assert result.exit_code != 0


class TestExampleCommand:
    """example 子命令测试"""

    def test_generate_example_files(self):
        """测试生成示例文件"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(cli_app, ['example', '-o', tmpdir])
            assert result.exit_code == 0

            # 检查生成的文件
            config_path = Path(tmpdir) / 'config.example.yaml'
            inspection_path = Path(tmpdir) / 'inspection_list.example.yaml'

            assert config_path.exists()
            assert inspection_path.exists()

            # 验证配置文件内容
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            assert 'inspection_list' in config_data
            assert 'ledgers' in config_data

            # 验证飞检清单内容
            with open(inspection_path, 'r', encoding='utf-8') as f:
                inspection_data = yaml.safe_load(f)
            assert 'items' in inspection_data
            assert len(inspection_data['items']) > 0


class TestLoadLedgersFromDir:
    """台账目录加载测试"""

    def test_load_ledgers_from_csv(self):
        """测试从 CSV 文件加载台账"""
        with tempfile.TemporaryDirectory() as tmpdir:
            ledgers_dir = Path(tmpdir)

            # 创建 HIS 医嘱台账（包含必需字段）
            his_path = ledgers_dir / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001', 'P002'],
                'order_time': ['2024-01-01 10:00', '2024-01-01 11:00'],
                'order_type': ['药品', '检查'],
                'order_content': ['阿莫西林', '血常规'],
                'department': ['内科', '外科']
            })
            df.to_csv(his_path, index=False)

            # 加载台账
            ledgers = load_ledgers_from_dir(ledgers_dir)

            assert 'his_orders' in ledgers
            assert len(ledgers['his_orders']) == 2

    def test_load_ledgers_from_excel(self):
        """测试从 Excel 文件加载台账"""
        with tempfile.TemporaryDirectory() as tmpdir:
            ledgers_dir = Path(tmpdir)

            # 创建计费台账
            billing_path = ledgers_dir / 'billing.xlsx'
            df = pd.DataFrame({
                'patient_id': ['P001', 'P002'],
                'billing_time': ['2024-01-01 10:00', '2024-01-01 11:00'],
                'amount': [100.0, 200.0],
                'item_name': ['药品A', '检查B']
            })
            df.to_excel(billing_path, index=False)

            # 加载台账
            ledgers = load_ledgers_from_dir(ledgers_dir)

            assert 'billing' in ledgers
            assert len(ledgers['billing']) == 2

    def test_load_specific_ledger_types(self):
        """测试只加载指定类型的台账"""
        with tempfile.TemporaryDirectory() as tmpdir:
            ledgers_dir = Path(tmpdir)

            # 创建多个台账文件（包含必需字段）
            his_path = ledgers_dir / 'his_orders.csv'
            df_his = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林']
            })
            df_his.to_csv(his_path, index=False)

            billing_path = ledgers_dir / 'billing.csv'
            df_billing = pd.DataFrame({
                'patient_id': ['P001'],
                'billing_time': ['2024-01-01 10:00'],
                'item_name': ['药品A'],
                'amount': [100.0]
            })
            df_billing.to_csv(billing_path, index=False)

            nursing_path = ledgers_dir / 'nursing.csv'
            df_nursing = pd.DataFrame({
                'patient_id': ['P001'],
                'record_time': ['2024-01-01 10:00'],
                'record_type': ['体温单']
            })
            df_nursing.to_csv(nursing_path, index=False)

            # 只加载 his_orders 和 billing
            ledgers = load_ledgers_from_dir(ledgers_dir, ['his_orders', 'billing'])

            assert 'his_orders' in ledgers
            assert 'billing' in ledgers
            assert 'nursing' not in ledgers

    def test_load_ledgers_dir_not_found(self):
        """测试台账目录不存在"""
        with pytest.raises(CLIError):
            load_ledgers_from_dir(Path('/nonexistent/path'))


class TestLoadLedgersFromConfig:
    """从配置加载台账测试"""

    def test_load_ledgers_from_config(self):
        """测试从配置加载台账"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建台账文件（包含必需字段）
            his_path = Path(tmpdir) / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001', 'P002'],
                'order_time': ['2024-01-01 10:00', '2024-01-01 11:00'],
                'order_content': ['阿莫西林', '血常规'],
                'order_type': ['药品', '检查'],
                'department': ['内科', '外科']
            })
            df.to_csv(his_path, index=False)

            # 创建配置
            config = {
                'ledgers': [
                    {
                        'type': 'his_orders',
                        'path': str(his_path)
                    }
                ]
            }

            # 加载台账
            ledgers = load_ledgers_from_config(config)

            assert 'his_orders' in ledgers
            assert len(ledgers['his_orders']) == 2

    def test_load_ledgers_with_field_mapping(self):
        """测试带字段映射的配置"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建台账文件（使用自定义列名，包含必需字段）
            his_path = Path(tmpdir) / 'his_orders.csv'
            df = pd.DataFrame({
                '患者ID': ['P001', 'P002'],
                '医嘱时间': ['2024-01-01 10:00', '2024-01-01 11:00'],
                '医嘱内容': ['阿莫西林', '血常规'],
                '医嘱类型': ['药品', '检查'],
                '科室': ['内科', '外科']
            })
            df.to_csv(his_path, index=False)

            # 创建配置（带字段映射）
            config = {
                'ledgers': [
                    {
                        'type': 'his_orders',
                        'path': str(his_path),
                        'field_mapping': {
                            '患者ID': 'patient_id',
                            '医嘱时间': 'order_time',
                            '医嘱内容': 'order_content',
                            '医嘱类型': 'order_type',
                            '科室': 'department'
                        }
                    }
                ]
            }

            # 加载台账
            ledgers = load_ledgers_from_config(config)

            assert 'his_orders' in ledgers
            # 验证字段映射生效
            assert 'patient_id' in ledgers['his_orders'].columns

    def test_load_ledgers_empty_config(self):
        """测试空配置"""
        ledgers = load_ledgers_from_config({})
        assert len(ledgers) == 0

    def test_load_ledgers_invalid_config(self):
        """测试无效配置（缺少 type 或 path）"""
        config = {
            'ledgers': [
                {'type': 'his_orders'},  # 缺少 path
                {'path': '/some/path'},  # 缺少 type
            ]
        }

        ledgers = load_ledgers_from_config(config)
        assert len(ledgers) == 0


class TestRunCommand:
    """run 子命令测试"""

    def test_run_missing_required_args(self):
        """测试缺少必要参数"""
        runner = CliRunner()
        result = runner.invoke(cli_app, ['run'])
        assert result.exit_code != 0

    def test_run_with_config(self):
        """测试使用配置文件运行"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建台账（包含必需字段）
            his_path = Path(tmpdir) / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林'],
                'order_type': ['药品'],
                'department': ['内科']
            })
            df.to_csv(his_path, index=False)

            # 创建配置
            config_path = Path(tmpdir) / 'config.yaml'
            config_content = f"""
inspection_list: {inspection_path}
ledgers:
  - type: his_orders
    path: {his_path}
"""
            config_path.write_text(config_content, encoding='utf-8')

            # 运行
            result = runner.invoke(cli_app, ['run', '-c', str(config_path), '-f', 'cli'])
            assert result.exit_code == 0
            assert '飞检清单解析完成' in result.output

    def test_run_with_args(self):
        """测试使用命令行参数运行"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建台账目录
            ledgers_dir = Path(tmpdir) / 'ledgers'
            ledgers_dir.mkdir()

            his_path = ledgers_dir / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林'],
                'order_type': ['药品'],
                'department': ['内科']
            })
            df.to_csv(his_path, index=False)

            # 运行
            result = runner.invoke(cli_app, [
                'run',
                '-i', str(inspection_path),
                '-l', str(ledgers_dir),
                '-f', 'cli'
            ])
            assert result.exit_code == 0
            assert '飞检清单解析完成' in result.output

    def test_run_excel_output(self):
        """测试 Excel 输出"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建台账目录
            ledgers_dir = Path(tmpdir) / 'ledgers'
            ledgers_dir.mkdir()

            his_path = ledgers_dir / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林'],
                'order_type': ['药品'],
                'department': ['内科']
            })
            df.to_csv(his_path, index=False)

            output_path = Path(tmpdir) / 'report.xlsx'

            # 运行
            result = runner.invoke(cli_app, [
                'run',
                '-i', str(inspection_path),
                '-l', str(ledgers_dir),
                '-o', str(output_path),
                '-f', 'excel'
            ])
            assert result.exit_code == 0
            assert output_path.exists()

    def test_run_verbose_mode(self):
        """测试详细模式"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建台账目录
            ledgers_dir = Path(tmpdir) / 'ledgers'
            ledgers_dir.mkdir()

            his_path = ledgers_dir / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林'],
                'order_type': ['药品'],
                'department': ['内科']
            })
            df.to_csv(his_path, index=False)

            # 运行（详细模式）
            result = runner.invoke(cli_app, [
                'run',
                '-i', str(inspection_path),
                '-l', str(ledgers_dir),
                '-f', 'cli',
                '-V'
            ])
            assert result.exit_code == 0

    def test_run_time_window_options(self):
        """测试时间窗口参数"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建台账目录
            ledgers_dir = Path(tmpdir) / 'ledgers'
            ledgers_dir.mkdir()

            his_path = ledgers_dir / 'his_orders.csv'
            df = pd.DataFrame({
                'patient_id': ['P001'],
                'order_time': ['2024-01-01 10:00'],
                'order_content': ['阿莫西林'],
                'order_type': ['药品'],
                'department': ['内科']
            })
            df.to_csv(his_path, index=False)

            # 运行（自定义时间窗口）
            result = runner.invoke(cli_app, [
                'run',
                '-i', str(inspection_path),
                '-l', str(ledgers_dir),
                '-f', 'cli',
                '--time-window-before', '48',
                '--time-window-after', '48'
            ])
            assert result.exit_code == 0


class TestCLIErrorHandling:
    """CLI 错误处理测试"""

    def test_error_no_ledgers_found(self):
        """测试找不到台账数据"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建飞检清单
            inspection_path = Path(tmpdir) / 'inspection.yaml'
            yaml_content = """
items:
  - item_id: "1"
    category: "医嘱"
    description: "检查医嘱完整性"
    required_fields:
      - patient_id
    related_tables:
      - his_orders
"""
            inspection_path.write_text(yaml_content, encoding='utf-8')

            # 创建空台账目录
            ledgers_dir = Path(tmpdir) / 'ledgers'
            ledgers_dir.mkdir()

            # 运行
            result = runner.invoke(cli_app, [
                'run',
                '-i', str(inspection_path),
                '-l', str(ledgers_dir),
                '-f', 'cli'
            ])
            assert result.exit_code == 1
            assert '未找到任何台账数据' in result.output

    def test_error_invalid_config(self):
        """测试无效配置文件"""
        runner = CliRunner()

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建无效配置（缺少 inspection_list）
            config_path = Path(tmpdir) / 'config.yaml'
            config_path.write_text('ledgers:\n  - type: his_orders\n', encoding='utf-8')

            # 运行
            result = runner.invoke(cli_app, ['run', '-c', str(config_path)])
            assert result.exit_code == 1
            assert '缺少' in result.output or '错误' in result.output


if __name__ == '__main__':
    pytest.main([__file__, '-v'])