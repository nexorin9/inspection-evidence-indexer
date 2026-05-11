"""
飞检证据链索引器 - 日志配置模块
Inspection Evidence Indexer - Logger Configuration

提供统一的日志配置和管理功能
"""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional, Union
from datetime import datetime
import sys


# 默认日志格式
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 详细日志格式（用于调试）
VERBOSE_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"

# 简洁日志格式（用于控制台）
CONSOLE_LOG_FORMAT = "[%(levelname)s] %(message)s"


class LoggerConfig:
    """
    日志配置类
    用于配置和获取日志实例
    """

    def __init__(
        self,
        name: str = "inspection_indexer",
        log_dir: Optional[Union[str, Path]] = None,
        log_level: int = logging.INFO,
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        verbose: bool = False,
        max_file_size: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        log_format: Optional[str] = None,
        date_format: Optional[str] = None
    ):
        """
        初始化日志配置

        Args:
            name: 日志名称
            log_dir: 日志目录路径（可选，默认不记录文件日志）
            log_level: 总体日志级别
            console_level: 控制台日志级别
            file_level: 文件日志级别
            verbose: 是否启用详细模式（显示文件名和行号）
            max_file_size: 单个日志文件最大大小（字节）
            backup_count: 保留的日志文件数量
            log_format: 自定义日志格式
            date_format: 自定义日期格式
        """
        self.name = name
        self.log_dir = Path(log_dir) if log_dir else None
        self.log_level = log_level
        self.console_level = console_level
        self.file_level = file_level
        self.verbose = verbose
        self.max_file_size = max_file_size
        self.backup_count = backup_count
        self.log_format = log_format or (VERBOSE_LOG_FORMAT if verbose else DEFAULT_LOG_FORMAT)
        self.date_format = date_format or DEFAULT_DATE_FORMAT

        self._logger: Optional[logging.Logger] = None
        self._initialized = False

    def setup(self) -> logging.Logger:
        """
        设置日志配置并返回 Logger 实例

        Returns:
            配置好的 Logger 实例
        """
        if self._initialized and self._logger:
            return self._logger

        # 创建或获取 Logger
        self._logger = logging.getLogger(self.name)
        self._logger.setLevel(self.log_level)

        # 清除已有的 handlers（避免重复）
        self._logger.handlers.clear()

        # 创建格式器
        formatter = logging.Formatter(self.log_format, self.date_format)

        # 添加控制台 Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.console_level)
        console_handler.setFormatter(logging.Formatter(
            CONSOLE_LOG_FORMAT if not self.verbose else VERBOSE_LOG_FORMAT,
            self.date_format
        ))
        self._logger.addHandler(console_handler)

        # 添加文件 Handler（如果指定了日志目录）
        if self.log_dir:
            self._setup_file_handler(formatter)

        self._initialized = True
        return self._logger

    def _setup_file_handler(self, formatter: logging.Formatter) -> None:
        """
        设置文件日志 Handler

        Args:
            formatter: 日志格式器
        """
        # 创建日志目录
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 主日志文件
        log_file = self.log_dir / f"{self.name}.log"

        # 使用 RotatingFileHandler 支持日志轮转
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(self.file_level)
        file_handler.setFormatter(formatter)
        self._logger.addHandler(file_handler)

        # 错误日志文件（单独记录 ERROR 及以上级别）
        error_log_file = self.log_dir / f"{self.name}_error.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        self._logger.addHandler(error_handler)

    def get_logger(self) -> logging.Logger:
        """
        获取 Logger 实例

        Returns:
            Logger 实例
        """
        if not self._initialized:
            return self.setup()
        return self._logger

    def set_verbose(self, verbose: bool) -> None:
        """
        设置详细模式

        Args:
            verbose: 是否启用详细模式
        """
        self.verbose = verbose
        self.log_format = VERBOSE_LOG_FORMAT if verbose else DEFAULT_LOG_FORMAT

        # 更新控制台 Handler 的格式
        if self._logger:
            for handler in self._logger.handlers:
                if isinstance(handler, logging.StreamHandler) and not isinstance(handler, logging.FileHandler):
                    new_format = CONSOLE_LOG_FORMAT if not verbose else VERBOSE_LOG_FORMAT
                    handler.setFormatter(logging.Formatter(new_format, self.date_format))

    def set_level(self, level: int) -> None:
        """
        设置日志级别

        Args:
            level: 日志级别（logging.DEBUG, INFO, WARNING, ERROR, CRITICAL）
        """
        self.log_level = level
        if self._logger:
            self._logger.setLevel(level)


# 全局日志配置实例
_global_config: Optional[LoggerConfig] = None


