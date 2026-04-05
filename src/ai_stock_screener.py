"""
AI 智能选股模块
基于机器学习和多因子模型的智能选股系统
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import pandas as pd
import numpy as np

from .tdx_connector import TdxConnector
from .stock_screener import StockScreener, StockCondition, IndicatorType, ConditionType
from .block_flow_analyzer import BlockCapitalFlowAnalyzer, BlockType

logger = logging.getLogger(__name__)


class ModelType(Enum):
    """模型类型"""
    MULTI_FACTOR = "multi_factor"  # 多因子模型
    ML_RANKING = "ml_ranking"  # 机器学习排序
    SENTIMENT = "sentiment"  # 情绪分析
    TECHNICAL = "technical"  # 技术分析
    FUNDAMENTAL = "fundamental"  # 基本面分析


class SignalType(Enum):
    """信号类型"""
    STRONG_BUY = "strong_buy"  # 强烈买入
    BUY = "buy"  # 买入
    HOLD = "hold"  # 持有
    SELL = "sell"  # 卖出
    STRONG_SELL = "strong_sell"  # 强烈卖出


@dataclass
class Factor:
    """因子定义"""
    name: str  # 因子名称
    category: str  # 因子类别 (technical/fundamental/sentiment/flow)
    weight: float  # 因子权重
    direction: int  # 因子方向 (1:正向，-1:负向)
    description: str = ""  # 因子描述


@dataclass
class StockScore:
    """股票评分"""
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    total_score: float  # 综合评分 (0-100)
    technical_score: float  # 技术面评分
    fundamental_score: float  # 基本面评分
    flow_score: float  # 资金流评分
    sentiment_score: float  # 情绪评分
    signal: SignalType  # 投资信号
    rank: int = 0  # 排名
    factors: Dict[str, float] = field(default_factory=dict)  # 因子得分明细


@dataclass
class AISelectionResult:
    """AI 选股结果"""
    date: str  # 选股日期
    model_type: ModelType  # 使用的模型
    total_stocks: int  # 选股总数
    avg_score: float  # 平均评分
    top_stocks: List[StockScore]  # 推荐股票列表
    sector_distribution: Dict  # 行业分布
    risk_analysis: Dict  # 风险分析
    strategy_suggestion: str  # 策略建议


class AIFactorModel:
    """AI 多因子模型"""

    def __init__(self):
        """初始化多因子模型"""
        self.factors: List[Factor] = []
        self.factor_weights: Dict[str, float] = {}
        self._init_default_factors()

    def _init_default_factors(self):
        """初始化默认因子"""
        self.factors = [
            # 技术面因子
            Factor("momentum_5d", "technical", 0.15, 1, "5 日动量"),
            Factor("momentum_20d", "technical", 0.10, 1, "20 日动量"),
            Factor("rsi_14d", "technical", 0.08, -1, "RSI 反向因子"),
            Factor("volume_ratio", "technical", 0.07, 1, "成交量比率"),
            Factor("breakout", "technical", 0.10, 1, "突破形态"),

            # 资金流因子
            Factor("main_flow_5d", "flow", 0.15, 1, "5 日主力净流入"),
            Factor("large_order_ratio", "flow", 0.10, 1, "大单比率"),
            Factor("block_strength", "flow", 0.05, 1, "板块强度"),

            # 基本面因子
            Factor("pe_ratio", "fundamental", 0.05, -1, "市盈率反向"),
            Factor("pb_ratio", "fundamental", 0.05, -1, "市净率反向"),
            Factor("roe", "fundamental", 0.05, 1, "净资产收益率"),
            Factor("revenue_growth", "fundamental", 0.05, 1, "营收增长率"),
        ]

        # 设置因子权重
        self.factor_weights = {f.name: f.weight for f in self.factors}

    def add_factor(self, factor: Factor):
        """添加自定义因子"""
        self.factors.append(factor)
        self.factor_weights[factor.name] = factor.weight
        logger.info(f"添加因子：{factor.name}, 权重：{factor.weight}")

    def remove_factor(self, factor_name: str):
        """移除因子"""
        self.factors = [f for f in self.factors if f.name != factor_name]
        if factor_name in self.factor_weights:
            del self.factor_weights[factor_name]

    def set_weight(self, factor_name: str, weight: float):
        """设置因子权重"""
        if factor_name in self.factor_weights:
            self.factor_weights[factor_name] = weight
            for f in self.factors:
                if f.name == factor_name:
                    f.weight = weight
                    break

    def normalize_weights(self):
        """归一化权重"""
        total_weight = sum(self.factor_weights.values())
        if total_weight > 0:
            for name in self.factor_weights:
                self.factor_weights[name] /= total_weight

    def calculate_score(self, factor_values: Dict[str, float]) -> Dict[str, float]:
        """
        计算综合评分

        Args:
            factor_values: 因子值字典

        Returns:
            各项评分
        """
        technical_score = 0
        flow_score = 0
        fundamental_score = 0
        sentiment_score = 50  # 默认中性

        total_technical_weight = 0
        total_flow_weight = 0
        total_fundamental_weight = 0

        for factor in self.factors:
            if factor.name not in factor_values:
                continue

            value = factor_values[factor.name]
            weight = self.factor_weights.get(factor.name, 0)

            # 标准化因子值到 0-100
            normalized_value = self._normalize_factor(factor, value)
            weighted_score = normalized_value * weight * factor.direction

            # 分类汇总
            if factor.category == "technical":
                technical_score += weighted_score
                total_technical_weight += weight
            elif factor.category == "flow":
                flow_score += weighted_score
                total_flow_weight += weight
            elif factor.category == "fundamental":
                fundamental_score += weighted_score
                total_fundamental_weight += weight
            elif factor.category == "sentiment":
                sentiment_score += weighted_score

        # 计算平均分
        if total_technical_weight > 0:
            technical_score /= total_technical_weight
        if total_flow_weight > 0:
            flow_score /= total_flow_weight
        if total_fundamental_weight > 0:
            fundamental_score /= total_fundamental_weight

        # 综合评分
        total_weight = sum(self.factor_weights.values())
        if total_weight > 0:
            total_score = (
                technical_score * sum(w for n, w in self.factor_weights.items()
                                     if any(f.name == n and f.category == "technical" for f in self.factors)) +
                flow_score * sum(w for n, w in self.factor_weights.items()
                                if any(f.name == n and f.category == "flow" for f in self.factors)) +
                fundamental_score * sum(w for n, w in self.factor_weights.items()
                                       if any(f.name == n and f.category == "fundamental" for f in self.factors)) +
                sentiment_score * sum(w for n, w in self.factor_weights.items()
                                     if any(f.name == n and f.category == "sentiment" for f in self.factors))
            ) / total_weight
        else:
            total_score = 50

        return {
            "total": min(max(total_score, 0), 100),
            "technical": min(max(technical_score, 0), 100),
            "fundamental": min(max(fundamental_score, 0), 100),
            "flow": min(max(flow_score, 0), 100),
            "sentiment": min(max(sentiment_score, 0), 100)
        }

    def _normalize_factor(self, factor: Factor, value: float) -> float:
        """标准化因子值到 0-100"""
        if value is None or np.isnan(value):
            return 50

        # 不同因子的标准化方法
        if factor.name in ["pe_ratio", "pb_ratio"]:
            # 估值类因子：越低越好
            if value < 10:
                return 90
            elif value < 20:
                return 70
            elif value < 30:
                return 50
            elif value < 50:
                return 30
            else:
                return 10

        elif factor.name in ["rsi_14d"]:
            # RSI: 越低越好（反向因子）
            return max(0, min(100, 100 - value))

        elif factor.name in ["momentum_5d", "momentum_20d"]:
            # 动量因子
            return max(0, min(100, 50 + value * 10))

        elif factor.name in ["volume_ratio", "main_flow_5d", "roe", "revenue_growth"]:
            # 正向因子
            return max(0, min(100, 50 + value * 20))

        elif factor.name in ["large_order_ratio", "breakout", "block_strength"]:
            # 0-1 范围的因子
            return value * 100

        else:
            # 默认处理
            return 50


class AIStockScreener:
    """AI 智能选股器"""

    def __init__(self, data_provider: TdxConnector = None):
        """
        初始化 AI 选股器

        Args:
            data_provider: 数据提供者
        """
        self.data_provider = data_provider
        self.factor_model = AIFactorModel()
        self.flow_analyzer = BlockCapitalFlowAnalyzer(data_provider)
        self.results: List[StockScore] = []

    def select_stocks(
        self,
        stock_pool: List[str] = None,
        top_n: int = 20,
        min_score: float = 70,
        model_type: ModelType = ModelType.MULTI_FACTOR
    ) -> AISelectionResult:
        """
        AI 智能选股

        Args:
            stock_pool: 股票池
            top_n: 返回前 N 只股票
            min_score: 最低评分要求
            model_type: 模型类型

        Returns:
            AI 选股结果
        """
        logger.info(f"开始 AI 智能选股，股票池：{len(stock_pool) if stock_pool else '全部 A 股'}只股票")

        date = datetime.now().strftime('%Y-%m-%d')

        # 默认股票池
        if not stock_pool:
            stock_pool = self._get_default_stock_pool()

        # 评分所有股票
        scores = []
        for stock_code in stock_pool[:50]:  # 限制数量以提高速度
            try:
                score = self._evaluate_stock(stock_code, model_type)
                if score.total_score >= min_score:
                    scores.append(score)
            except Exception as e:
                logger.error(f"评估股票失败 {stock_code}: {e}")
                continue

        # 排序
        scores.sort(key=lambda x: x.total_score, reverse=True)

        # 设置排名
        for i, score in enumerate(scores):
            score.rank = i + 1

        # 取前 N 只
        top_stocks = scores[:top_n]
        self.results = top_stocks

        # 行业分布
        sector_dist = self._analyze_sector_distribution(top_stocks)

        # 风险分析
        risk_analysis = self._analyze_risk(top_stocks)

        # 策略建议
        strategy = self._generate_strategy(top_stocks, sector_dist, risk_analysis)

        result = AISelectionResult(
            date=date,
            model_type=model_type,
            total_stocks=len(scores),
            avg_score=np.mean([s.total_score for s in scores]) if scores else 0,
            top_stocks=top_stocks,
            sector_distribution=sector_dist,
            risk_analysis=risk_analysis,
            strategy_suggestion=strategy
        )

        logger.info(f"AI 选股完成：推荐 {len(top_stocks)} 只股票，平均评分 {result.avg_score:.1f}")
        return result

    def _get_default_stock_pool(self) -> List[str]:
        """获取默认股票池"""
        # 这里返回一个测试股票池，实际应从通达信获取全部 A 股
        return [
            "600519.SH", "000858.SZ", "002415.SZ", "601318.SH", "600036.SH",
            "600276.SH", "300750.SZ", "000333.SZ", "600588.SH", "002230.SZ",
            "601888.SH", "600900.SH", "601166.SH", "000001.SZ", "600000.SH",
            "000651.SZ", "002594.SZ", "300059.SZ", "600570.SH", "600845.SH",
            "601899.SH", "600111.SH", "300142.SZ", "000977.SZ", "600703.SH",
        ]

    def _evaluate_stock(self, stock_code: str, model_type: ModelType) -> StockScore:
        """评估单只股票"""
        # 获取因子值
        factor_values = self._get_factor_values(stock_code)

        # 计算评分
        scores = self.factor_model.calculate_score(factor_values)

        # 确定信号
        signal = self._determine_signal(scores["total"])

        # 获取股票名称
        stock_name = self._get_stock_name(stock_code)

        score = StockScore(
            stock_code=stock_code,
            stock_name=stock_name,
            total_score=scores["total"],
            technical_score=scores["technical"],
            fundamental_score=scores["fundamental"],
            flow_score=scores["flow"],
            sentiment_score=scores["sentiment"],
            signal=signal,
            factors=factor_values
        )

        return score

    def _get_factor_values(self, stock_code: str) -> Dict[str, float]:
        """获取股票的因子值"""
        # TODO: 从数据提供者获取实际数据
        # 这里返回模拟数据用于演示

        return {
            "momentum_5d": np.random.uniform(-0.1, 0.15),
            "momentum_20d": np.random.uniform(-0.2, 0.2),
            "rsi_14d": np.random.uniform(30, 70),
            "volume_ratio": np.random.uniform(0.5, 3.0),
            "breakout": np.random.choice([0, 1], p=[0.7, 0.3]),
            "main_flow_5d": np.random.uniform(-0.05, 0.08),
            "large_order_ratio": np.random.uniform(0.1, 0.5),
            "block_strength": np.random.uniform(0.3, 0.8),
            "pe_ratio": np.random.uniform(10, 50),
            "pb_ratio": np.random.uniform(1, 5),
            "roe": np.random.uniform(5, 20),
            "revenue_growth": np.random.uniform(-0.1, 0.3)
        }

    def _get_stock_name(self, stock_code: str) -> str:
        """获取股票名称"""
        # TODO: 从数据提供者获取
        return ""

    def _determine_signal(self, score: float) -> SignalType:
        """根据评分确定信号"""
        if score >= 85:
            return SignalType.STRONG_BUY
        elif score >= 75:
            return SignalType.BUY
        elif score >= 60:
            return SignalType.HOLD
        elif score >= 40:
            return SignalType.SELL
        else:
            return SignalType.STRONG_SELL

    def _analyze_sector_distribution(self, stocks: List[StockScore]) -> Dict:
        """分析行业分布"""
        # TODO: 根据股票代码获取行业信息
        return {
            "technology": len([s for s in stocks if "300" in s.stock_code or "688" in s.stock_code]),
            "finance": len([s for s in stocks if "601" in s.stock_code or "000" in s.stock_code]),
            "consumer": len([s for s in stocks if "002" in s.stock_code]),
            "other": len(stocks)
        }

    def _analyze_risk(self, stocks: List[StockScore]) -> Dict:
        """风险分析"""
        if not stocks:
            return {}

        scores = [s.total_score for s in stocks]
        technical_scores = [s.technical_score for s in stocks]
        flow_scores = [s.flow_score for s in stocks]

        return {
            "avg_score": np.mean(scores),
            "score_std": np.std(scores),
            "avg_technical": np.mean(technical_scores),
            "avg_flow": np.mean(flow_scores),
            "high_risk_count": len([s for s in stocks if s.total_score < 60]),
            "concentration": len(stocks) / 20  # 假设 20 只是上限
        }

    def _generate_strategy(
        self,
        stocks: List[StockScore],
        sector_dist: Dict,
        risk_analysis: Dict
    ) -> str:
        """生成策略建议"""
        if not stocks:
            return "未找到符合条件的股票，建议观望"

        strong_buy = len([s for s in stocks if s.signal == SignalType.STRONG_BUY])
        buy = len([s for s in stocks if s.signal == SignalType.BUY])

        if strong_buy >= 5:
            strategy = "强烈推荐：多只股票出现强烈买入信号，建议积极布局"
        elif strong_buy + buy >= 10:
            strategy = "推荐：多数股票呈现买入信号，建议适度加仓"
        elif strong_buy + buy >= 5:
            strategy = "中性偏多：部分股票有买入机会，建议精选个股"
        else:
            strategy = "谨慎：买入信号较少，建议保持观望或轻仓操作"

        # 行业集中度提示
        max_sector = max(sector_dist.values()) if sector_dist else 0
        if max_sector > len(stocks) * 0.5:
            strategy += "，注意行业集中度较高，建议适当分散"

        # 风险提示
        if risk_analysis.get("score_std", 0) > 15:
            strategy += "，股票评分分化较大，注意风险控制"

        return strategy

    def get_stock_detail(self, stock_code: str) -> Optional[StockScore]:
        """获取个股详细评分"""
        for result in self.results:
            if result.stock_code == stock_code:
                return result
        return None

    def export_results(self, format: str = "json") -> Any:
        """导出选股结果"""
        if format == "json":
            return [{
                "rank": s.rank,
                "stock_code": s.stock_code,
                "stock_name": s.stock_name,
                "total_score": s.total_score,
                "technical_score": s.technical_score,
                "fundamental_score": s.fundamental_score,
                "flow_score": s.flow_score,
                "signal": s.signal.value,
                "factors": s.factors
            } for s in self.results]
        elif format == "dataframe":
            data = [{
                "rank": s.rank,
                "stock_code": s.stock_code,
                "stock_name": s.stock_name,
                "total_score": s.total_score,
                "technical_score": s.technical_score,
                "fundamental_score": s.fundamental_score,
                "flow_score": s.flow_score,
                "signal": s.signal.value
            } for s in self.results]
            return pd.DataFrame(data)
        else:
            raise ValueError(f"不支持的格式：{format}")


# ============== 便捷函数 ==============

def ai_select_stocks(
    stock_pool: List[str] = None,
    top_n: int = 20,
    data_provider: TdxConnector = None
) -> AISelectionResult:
    """AI 智能选股快速接口"""
    screener = AIStockScreener(data_provider)
    return screener.select_stocks(stock_pool, top_n)


def get_ai_stock_score(stock_code: str, data_provider: TdxConnector = None) -> Optional[StockScore]:
    """获取个股 AI 评分"""
    screener = AIStockScreener(data_provider)
    result = screener.select_stocks([stock_code], top_n=1, min_score=0)
    return result.top_stocks[0] if result.top_stocks else None
