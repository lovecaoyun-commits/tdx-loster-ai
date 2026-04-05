"""
日志和错误处理模块
提供统一的日志记录和异常处理机制
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable, Any
import traceback
import functools


# ==================== 日志配置 ====================

class LogFormatter(logging.Formatter):
    """自定义日志格式器"""

    # 不同级别的日志颜色（终端输出）
    COLORS = {
        'DEBUG': '\033[36m',     # 青色
        'INFO': '\033[32m',      # 绿色
        'WARNING': '\033[33m',   # 黄色
        'ERROR': '\033[31m',     # 红色
        'CRITICAL': '\033[35m',  # 紫色
    }
    RESET = '\033[0m'

    # 日志格式
    FORMATS = {
        'default': '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        'detailed': '%(asctime)s [%(levelname)s] %(name)s - %(filename)s:%(lineno)d: %(message)s',
        'simple': '[%(levelname)s] %(message)s',
    }

    def __init__(self, fmt: str = 'default', use_color: bool = True):
        super().__init__()
        self.fmt = self.FORMATS.get(fmt, fmt)
        self.use_color = use_color
        self._formatters = {
            level: logging.Formatter(self.fmt)
            for level in self.COLORS.keys()
        }

    def format(self, record: logging.LogRecord) -> str:
        # 获取原始格式
        formatter = self._formatters.get(record.levelname, self._formatters['default'])
        text = formatter.format(record)

        # 添加颜色
        if self.use_color and record.levelname in self.COLORS:
            text = f"{self.COLORS[record.levelname]}{text}{self.RESET}"

        return text


def setup_logging(
    name: str = 'tdx_ai',
    level: int = logging.INFO,
    log_dir: Optional[str] = None,
    console_output: bool = True,
    file_output: bool = False,
    fmt: str = 'default',
    use_color: bool = True
) -> logging.Logger:
    """
    配置日志系统

    Args:
        name: 日志名称（通常是模块名）
        level: 日志级别
        log_dir: 日志文件目录（如果 file_output=True）
        console_output: 是否输出到控制台
        file_output: 是否输出到文件
        fmt: 日志格式 ('default', 'detailed', 'simple')
        use_color: 是否使用彩色输出（仅控制台）

    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 清除已有的处理器
    logger.handlers.clear()

    # 控制台输出
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(LogFormatter(fmt=fmt, use_color=use_color))
        logger.addHandler(console_handler)

    # 文件输出
    if file_output:
        if log_dir is None:
            log_dir = Path.cwd() / 'logs'

        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)

        # 按日期生成日志文件名
        date_str = datetime.now().strftime('%Y%m%d')
        log_file = log_dir / f"{name}_{date_str}.log"

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(LogFormatter(fmt='detailed', use_color=False))
        logger.addHandler(file_handler)

        logger.info(f"日志文件：{log_file}")

    return logger


# ==================== 异常处理 ====================

class TdxDataError(Exception):
    """数据错误基类"""
    pass


class DataFormatError(TdxDataError):
    """数据格式错误"""
    pass


class DataValidationError(TdxDataError):
    """数据验证错误"""
    pass


class IndicatorCalculationError(TdxDataError):
    """指标计算错误"""
    pass


class SignalGenerationError(TdxDataError):
    """信号生成错误"""
    pass


