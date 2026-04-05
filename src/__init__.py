"""
通达信 - LOSter AI 联动服务
"""

from .tdx_connector import TdxConnector, get_connector

__version__ = "1.0.0"
__author__ = "LobsterAI"
__description__ = "TongDaXin - LOSter AI Integration Service"

__all__ = ["TdxConnector", "get_connector"]
