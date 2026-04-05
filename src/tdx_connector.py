"""
通达信数据连接器
封装通达信 Python API，提供统一的数据访问接口
"""

import sys
import os
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Union
from datetime import datetime
import logging

# 添加通达信插件路径
TDX_PATH = Path("D:/Tdx64")
PYPLUGIN_PATH = TDX_PATH / "PYPlugins" / "sys"

if str(PYPLUGIN_PATH) not in sys.path:
    sys.path.insert(0, str(PYPLUGIN_PATH))

try:
    from tqcenter import tq
    TDX_AVAILABLE = True
except Exception as e:
    print(f"Warning: Cannot import tqcenter: {e}")
    TDX_AVAILABLE = False
    tq = None

logger = logging.getLogger(__name__)


class TdxConnector:
    """通达信数据连接器"""

    def __init__(self, config: dict = None):
        self.config = config or {}
        self.initialized = False
        self._tdx_path = Path(self.config.get("install_path", "D:/Tdx64"))

    def initialize(self) -> bool:
        """初始化连接器"""
        if not TDX_AVAILABLE:
            logger.error("通达信 Python API 不可用")
            return False

        try:
            # 初始化 tq 连接
            init_path = str(self._tdx_path)
            tq.initialize(path=init_path)
            self.initialized = True
            logger.info(f"通达信连接初始化成功：{init_path}")
            return True
        except Exception as e:
            logger.error(f"初始化失败：{e}")
            return False

    def close(self):
        """关闭连接"""
        if tq and self.initialized:
            try:
                tq.close()
                self.initialized = False
                logger.info("通达信连接已关闭")
            except Exception as e:
                logger.error(f"关闭连接失败：{e}")

    def get_market_data(
        self,
        stock_list: List[str],
        period: str = "1d",
        start_time: str = "",
        end_time: str = "",
        count: int = -1,
        dividend_type: str = "none",
        field_list: List[str] = None
    ) -> Dict:
        """
        获取 K 线数据

        Args:
            stock_list: 股票代码列表，如 ["600519.SH", "000001.SZ"]
            period: K 线周期 (1m/5m/15m/30m/1h/1d/1w/1mon)
            start_time: 开始时间 (YYYYMMDD 或 YYYYMMDDHHMMSS)
            end_time: 结束时间
            count: 获取数量 (-1 表示全部)
            dividend_type: 复权类型 (none/front/back)
            field_list: 字段列表 (Open/High/Low/Close/Volume 等)

        Returns:
            字典格式的 K 线数据
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            result = tq.get_market_data(
                field_list=field_list or [],
                stock_list=stock_list,
                period=period,
                start_time=start_time,
                end_time=end_time,
                count=count,
                dividend_type=dividend_type,
                fill_data=True
            )
            logger.info(f"获取 K 线数据成功：{stock_list}, 周期={period}")
            return result
        except Exception as e:
            logger.error(f"获取 K 线数据失败：{e}")
            raise

    def get_market_snapshot(self, stock_code: str, field_list: List[str] = None) -> Dict:
        """
        获取实时行情快照

        Args:
            stock_code: 股票代码
            field_list: 字段列表

        Returns:
            实时行情数据
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            result = tq.get_market_snapshot(
                stock_code=stock_code,
                field_list=field_list or []
            )
            logger.info(f"获取行情快照成功：{stock_code}")
            return result
        except Exception as e:
            logger.error(f"获取行情快照失败：{e}")
            raise

    def get_stock_info(self, stock_code: str, field_list: List[str] = None) -> Dict:
        """
        获取股票基础信息

        Args:
            stock_code: 股票代码
            field_list: 字段列表

        Returns:
            股票信息
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            result = tq.get_stock_info(
                stock_code=stock_code,
                field_list=field_list or []
            )
            logger.info(f"获取股票信息成功：{stock_code}")
            return result
        except Exception as e:
            logger.error(f"获取股票信息失败：{e}")
            raise

    def get_divid_factors(self, stock_code: str, start_time: str = "", end_time: str = "") -> Dict:
        """
        获取分红送配数据

        Args:
            stock_code: 股票代码
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            分红送配数据
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            result = tq.get_divid_factors(
                stock_code=stock_code,
                start_time=start_time,
                end_time=end_time
            )
            logger.info(f"获取分红数据成功：{stock_code}")
            return result
        except Exception as e:
            logger.error(f"获取分红数据失败：{e}")
            raise

    def send_warn(
        self,
        stock_list: List[str],
        price_list: List[float],
        time_list: List[str] = None,
        reason: str = ""
    ) -> Dict:
        """
        发送预警信息

        Args:
            stock_list: 股票代码列表
            price_list: 价格列表
            time_list: 时间列表
            reason: 预警原因

        Returns:
            发送结果
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            count = len(stock_list)
            result = tq.send_warn(
                stock_list=stock_list,
                price_list=[str(p) for p in price_list],
                close_list=[str(p) for p in price_list],
                volum_list=["0"] * count,
                time_list=time_list or [],
                count=count
            )
            logger.info(f"发送预警成功：{stock_list}")
            return result
        except Exception as e:
            logger.error(f"发送预警失败：{e}")
            raise

    def get_block_stocks(self, block_name: str) -> List[str]:
        """
        获取板块成分股

        Args:
            block_name: 板块名称

        Returns:
            成分股代码列表
        """
        # 这个功能需要通过 DLL 调用实现
        # 目前作为占位符
        logger.warning("get_block_stocks 尚未实现")
        return []

    def refresh_cache(self, market: str = "AG") -> Dict:
        """
        刷新行情缓存

        Args:
            market: 市场 (AG/A 股，HK/港股，US/美股，QH/期货)

        Returns:
            刷新结果
        """
        if not self.initialized and not self.initialize():
            raise RuntimeError("连接器未初始化")

        try:
            result = tq.refresh_cache()
            logger.info(f"刷新缓存成功：{market}")
            return result
        except Exception as e:
            logger.error(f"刷新缓存失败：{e}")
            raise


# 单例模式
_connector_instance: Optional[TdxConnector] = None

def get_connector(config: dict = None) -> TdxConnector:
    """获取连接器单例"""
    global _connector_instance
    if _connector_instance is None:
        _connector_instance = TdxConnector(config)
    return _connector_instance