def handle_exceptions(
    default_return: Any = None,
    reraise: bool = False,
    log_exception: bool = True
) -> Callable:
    """
    异常处理装饰器

    Args:
        default_return: 异常时的默认返回值
        reraise: 是否重新抛出异常
        log_exception: 是否记录异常日志

    Returns:
        装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # 记录异常
                if log_exception:
                    logger = logging.getLogger(func.__module__)
                    logger.error(
                        f"函数 {func.__name__} 执行失败：{e}\n"
                        f"调用栈:\n{traceback.format_exc()}"
                    )

                # 重新抛出
                if reraise:
                    raise

                # 返回默认值
                return default_return

        return wrapper
    return decorator


def validate_data(df, required_cols: list, raise_error: bool = True) -> bool:
    """
    验证数据有效性

    Args:
        df: DataFrame 数据
        required_cols: 必需的列名列表
        raise_error: 验证失败时是否抛出异常

    Returns:
        验证是否通过

    Raises:
        DataValidationError: 验证失败且 raise_error=True
    """
    import pandas as pd

    # 检查是否为 DataFrame
    if not isinstance(df, pd.DataFrame):
        if raise_error:
            raise DataValidationError(f"数据类型错误，期望 DataFrame，得到 {type(df)}")
        return False

    # 检查必需的列
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        if raise_error:
            raise DataValidationError(f"缺少必需的列：{missing_cols}")
        return False

    # 检查空数据
    if df.empty:
        if raise_error:
            raise DataValidationError("数据为空")
        return False

    # 检查 NaN 值
    for col in required_cols:
        if col in df.columns:
            nan_count = df[col].isna().sum()
            if nan_count > 0:
                logger = logging.getLogger(__name__)
                logger.warning(f"列 '{col}' 包含 {nan_count} 个 NaN 值")

    return True


# ==================== 性能监控 ====================

import time
from contextlib import contextmanager


@contextmanager
def timer(description: str = "操作", log_level: int = logging.INFO):
    """
    性能计时代数上下文管理器

    Args:
        description: 操作描述
        log_level: 日志级别

    Example:
        with timer("数据加载"):
            df = load_data()
    """
    start_time = time.time()
    try:
        yield
    finally:
        elapsed = time.time() - start_time
        logger = logging.getLogger(__name__)
        logger.log(log_level, f"{description} 完成，耗时：{elapsed:.3f}秒")


def timing_decorator(func: Callable) -> Callable:
    """
    函数执行时间装饰器

    Args:
        func: 被装饰的函数

    Returns:
        包装后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start_time
        logger = logging.getLogger(func.__module__)
        logger.debug(f"函数 {func.__name__} 执行时间：{elapsed:.3f}秒")
        return result
    return wrapper


# ==================== 快捷函数 ====================

def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    快速获取配置好的 logger

    Args:
        name: logger 名称
        level: 日志级别

    Returns:
        配置好的 Logger
    """
    return setup_logging(name=name, level=level, console_output=True)


def log_function_call(func: Callable) -> Callable:
    """
    记录函数调用日志的装饰器

    Args:
        func: 被装饰的函数

    Returns:
        包装后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        logger.debug(f"调用函数：{func.__name__}")

        # 记录参数（仅简单类型）
        try:
            params = []
            for i, arg in enumerate(args):
                params.append(f"arg{i}={type(arg).__name__}")
            for k, v in kwargs.items():
                params.append(f"{k}={type(v).__name__}")
            if params:
                logger.debug(f"参数：{', '.join(params)}")
        except:
            pass

        result = func(*args, **kwargs)
        logger.debug(f"函数 {func.__name__} 执行完成")
        return result
    return wrapper


# ==================== 初始化默认 logger ====================

# 创建默认 logger
default_logger = setup_logging(
    name='tdx_ai',
    level=logging.INFO,
    console_output=True,
    file_output=False
)

logger = default_logger


# ==================== 主程序（测试） ====================

if __name__ == "__main__":
    # 测试日志系统
    print("测试日志系统...\n")

    # 测试不同级别的日志
    logger.debug("这是一条 DEBUG 日志")
    logger.info("这是一条 INFO 日志")
    logger.warning("这是一条 WARNING 日志")
    logger.error("这是一条 ERROR 日志")

    # 测试异常处理
    print("\n测试异常处理...\n")

    @handle_exceptions(default_return="默认值", log_exception=True)
    def test_func():
        raise ValueError("测试异常")

    result = test_func()
    print(f"异常处理结果：{result}")

    # 测试性能计时
    print("\n测试性能计时...\n")

    with timer("测试操作"):
        time.sleep(0.5)

    print("所有测试完成")
