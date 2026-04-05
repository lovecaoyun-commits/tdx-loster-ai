"""
通达信数据接入层
支持从通达信导出文件、CSV、Excel 等格式读取股票数据
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class StockInfo:
    """股票信息"""
    code: str
    name: str
    market: str  # 'SH' 上海，'SZ' 深圳


class TdxDataAccess:
    """
    通达信数据接入器
    支持多种数据源格式
    """

    # 通达信数据文件默认路径
    DEFAULT_TDX_PATHS = [
        r"C:\tdx\vipdoc",
        r"D:\tdx\vipdoc",
        r"C:\Program Files\通达信\vipdoc",
    ]

    def __init__(self, data_path: Optional[str] = None):
        """
        初始化数据接入器

        Args:
            data_path: 通达信数据目录路径，如不指定则尝试默认路径
        """
        self.data_path = data_path
        self._cache = {}

    # ==================== 数据读取方法 ====================

    def read_from_csv(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        从 CSV 文件读取股票数据

        Args:
            file_path: CSV 文件路径
            kwargs: 传递给 pd.read_csv 的额外参数

        Returns:
            DataFrame with columns: date, open, high, low, close, volume

        CSV 格式要求（列名）:
        - 日期列：'date', 'time', 'datetime' 等
        - 价格列：'open', 'high', 'low', 'close' 或中文 '开盘', '最高', '最低', '收盘'
        - 成交量列：'volume', 'vol', '成交量'
        """
        try:
            logger.info(f"正在读取 CSV 文件：{file_path}")

            # 尝试不同的编码
            encodings = ['utf-8', 'gbk', 'gb2312']
            df = None

            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, **kwargs)
                    logger.info(f"使用 {encoding} 编码成功读取文件")
                    break
                except UnicodeDecodeError:
                    continue

            if df is None:
                raise ValueError("无法识别文件编码，请手动指定 encoding 参数")

            return self._normalize_columns(df)

        except Exception as e:
            logger.error(f"读取 CSV 文件失败：{e}")
            raise

    def read_from_excel(self, file_path: str, sheet_name: Optional[Union[int, str]] = 0,
                        **kwargs) -> pd.DataFrame:
        """
        从 Excel 文件读取股票数据

        Args:
            file_path: Excel 文件路径 (.xlsx/.xls)
            sheet_name: 工作表名称或索引
            kwargs: 传递给 pd.read_excel 的额外参数

        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        try:
            logger.info(f"正在读取 Excel 文件：{file_path}, 工作表：{sheet_name}")

            df = pd.read_excel(file_path, sheet_name=sheet_name, **kwargs)
            return self._normalize_columns(df)

        except Exception as e:
            logger.error(f"读取 Excel 文件失败：{e}")
            raise

    def read_from_tdx_export(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        从通达信导出文件读取数据

        通达信导出格式（制表符分隔）:
        日期时间 开盘价 最高价 最低价 收盘价 成交量 成交额

        Args:
            file_path: 通达信导出文件路径
            kwargs: 传递给 pd.read_csv 的额外参数

        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        try:
            logger.info(f"正在读取通达信导出文件：{file_path}")

            # 通达信导出文件通常是制表符分隔，GBK 编码
            df = pd.read_csv(
                file_path,
                sep='\t',
                encoding='gbk',
                skiprows=1,  # 跳过标题行
                **kwargs
            )

            return self._normalize_columns(df)

        except Exception as e:
            logger.error(f"读取通达信导出文件失败：{e}")
            raise

    def read_from_tdx_bin(self, stock_code: str,
                          data_type: str = 'day',
                          path: Optional[str] = None) -> pd.DataFrame:
        """
        从通达信二进制数据文件读取（高级功能）

        Args:
            stock_code: 股票代码，如 '600000'
            data_type: 数据类型 'day' (日线), 'week' (周线), 'month' (月线), '1min' (1 分钟) 等
            path: 通达信数据目录路径

        Returns:
            DataFrame with OHLCV data

        Note:
            通达信二进制文件格式较为复杂，此方法提供基础支持
            完整支持需要使用专门的解析库如 pytdx
        """
        logger.warning("通达信二进制文件读取需要 pytdx 库支持")
        logger.info("建议使用通达信软件导出数据为 CSV 格式后再读取")

        # 尝试使用 pytdx（如果已安装）
        try:
            from pytdx.hq import TdxHq_API
            logger.info("使用 pytdx 读取通达信数据")

            api = TdxHq_API()
            # 连接通达信服务器（示例服务器，实际使用需要配置）
            if api.connect('119.147.212.81', 7709):
                # 获取数据
                data = api.get_security_bars(
                    9,  # 类别：9=日线
                    0 if stock_code.startswith('6') else 1,  # 市场：0=上海，1=深圳
                    stock_code,
                    0,  # 起始位置
                    800  # 获取数量
                )
                api.disconnect()

                if data is not None:
                    df = pd.DataFrame(data)
                    df['date'] = pd.to_datetime(df['datetime'])
                    df = df.set_index('date')
                    df = df[['open', 'high', 'low', 'close', 'vol']]
                    df.columns = ['open', 'high', 'low', 'close', 'volume']
                    return df

        except ImportError:
            logger.warning("pytdx 库未安装，无法读取二进制数据")
        except Exception as e:
            logger.error(f"使用 pytdx 读取失败：{e}")

        raise ValueError("无法读取通达信二进制数据，请导出为 CSV 格式")

    # ==================== 数据列标准化 ====================

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化 DataFrame 列名

        支持的列名映射:
        - 日期：date, time, datetime, 日期，时间
        - 开盘：open, open_price, 开盘，开盘价
        - 最高：high, high_price, 最高，最高价
        - 最低：low, low_price, 最低，最低价
        - 收盘：close, close_price, 收盘，收盘价
        - 成交量：volume, vol, 成交量，成交数量
        """
        # 列名映射表
        column_mapping = {
            # 日期列
            'date': 'date',
            'time': 'date',
            'datetime': 'date',
            '日期': 'date',
            '时间': 'date',
            '交易日': 'date',

            # 开盘价
            'open': 'open',
            'open_price': 'open',
            '开盘': 'open',
            '开盘价': 'open',

            # 最高价
            'high': 'high',
            'high_price': 'high',
            '最高': 'high',
            '最高价': 'high',
            'High': 'high',

            # 最低价
            'low': 'low',
            'low_price': 'low',
            '最低': 'low',
            '最低价': 'low',
            'Low': 'low',

            # 收盘价
            'close': 'close',
            'close_price': 'close',
            '收盘': 'close',
            '收盘价': 'close',
            'Close': 'close',

            # 成交量
            'volume': 'volume',
            'vol': 'volume',
            '成交量': 'volume',
            '成交数量': 'volume',
            'Volume': 'volume',

            # 成交额（可选）
            'amount': 'amount',
            '成交额': 'amount',
            '成交金额': 'amount',
        }

        # 重命名列
        rename_dict = {}
        for col in df.columns:
            col_lower = str(col).lower().strip()
            if col_lower in column_mapping:
                rename_dict[col] = column_mapping[col_lower]

        df = df.rename(columns=rename_dict)

        # 验证必需的列
        required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]

        if missing_cols:
            logger.warning(f"缺少必需的列：{missing_cols}")
            logger.info(f"当前列名：{df.columns.tolist()}")

        # 转换日期列
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')

        # 转换数值列为 float 类型
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # 按索引排序
        df = df.sort_index()

        logger.info(f"数据列标准化完成，共 {len(df)} 行")
        return df

    # ==================== 数据获取工具方法 ====================

    def get_stock_data(self, stock_code: str,
                       start_date: Optional[str] = None,
                       end_date: Optional[str] = None,
                       data_source: str = 'auto',
                       **kwargs) -> pd.DataFrame:
        """
        获取股票数据

        Args:
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            data_source: 数据源类型 'csv', 'excel', 'tdx', 'auto'
            **kwargs: 传递给具体读取方法的参数

        Returns:
            DataFrame with OHLCV data
        """
        cache_key = f"{stock_code}_{start_date}_{end_date}_{data_source}"

        # 检查缓存
        if cache_key in self._cache:
            logger.info(f"使用缓存数据：{cache_key}")
            return self._cache[cache_key].copy()

        # 自动选择数据源
        if data_source == 'auto':
            data_source = self._detect_data_source(stock_code)

        # 读取数据
        if data_source == 'csv':
            file_path = kwargs.get('file_path', self._get_default_file_path(stock_code, 'csv'))
            df = self.read_from_csv(file_path)
        elif data_source == 'excel':
            file_path = kwargs.get('file_path', self._get_default_file_path(stock_code, 'excel'))
            df = self.read_from_excel(file_path)
        elif data_source == 'tdx':
            df = self.read_from_tdx_bin(stock_code, **kwargs)
        else:
            raise ValueError(f"不支持的数据源类型：{data_source}")

        # 日期范围过滤
        if start_date:
            df = df[df.index >= pd.to_datetime(start_date)]
        if end_date:
            df = df[df.index <= pd.to_datetime(end_date)]

        # 缓存结果
        self._cache[cache_key] = df

        logger.info(f"成功获取 {stock_code} 数据，共 {len(df)} 行")
        return df.copy()

    def _detect_data_source(self, stock_code: str) -> str:
        """自动检测数据源"""
        # 检查 CSV 文件
        csv_path = self._get_default_file_path(stock_code, 'csv')
        if os.path.exists(csv_path):
            return 'csv'

        # 检查 Excel 文件
        excel_path = self._get_default_file_path(stock_code, 'excel')
        if os.path.exists(excel_path):
            return 'excel'

        # 默认使用通达信
        return 'tdx'

    def _get_default_file_path(self, stock_code: str, file_type: str) -> str:
        """获取默认文件路径"""
        base_dir = Path.cwd() / 'data'

        if file_type == 'csv':
            return str(base_dir / f"{stock_code}.csv")
        elif file_type == 'excel':
            return str(base_dir / f"{stock_code}.xlsx")
        else:
            return str(base_dir / stock_code)

    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()
        logger.info("数据缓存已清除")


