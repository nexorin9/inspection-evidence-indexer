"""
测试日志配置模块
"""

import pytest
import logging
import sys
from pathlib import Path
from io import StringIO
import tempfile
import os
import gc

# 添加 src 目录到路径
src_dir = Path(__file__).parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from logger import (
    LoggerConfig,
    setup_logging,
    get_logger,
    set_verbose,
    log_exception,
    log_operation_start,
    log_operation_end,
    log_data_summary,
    log_warning_with_context,
    LogContext,
    create_default_log_dir
)


def close_all_handlers(logger):
    """关闭 Logger 的所有 handlers"""
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)


class TestLoggerConfig:
    """测试日志配置类"""

    def test_default_config(self):
        """测试默认配置"""
        config = LoggerConfig()
        assert config.name == "inspection_indexer"
        assert config.log_level == logging.INFO
        assert config.verbose is False
        assert config.max_file_size == 10 * 1024 * 1024
        assert config.backup_count == 5

    def test_custom_config(self):
        """测试自定义配置"""
        config = LoggerConfig(
            name="test_logger",
            log_level=logging.DEBUG,
            verbose=True,
            max_file_size=5 * 1024 * 1024,
            backup_count=3
        )
        assert config.name == "test_logger"
        assert config.log_level == logging.DEBUG
        assert config.verbose is True
        assert config.max_file_size == 5 * 1024 * 1024
        assert config.backup_count == 3

    def test_setup_creates_logger(self):
        """测试设置创建 Logger"""
        config = LoggerConfig(name="test_logger")
        logger = config.setup()
        assert logger is not None
        assert logger.name == "test_logger"

    def test_setup_with_log_dir(self):
        """测试带日志目录的设置"""
        tmpdir = tempfile.mkdtemp()
        try:
            log_dir = Path(tmpdir) / "logs"
            config = LoggerConfig(name="test_logger", log_dir=log_dir)
            logger = config.setup()
            assert logger is not None
            assert log_dir.exists()
            # 关闭 handlers 释放文件句柄
            close_all_handlers(logger)
        finally:
            gc.collect()
            # 清理临时目录
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_get_logger_before_setup(self):
        """测试设置前获取 Logger"""
        config = LoggerConfig(name="test_logger")
        logger = config.get_logger()
        assert logger is not None

    def test_set_verbose(self):
        """测试设置详细模式"""
        config = LoggerConfig()
        config.setup()
        config.set_verbose(True)
        assert config.verbose is True

    def test_set_level(self):
        """测试设置日志级别"""
        config = LoggerConfig()
        config.setup()
        config.set_level(logging.DEBUG)
        assert config.log_level == logging.DEBUG


class TestSetupLogging:
    """测试日志设置函数"""

    def test_setup_logging_basic(self):
        """测试基本日志设置"""
        logger = setup_logging()
        assert logger is not None
        assert logger.name == "inspection_indexer"

    def test_setup_logging_with_verbose(self):
        """测试详细模式设置"""
        logger = setup_logging(verbose=True)
        assert logger is not None

    def test_setup_logging_with_log_dir(self):
        """测试带日志目录的设置"""
        tmpdir = tempfile.mkdtemp()
        try:
            log_dir = Path(tmpdir) / "logs"
            logger = setup_logging(log_dir=log_dir)
            assert logger is not None
            assert log_dir.exists()
            # 关闭 handlers 释放文件句柄
            close_all_handlers(logger)
        finally:
            gc.collect()
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)


class TestGetLogger:
    """测试获取 Logger 函数"""

    def test_get_logger_default(self):
        """测试获取默认 Logger"""
        setup_logging()
        logger = get_logger()
        assert logger is not None

    def test_get_logger_with_name(self):
        """测试获取命名 Logger"""
        setup_logging()
        logger = get_logger("parser")
        assert logger is not None
        assert "parser" in logger.name


class TestSetVerbose:
    """测试设置详细模式函数"""

    def test_set_verbose_true(self):
        """测试设置详细模式为 True"""
        setup_logging()
        set_verbose(True)
        # 验证不会抛出异常


class TestLogFunctions:
    """测试日志记录函数"""

    def test_log_operation_start(self, caplog):
        """测试记录操作开始"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        with caplog.at_level(logging.INFO):
            log_operation_start(logger, "测试操作", 参数="值")
        assert "测试操作" in caplog.text

    def test_log_operation_end_success(self, caplog):
        """测试记录操作结束（成功）"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        with caplog.at_level(logging.INFO):
            log_operation_end(logger, "测试操作", success=True, duration=1.5)
        assert "测试操作" in caplog.text
        assert "成功" in caplog.text

    def test_log_operation_end_failure(self, caplog):
        """测试记录操作结束（失败）"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        with caplog.at_level(logging.WARNING):
            log_operation_end(logger, "测试操作", success=False, duration=1.5)
        assert "测试操作" in caplog.text
        assert "失败" in caplog.text

    def test_log_data_summary(self, caplog):
        """测试记录数据摘要"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        with caplog.at_level(logging.INFO):
            log_data_summary(logger, "台账数据", 100, "his_orders.csv")
        assert "台账数据" in caplog.text
        assert "100" in caplog.text

    def test_log_warning_with_context(self, caplog):
        """测试记录带上下文的警告"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        with caplog.at_level(logging.WARNING):
            log_warning_with_context(
                logger,
                "数据格式错误",
                context={"文件": "test.csv", "行号": 10},
                suggestion="检查文件格式"
            )
        assert "数据格式错误" in caplog.text

    def test_log_exception(self, caplog):
        """测试记录异常"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()
        error = ValueError("测试异常")
        with caplog.at_level(logging.ERROR):
            log_exception(logger, error, "操作失败")
        assert "操作失败" in caplog.text


