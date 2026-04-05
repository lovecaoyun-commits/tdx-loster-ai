"""
板块资金流分析模块
分析行业板块和概念板块的资金流向，识别主力资金动向
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import pandas as pd
import numpy as np

from .tdx_connector import TdxConnector
from .redis_cache import RedisCache

logger = logging.getLogger(__name__)


class BlockType(Enum):
    """板块类型"""
    INDUSTRY = "industry"  # 行业板块
    CONCEPT = "concept"  # 概念板块
    REGION = "region"  # 地区板块
    STYLE = "style"  # 风格板块


class FlowType(Enum):
    """资金流向类型"""
    ALL = "all"  # 全部
    MAIN = "main"  # 主力
    SUPER_LARGE = "super_large"  # 超大单
    LARGE = "large"  # 大单
    MEDIUM = "medium"  # 中单
    SMALL = "small"  # 小单


@dataclass
class BlockInfo:
    """板块信息"""
    block_code: str  # 板块代码
    block_name: str  # 板块名称
    block_type: BlockType  # 板块类型
    stock_count: int  # 成分股数量
    change_percent: float  # 涨跌幅
    turnover: float  # 成交额 (亿元)
    leader_stock: str = ""  # 领涨股
    leader_change: float = 0.0  # 领涨股涨幅


@dataclass
class CapitalFlow:
    """资金流向"""
    block_code: str  # 板块代码
    block_name: str  # 板块名称
    date: str  # 日期
    main_inflow: float  # 主力流入 (万元)
    main_outflow: float  # 主力流出 (万元)
    main_net_inflow: float  # 主力净流入 (万元)
    super_large_net: float  # 超大单净流入 (万元)
    large_net: float  # 大单净流入 (万元)
    medium_net: float  # 中单净流入 (万元)
    small_net: float  # 小单净流入 (万元)
    change_percent: float  # 板块涨跌幅
    main_flow_ratio: float = 0.0  # 主力流向比率
    flow_strength: str = ""  # 资金强度


@dataclass
class BlockRanking:
    """板块排名"""
    block_code: str
    block_name: str
    rank_by_flow: int  # 资金净流入排名
    rank_by_change: int  # 涨跌幅排名
    rank_by_turnover: int  # 成交额排名
    flow_score: float  # 资金评分
    strength_score: float  # 强度评分
    composite_score: float  # 综合评分


@dataclass
class FlowAnalysis:
    """资金流分析结果"""
    date: str
    total_main_inflow: float  # 总主力流入
    total_main_outflow: float  # 总主力流出
    total_main_net_inflow: float  # 总主力净流入
    flow_trend: str  # 资金趋势 (inflow/outflow/balance)
    hot_blocks: List[BlockRanking]  # 热门板块
    cold_blocks: List[BlockRanking]  # 冷门板块
    industry_summary: Dict  # 行业资金汇总
    concept_summary: Dict  # 概念资金汇总
    sector_rotation: List[str]  # 板块轮动方向
    main_direction: str  # 主力动向


class BlockCapitalFlowAnalyzer:
    """板块资金流分析器"""

    def __init__(self, data_provider: TdxConnector = None, cache: RedisCache = None):
        """
        初始化分析器

        Args:
            data_provider: 数据提供者
            cache: 缓存服务
        """
        self.data_provider = data_provider
        self.cache = cache
        self.blocks: Dict[str, BlockInfo] = {}
        self.flows: Dict[str, CapitalFlow] = {}
        self.flow_history: List[Dict] = []

    def get_all_blocks(self, block_type: BlockType = None) -> List[BlockInfo]:
        """
        获取所有板块

        Args:
            block_type: 板块类型，为空则获取全部

        Returns:
            板块信息列表
        """
        if not self.data_provider:
            return []

        try:
            # TODO: 使用通达信接口获取板块列表
            # 目前使用模拟数据
            blocks = self._get_mock_blocks(block_type)
            self.blocks = {b.block_code: b for b in blocks}
            return blocks

        except Exception as e:
            logger.error(f"获取板块列表失败：{e}")
            return []

    def _get_mock_blocks(self, block_type: BlockType = None) -> List[BlockInfo]:
        """获取模拟板块数据"""
        mock_data = [
            # 行业板块
            ("881100", "银行", BlockType.INDUSTRY),
            ("881101", "石油", BlockType.INDUSTRY),
            ("881102", "煤炭", BlockType.INDUSTRY),
            ("881103", "化工", BlockType.INDUSTRY),
            ("881104", "钢铁", BlockType.INDUSTRY),
            ("881105", "有色", BlockType.INDUSTRY),
            ("881106", "建材", BlockType.INDUSTRY),
            ("881107", "机械", BlockType.INDUSTRY),
            ("881108", "汽车", BlockType.INDUSTRY),
            ("881109", "家电", BlockType.INDUSTRY),
            ("881110", "食品", BlockType.INDUSTRY),
            ("881111", "医药", BlockType.INDUSTRY),
            ("881112", "消费", BlockType.INDUSTRY),
            ("881113", "电子", BlockType.INDUSTRY),
            ("881114", "通信", BlockType.INDUSTRY),
            ("881115", "计算机", BlockType.INDUSTRY),
            ("881116", "传媒", BlockType.INDUSTRY),
            ("881117", "电力", BlockType.INDUSTRY),
            ("881118", "地产", BlockType.INDUSTRY),
            ("881119", "券商", BlockType.INDUSTRY),
            ("881120", "保险", BlockType.INDUSTRY),
            ("881121", "军工", BlockType.INDUSTRY),
            ("881122", "新能源", BlockType.INDUSTRY),
            ("881123", "半导体", BlockType.INDUSTRY),

            # 概念板块
            ("882000", "人工智能", BlockType.CONCEPT),
            ("882001", "5G 概念", BlockType.CONCEPT),
            ("882002", "芯片概念", BlockType.CONCEPT),
            ("882003", "新能源概念", BlockType.CONCEPT),
            ("882004", "医药生物", BlockType.CONCEPT),
            ("882005", "消费升级", BlockType.CONCEPT),
            ("882006", "数字经济", BlockType.CONCEPT),
            ("882007", "元宇宙", BlockType.CONCEPT),
            ("882008", "机器人", BlockType.CONCEPT),
            ("882009", "专精特新", BlockType.CONCEPT),
        ]

        if block_type:
            mock_data = [d for d in mock_data if d[2] == block_type]

        return [
            BlockInfo(
                block_code=code,
                block_name=name,
                block_type=bt,
                stock_count=np.random.randint(10, 200),
                change_percent=np.random.uniform(-5, 5),
                turnover=np.random.uniform(10, 500),
                leader_stock="",
                leader_change=0.0
            )
            for code, name, bt in mock_data
        ]

    def get_capital_flow(self, block_code: str, date: str = None) -> Optional[CapitalFlow]:
        """
        获取板块资金流向

        Args:
            block_code: 板块代码
            date: 日期，为空则使用今日

        Returns:
            资金流向数据
        """
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')

        try:
            # TODO: 使用通达信接口获取资金流数据
            flow = self._get_mock_flow(block_code, date)
            self.flows[block_code] = flow
            return flow

        except Exception as e:
            logger.error(f"获取资金流数据失败 {block_code}: {e}")
            return None

    def _get_mock_flow(self, block_code: str, date: str) -> CapitalFlow:
        """获取模拟资金流数据"""
        block_name = self.blocks.get(block_code, BlockInfo(block_code, "未知", BlockType.INDUSTRY, 0, 0, 0)).block_name

        # 生成随机资金流数据
        main_inflow = np.random.uniform(10000, 500000)
        main_outflow = np.random.uniform(10000, 500000)
        main_net_inflow = main_inflow - main_outflow

        # 计算各类型资金流
        total_net = main_net_inflow
        super_large_net = total_net * np.random.uniform(0.3, 0.5)
        large_net = total_net * np.random.uniform(0.2, 0.4)
        medium_net = total_net * np.random.uniform(0.1, 0.2)
        small_net = -main_net_inflow  # 散户反向操作

        # 计算流向比率
        flow_ratio = main_net_inflow / (main_inflow + main_outflow) if (main_inflow + main_outflow) > 0 else 0

        # 判断资金强度
        if abs(flow_ratio) > 0.3:
            strength = "极强" if flow_ratio > 0 else "极弱"
        elif abs(flow_ratio) > 0.15:
            strength = "强" if flow_ratio > 0 else "弱"
        elif abs(flow_ratio) > 0.05:
            strength = "中等" if flow_ratio > 0 else "偏弱"
        else:
            strength = "平衡"

        return CapitalFlow(
            block_code=block_code,
            block_name=block_name,
            date=date,
            main_inflow=main_inflow,
            main_outflow=main_outflow,
            main_net_inflow=main_net_inflow,
            super_large_net=super_large_net,
            large_net=large_net,
            medium_net=medium_net,
            small_net=small_net,
            change_percent=np.random.uniform(-5, 5),
            main_flow_ratio=flow_ratio,
            flow_strength=strength
        )

    def analyze_flow(self, date: str = None) -> FlowAnalysis:
        """
        分析资金流向

        Args:
            date: 分析日期

        Returns:
            资金流分析结果
        """
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"开始分析 {date} 的资金流向...")

        # 获取所有板块
        blocks = self.get_all_blocks()
        if not blocks:
            return self._empty_analysis(date)

        # 获取每个板块的资金流
        flows = []
        for block in blocks:
            flow = self.get_capital_flow(block.block_code, date)
            if flow:
                flows.append(flow)

        if not flows:
            return self._empty_analysis(date)

        # 计算总体资金流向
        total_main_inflow = sum(f.main_inflow for f in flows)
        total_main_outflow = sum(f.main_outflow for f in flows)
        total_main_net_inflow = total_main_inflow - total_main_outflow

        # 判断资金趋势
        if total_main_net_inflow > 100000:
            flow_trend = "inflow"
            main_direction = "主力大幅净流入"
        elif total_main_net_inflow > 0:
            flow_trend = "inflow"
            main_direction = "主力小幅净流入"
        elif total_main_net_inflow < -100000:
            flow_trend = "outflow"
            main_direction = "主力大幅净流出"
        else:
            flow_trend = "balance"
            main_direction = "主力小幅净流出"

        # 计算板块排名
        rankings = self._calculate_rankings(flows)

        # 热门和冷门板块
        hot_blocks = sorted(rankings, key=lambda x: x.composite_score, reverse=True)[:10]
        cold_blocks = sorted(rankings, key=lambda x: x.composite_score)[:10]

        # 行业和概念汇总
        industry_flows = [f for f in flows if self.blocks.get(f.block_code, BlockInfo("", "", BlockType.INDUSTRY, 0, 0, 0)).block_type == BlockType.INDUSTRY]
        concept_flows = [f for f in flows if self.blocks.get(f.block_code, BlockInfo("", "", BlockType.CONCEPT, 0, 0, 0)).block_type == BlockType.CONCEPT]

        industry_summary = self._summarize_sector(industry_flows)
        concept_summary = self._summarize_sector(concept_flows)

        # 板块轮动方向
        sector_rotation = self._analyze_rotation(hot_blocks)

        # 创建分析结果
        analysis = FlowAnalysis(
            date=date,
            total_main_inflow=total_main_inflow,
            total_main_outflow=total_main_outflow,
            total_main_net_inflow=total_main_net_inflow,
            flow_trend=flow_trend,
            hot_blocks=hot_blocks,
            cold_blocks=cold_blocks,
            industry_summary=industry_summary,
            concept_summary=concept_summary,
            sector_rotation=sector_rotation,
            main_direction=main_direction
        )

        logger.info(f"资金流分析完成：{main_direction}, 热门板块：{hot_blocks[0].block_name if hot_blocks else 'N/A'}")
        return analysis

    def _calculate_rankings(self, flows: List[CapitalFlow]) -> List[BlockRanking]:
        """计算板块排名"""
        df = pd.DataFrame([{
            'block_code': f.block_code,
            'block_name': f.block_name,
            'main_net_inflow': f.main_net_inflow,
            'change_percent': f.change_percent,
            'turnover': f.main_inflow + f.main_outflow,
            'flow_ratio': f.main_flow_ratio,
            'flow_strength': f.flow_strength
        } for f in flows])

        # 计算排名
        df['rank_by_flow'] = df['main_net_inflow'].rank(ascending=False, method='min').astype(int)
        df['rank_by_change'] = df['change_percent'].rank(ascending=False, method='min').astype(int)
        df['rank_by_turnover'] = df['turnover'].rank(ascending=False, method='min').astype(int)

        # 计算评分
        df['flow_score'] = (1 - df['rank_by_flow'] / len(df)) * 100
        df['strength_score'] = df['flow_ratio'].apply(lambda x: max(0, min(100, x * 200 + 50)))
        df['composite_score'] = df['flow_score'] * 0.6 + df['strength_score'] * 0.4

        rankings = [BlockRanking(
            block_code=row['block_code'],
            block_name=row['block_name'],
            rank_by_flow=int(row['rank_by_flow']),
            rank_by_change=int(row['rank_by_change']),
            rank_by_turnover=int(row['rank_by_turnover']),
            flow_score=row['flow_score'],
            strength_score=row['strength_score'],
            composite_score=row['composite_score']
        ) for _, row in df.iterrows()]

        return rankings

    def _summarize_sector(self, flows: List[CapitalFlow]) -> Dict:
        """汇总板块数据"""
        if not flows:
            return {"total_net_inflow": 0, "avg_change": 0, "top_blocks": []}

        total_net_inflow = sum(f.main_net_inflow for f in flows)
        avg_change = np.mean([f.change_percent for f in flows])

        # 按净流入排序
        sorted_flows = sorted(flows, key=lambda x: x.main_net_inflow, reverse=True)
        top_blocks = [{
            "name": f.block_name,
            "net_inflow": f.main_net_inflow,
            "change": f.change_percent,
            "strength": f.flow_strength
        } for f in sorted_flows[:5]]

        return {
            "total_net_inflow": total_net_inflow,
            "avg_change": avg_change,
            "inflow_blocks": len([f for f in flows if f.main_net_inflow > 0]),
            "outflow_blocks": len([f for f in flows if f.main_net_inflow < 0]),
            "top_blocks": top_blocks
        }

    def _analyze_rotation(self, hot_blocks: List[BlockRanking]) -> List[str]:
        """分析板块轮动方向"""
        if not hot_blocks:
            return []

        # 获取热门板块的行业分布
        rotation = []
        for block in hot_blocks[:5]:
            block_info = self.blocks.get(block.block_code)
            if block_info:
                rotation.append(f"{block_info.block_type.value}: {block.block_name}")

        return rotation

    def _empty_analysis(self, date: str) -> FlowAnalysis:
        """创建空分析结果"""
        return FlowAnalysis(
            date=date,
            total_main_inflow=0,
            total_main_outflow=0,
            total_main_net_inflow=0,
            flow_trend="unknown",
            hot_blocks=[],
            cold_blocks=[],
            industry_summary={},
            concept_summary={},
            sector_rotation=[],
            main_direction="数据不足"
        )

    def get_real_time_flow(self, block_code: str) -> Optional[CapitalFlow]:
        """获取实时资金流向"""
        if self.cache and self.cache.connected:
            cache_key = f"flow:{block_code}"
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"从缓存获取 {block_code} 资金流")
                return cached

        flow = self.get_capital_flow(block_code)
        if flow and self.cache:
            self.cache.set(cache_key, flow, expire=60)  # 60 秒缓存

        return flow

    def get_continuous_flow(self, block_code: str, days: int = 5) -> List[CapitalFlow]:
        """获取连续多日资金流向"""
        flows = []
        today = datetime.now()

        for i in range(days):
            date = (today - timedelta(days=i)).strftime('%Y-%m-%d')
            flow = self.get_capital_flow(block_code, date)
            if flow:
                flows.append(flow)

        return flows

    def analyze_industry_flow(self) -> Dict:
        """分析行业资金流向"""
        return self._analyze_by_type(BlockType.INDUSTRY)

    def analyze_concept_flow(self) -> Dict:
        """分析概念资金流向"""
        return self._analyze_by_type(BlockType.CONCEPT)

    def _analyze_by_type(self, block_type: BlockType) -> Dict:
        """按类型分析资金流"""
        blocks = self.get_all_blocks(block_type)
        flows = []

        for block in blocks:
            flow = self.get_capital_flow(block.block_code)
            if flow:
                flows.append(flow)

        if not flows:
            return {"total_net_inflow": 0, "blocks": []}

        # 按净流入排序
        sorted_flows = sorted(flows, key=lambda x: x.main_net_inflow, reverse=True)

        return {
            "total_net_inflow": sum(f.main_net_inflow for f in flows),
            "inflow_count": len([f for f in flows if f.main_net_inflow > 0]),
            "outflow_count": len([f for f in flows if f.main_net_inflow < 0]),
            "blocks": [{
                "name": f.block_name,
                "net_inflow": f.main_net_inflow,
                "change": f.change_percent,
                "strength": f.flow_strength,
                "flow_ratio": f.main_flow_ratio
            } for f in sorted_flows]
        }


# ============== 便捷函数 ==============

def quick_flow_analysis(date: str = None, data_provider: TdxConnector = None) -> FlowAnalysis:
    """快速资金流分析"""
    analyzer = BlockCapitalFlowAnalyzer(data_provider)
    return analyzer.analyze_flow(date)


def get_hot_blocks(top_n: int = 10, data_provider: TdxConnector = None) -> List[BlockRanking]:
    """获取热门板块"""
    analyzer = BlockCapitalFlowAnalyzer(data_provider)
    analysis = analyzer.analyze_flow()
    return analysis.hot_blocks[:top_n]


def get_industry_ranking(data_provider: TdxConnector = None) -> List[Dict]:
    """获取行业资金排名"""
    analyzer = BlockCapitalFlowAnalyzer(data_provider)
    result = analyzer.analyze_industry_flow()
    return result.get("blocks", [])


def get_concept_ranking(data_provider: TdxConnector = None) -> List[Dict]:
    """获取概念资金排名"""
    analyzer = BlockCapitalFlowAnalyzer(data_provider)
    result = analyzer.analyze_concept_flow()
    return result.get("blocks", [])