# ==================== 便捷函数 ====================

def load_stock_data(file_path: str, **kwargs) -> pd.DataFrame:
    """
    便捷函数：加载股票数据

    Args:
        file_path: 数据文件路径（CSV/Excel/通达信导出）
        **kwargs: 传递给读取方法的参数

    Returns:
        DataFrame with OHLCV data
    """
    accessor = TdxDataAccess()
    file_ext = Path(file_path).suffix.lower()

    if file_ext in ['.csv', '.txt']:
        return accessor.read_from_csv(file_path, **kwargs)
    elif file_ext in ['.xlsx', '.xls']:
        return accessor.read_from_excel(file_path, **kwargs)
    else:
        return accessor.read_from_tdx_export(file_path, **kwargs)


def get_sample_data() -> pd.DataFrame:
    """
    获取示例数据（用于测试）

    Returns:
        示例 DataFrame
    """
    # 生成模拟数据
    dates = pd.date_range('2024-01-01', periods=250, freq='B')
    np.random.seed(42)

    # 随机游走生成价格
    close = 100 * np.cumprod(1 + np.random.randn(250) * 0.02)
    open_ = close * (1 + np.random.randn(250) * 0.01)
    high = np.maximum(open_, close) * (1 + np.abs(np.random.randn(250)) * 0.01)
    low = np.minimum(open_, close) * (1 - np.abs(np.random.randn(250)) * 0.01)
    volume = np.random.randint(1000000, 10000000, 250)

    df = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }, index=dates)

    df.index.name = 'date'
    return df


# ==================== 主程序（测试用） ====================

if __name__ == "__main__":
    # 测试数据加载
    logging.basicConfig(level=logging.INFO)

    print("测试：加载示例数据")
    sample_df = get_sample_data()
    print(f"\n示例数据形状：{sample_df.shape}")
    print(sample_df.head())

    print("\n测试：从文件加载")
    accessor = TdxDataAccess()

    # 检查示例文件
    test_files = [
        'data/600000.csv',
        'data/000001.csv',
        'stock_data.csv'
    ]

    for test_file in test_files:
        if os.path.exists(test_file):
            print(f"\n找到文件：{test_file}")
            try:
                df = accessor.read_from_csv(test_file)
                print(f"数据形状：{df.shape}")
                print(df.head())
                break
            except Exception as e:
                print(f"读取失败：{e}")
    else:
        print("\n未找到测试文件，使用示例数据")