class TestLogContext:
    """测试日志上下文管理器"""

    def test_log_context_success(self, caplog):
        """测试日志上下文（成功）"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()

        with caplog.at_level(logging.INFO):
            with LogContext(logger, "测试操作", 参数="值"):
                pass  # 操作成功

        # 验证开始和结束日志
        assert "开始" in caplog.text
        assert "完成" in caplog.text

    def test_log_context_with_exception(self, caplog):
        """测试日志上下文（异常）"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()

        with caplog.at_level(logging.INFO):
            try:
                with LogContext(logger, "测试操作"):
                    raise ValueError("测试异常")
            except ValueError:
                pass

        # 验证开始和结束日志
        assert "开始" in caplog.text
        assert "完成" in caplog.text

    def test_log_context_set_success(self, caplog):
        """测试日志上下文设置成功状态"""
        setup_logging(log_level=logging.DEBUG)
        logger = get_logger()

        with caplog.at_level(logging.INFO):
            with LogContext(logger, "测试操作") as ctx:
                ctx.set_success(True)

        assert "成功" in caplog.text


class TestCreateDefaultLogDir:
    """测试创建默认日志目录"""

    def test_create_default_log_dir_cwd(self):
        """测试在当前目录创建日志目录"""
        log_dir = create_default_log_dir()
        assert log_dir.exists()
        # 清理（如果目录不为空则跳过清理）
        if log_dir.exists():
            try:
                import shutil
                shutil.rmtree(log_dir, ignore_errors=True)
            except Exception:
                pass  # 忽略清理失败

    def test_create_default_log_dir_custom(self):
        """测试在指定目录创建日志目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            project_dir = Path(tmpdir)
            log_dir = create_default_log_dir(project_dir)
            assert log_dir.exists()
            assert str(log_dir).endswith("logs")


class TestLoggerOutput:
    """测试日志输出"""

    def test_logger_outputs_to_console(self, capsys):
        """测试日志输出到控制台"""
        setup_logging(verbose=True)
        logger = get_logger()
        logger.info("测试消息")

        captured = capsys.readouterr()
        # 日志应该输出到 stdout
        assert "测试消息" in captured.out or "测试消息" in captured.err

    def test_logger_outputs_to_file(self):
        """测试日志输出到文件"""
        tmpdir = tempfile.mkdtemp()
        try:
            log_dir = Path(tmpdir) / "logs"
            logger = setup_logging(log_dir=log_dir, verbose=True)
            logger.info("测试消息")

            # 检查日志文件是否存在
            log_file = log_dir / "inspection_indexer.log"
            assert log_file.exists()

            # 检查日志内容
            content = log_file.read_text(encoding='utf-8')
            assert "测试消息" in content

            # 关闭 handlers 释放文件句柄
            close_all_handlers(logger)
        finally:
            gc.collect()
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_error_log_file(self):
        """测试错误日志文件"""
        tmpdir = tempfile.mkdtemp()
        try:
            log_dir = Path(tmpdir) / "logs"
            logger = setup_logging(log_dir=log_dir)
            logger.error("错误消息")

            # 检查错误日志文件
            error_log_file = log_dir / "inspection_indexer_error.log"
            assert error_log_file.exists()

            content = error_log_file.read_text(encoding='utf-8')
            assert "错误消息" in content

            # 关闭 handlers 释放文件句柄
            close_all_handlers(logger)
        finally:
            gc.collect()
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)
            assert "错误消息" in content


class TestLogLevels:
    """测试日志级别"""

    def test_debug_level_in_verbose_mode(self, caplog):
        """测试详细模式下的调试级别"""
        setup_logging(verbose=True, log_level=logging.DEBUG)
        logger = get_logger()

        with caplog.at_level(logging.DEBUG):
            logger.debug("调试消息")

        assert "调试消息" in caplog.text

    def test_info_level(self, caplog):
        """测试信息级别"""
        setup_logging(log_level=logging.INFO)
        logger = get_logger()

        with caplog.at_level(logging.INFO):
            logger.info("信息消息")

        assert "信息消息" in caplog.text

    def test_warning_level(self, caplog):
        """测试警告级别"""
        setup_logging(log_level=logging.WARNING)
        logger = get_logger()

        with caplog.at_level(logging.WARNING):
            logger.warning("警告消息")

        assert "警告消息" in caplog.text

    def test_error_level(self, caplog):
        """测试错误级别"""
        setup_logging(log_level=logging.ERROR)
        logger = get_logger()

        with caplog.at_level(logging.ERROR):
            logger.error("错误消息")

        assert "错误消息" in caplog.text