def setup_logging(
    log_dir: Optional[Union[str, Path]] = None,
    verbose: bool = False,
    log_level: int = logging.INFO,
    name: str = "inspection_indexer"
) -> logging.Logger:
    """
    设置全局日志配置

    Args:
        log_dir: 日志目录路径（可选）
        verbose: 是否启用详细模式
        log_level: 日志级别
        name: 日志名称

    Returns:
        配置好的 Logger 实例
    """
    global _global_config

    _global_config = LoggerConfig(
        name=name,
        log_dir=log_dir,
        log_level=log_level,
        console_level=logging.DEBUG if verbose else log_level,
        file_level=logging.DEBUG,
        verbose=verbose
    )

    return _global_config.setup()


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    获取 Logger 实例

    Args:
        name: 子模块名称（可选，如 "parser", "ledger" 等）

    Returns:
        Logger 实例
    """
    global _global_config

    if _global_config:
        logger = _global_config.get_logger()
        if name:
            return logging.getLogger(f"{_global_config.name}.{name}")
        return logger

    # 如果没有全局配置，返回默认 Logger
    return logging.getLogger(name or "inspection_indexer")


def set_verbose(verbose: bool) -> None:
    """
    设置详细模式

    Args:
        verbose: 是否启用详细模式
    """
    global _global_config

    if _global_config:
        _global_config.set_verbose(verbose)


def log_exception(
    logger: logging.Logger,
    error: Exception,
    message: Optional[str] = None,
    level: int = logging.ERROR,
    include_traceback: bool = False
) -> None:
    """
    记录异常日志

    Args:
        logger: Logger 实例
        error: 异常对象
        message: 自定义消息（可选）
        level: 日志级别
        include_traceback: 是否包含堆栈跟踪
    """
    # 处理导入路径 - 支持直接运行和模块导入两种方式
    try:
        from .exceptions import get_error_message, get_error_details, error_to_dict
    except ImportError:
        from exceptions import get_error_message, get_error_details, error_to_dict

    error_msg = message or get_error_message(error, verbose=True)
    details = get_error_details(error)

    if include_traceback:
        logger.log(level, error_msg, exc_info=True)
    else:
        if details:
            logger.log(level, f"{error_msg}\n详细信息: {details}")
        else:
            logger.log(level, error_msg)


def log_operation_start(logger: logging.Logger, operation: str, **kwargs) -> None:
    """
    记录操作开始日志

    Args:
        logger: Logger 实例
        operation: 操作名称
        **kwargs: 操作参数
    """
    params_str = ""
    if kwargs:
        params_str = " | " + " | ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.info(f"[开始] {operation}{params_str}")


def log_operation_end(
    logger: logging.Logger,
    operation: str,
    success: bool = True,
    duration: Optional[float] = None,
    **kwargs
) -> None:
    """
    记录操作结束日志

    Args:
        logger: Logger 实例
        operation: 操作名称
        success: 是否成功
        duration: 持续时间（秒）
        **kwargs: 结果参数
    """
    status = "成功" if success else "失败"
    duration_str = f" | 耗时: {duration:.2f}s" if duration else ""
    params_str = ""
    if kwargs:
        params_str = " | " + " | ".join(f"{k}={v}" for k, v in kwargs.items())

    if success:
        logger.info(f"[完成] {operation} - {status}{duration_str}{params_str}")
    else:
        logger.warning(f"[完成] {operation} - {status}{duration_str}{params_str}")


def log_data_summary(
    logger: logging.Logger,
    data_name: str,
    count: int,
    source: Optional[str] = None,
    extra_info: Optional[dict] = None
) -> None:
    """
    记录数据摘要日志

    Args:
        logger: Logger 实例
        data_name: 数据名称
        count: 数据条数
        source: 数据来源
        extra_info: 额外信息
    """
    source_str = f" | 来源: {source}" if source else ""
    extra_str = ""
    if extra_info:
        extra_str = " | " + " | ".join(f"{k}={v}" for k, v in extra_info.items())

    logger.info(f"[数据] {data_name}: {count} 条记录{source_str}{extra_str}")


def log_warning_with_context(
    logger: logging.Logger,
    message: str,
    context: Optional[dict] = None,
    suggestion: Optional[str] = None
) -> None:
    """
    记录带上下文的警告日志

    Args:
        logger: Logger 实例
        message: 警告消息
        context: 上下文信息
        suggestion: 建议操作
    """
    context_str = ""
    if context:
        context_str = "\n上下文: " + " | ".join(f"{k}={v}" for k, v in context.items())

    suggestion_str = ""
    if suggestion:
        suggestion_str = f"\n建议: {suggestion}"

    logger.warning(f"{message}{context_str}{suggestion_str}")


class LogContext:
    """
    日志上下文管理器
    用于记录操作的开始和结束
    """

    def __init__(
        self,
        logger: logging.Logger,
        operation: str,
        **kwargs
    ):
        """
        初始化日志上下文

        Args:
            logger: Logger 实例
            operation: 操作名称
            **kwargs: 操作参数
        """
        self.logger = logger
        self.operation = operation
        self.kwargs = kwargs
        self.start_time: Optional[datetime] = None
        self.success = True

    def __enter__(self):
        self.start_time = datetime.now()
        log_operation_start(self.logger, self.operation, **self.kwargs)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0

        if exc_type is not None:
            self.success = False
            log_exception(self.logger, exc_val, f"{self.operation} 失败", include_traceback=True)

        log_operation_end(
            self.logger,
            self.operation,
            success=self.success,
            duration=duration,
            **self.kwargs
        )

        return False  # 不抑制异常

    def set_success(self, success: bool) -> None:
        """
        设置操作是否成功

        Args:
            success: 是否成功
        """
        self.success = success


def create_default_log_dir(project_dir: Optional[Path] = None) -> Path:
    """
    创建默认日志目录

    Args:
        project_dir: 项目目录（可选）

    Returns:
        日志目录路径
    """
    if project_dir:
        log_dir = project_dir / "logs"
    else:
        # 使用当前工作目录
        log_dir = Path.cwd() / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir