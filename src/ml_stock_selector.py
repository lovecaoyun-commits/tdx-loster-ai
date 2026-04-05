"""
机器学习智能选股模块
支持多因子模型和 ML 模型（LightGBM/XGBoost）进行股票筛选和排序
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from enum import Enum

logger = logging.getLogger(__name__)


class FactorCategory(Enum):
    """因子类别"""
    TECHNICAL = "technical"  # 技术面
    FUNDAMENTAL = "fundamental"  # 基本面
    MONEY_FLOW = "money_flow"  # 资金流
    SENTIMENT = "sentiment"  # 情绪面


@dataclass
class FactorConfig:
    """因子配置"""
    name: str  # 因子名称
    category: FactorCategory  # 因子类别
    description: str  # 因子描述
    unit: str = ""  # 单位
    min_value: Optional[float] = None  # 最小值（用于标准化）
    max_value: Optional[float] = None  # 最大值


@dataclass
class FactorValue:
    """因子值"""
    stock_code: str  # 股票代码
    factor_name: str  # 因子名称
    value: float  # 因子值
    rank: int = 0  # 排名
    normalized_value: float = 0.0  # 标准化后的值（0-1）
    z_score: float = 0.0  # Z-score 标准化值


@dataclass
class StockScore:
    """股票评分"""
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    total_score: float  # 总分（0-100）
    technical_score: float = 0.0  # 技术面得分
    fundamental_score: float = 0.0  # 基本面得分
    money_flow_score: float = 0.0  # 资金流得分
    sentiment_score: float = 0.0  # 情绪面得分
    factor_values: Dict[str, float] = field(default_factory=dict)  # 各因子值
    rank: int = 0  # 排名
    buy_signal: bool = False  # 买入信号


class FactorCalculator:
    """因子计算器"""

    @staticmethod
    def ma_trend(close: pd.Series, period: int = 20) -> float:
        """
        均线趋势因子
        计算当前价格相对于 N 日均线的偏离程度
        """
        ma = close.rolling(window=period).mean().iloc[-1]
        current_price = close.iloc[-1]
        return (current_price - ma) / ma

    @staticmethod
    def momentum(close: pd.Series, period: int = 20) -> float:
        """
        动量因子
        计算 N 日收益率
        """
        return close.pct_change(periods=period).iloc[-1]

    @staticmethod
    def volatility(close: pd.Series, period: int = 20) -> float:
        """
        波动率因子
        计算 N 日收益率的标准差
        """
        returns = close.pct_change()
        return returns.rolling(window=period).std().iloc[-1]

    @staticmethod
    def rs_momentum(close: pd.Series, benchmark_close: pd.Series = None, period: int = 20) -> float:
        """
        相对强度因子
        计算相对于基准或自身的相对强度
        """
        if benchmark_close is not None:
            # 相对于基准的相对强度
            stock_return = close.pct_change(periods=period).iloc[-1]
            benchmark_return = benchmark_close.pct_change(periods=period).iloc[-1]
            return stock_return - benchmark_return
        else:
            # 使用价格相对强度（当前价/N 日最低价）
            lowest = close.rolling(window=period).min()
            return (close / lowest).iloc[-1] - 1

    @staticmethod
    def volume_ratio(volume: pd.Series, period: int = 20) -> float:
        """
        量比因子
        当前成交量相对于 N 日平均成交量的倍数
        """
        avg_volume = volume.rolling(window=period).mean().iloc[-2]  # 使用昨天的均量
        current_volume = volume.iloc[-1]
        return current_volume / avg_volume if avg_volume > 0 else 1.0

    @staticmethod
    def money_flow_inout(close: pd.Series, high: pd.Series, low: pd.Series,
                         volume: pd.Series, amount: pd.Series) -> float:
        """
        资金流向因子
        基于典型价格和成交量计算资金净流入比例
        """
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume

        # 计算流入和流出
        inflow = []
        outflow = []
        for i in range(1, len(typical_price)):
            if typical_price.iloc[i] > typical_price.iloc[i-1]:
                inflow.append(money_flow.iloc[i])
                outflow.append(0)
            else:
                inflow.append(0)
                outflow.append(money_flow.iloc[i])

        inflow = pd.Series(inflow, index=close.index[1:])
        outflow = pd.Series(outflow, index=close.index[1:])

        # 计算净流入比例（最近 5 日）
        net_inflow = inflow.rolling(window=5).sum() - outflow.rolling(window=5).sum()
        total_flow = inflow.rolling(window=5).sum() + outflow.rolling(window=5).sum()

        return (net_inflow / total_flow).iloc[-1] if total_flow.iloc[-1] > 0 else 0.0

    @staticmethod
    def turnover_rate(volume: pd.Series, total_shares: float) -> pd.Series:
        """
        换手率因子
        """
        return volume / total_shares * 100

    @staticmethod
    def obv_momentum(close: pd.Series, volume: pd.Series, period: int = 10) -> float:
        """
        OBV 动量因子
        计算 OBV 的 N 日变化率
        """
        direction = np.sign(close.diff())
        obv = (volume * direction).cumsum()
        return obv.pct_change(periods=period).iloc[-1]

    @staticmethod
    def price_to_earnings(pe: float) -> float:
        """市盈率因子（静态）"""
        return pe

    @staticmethod
    def price_to_book(pb: float) -> float:
        """市净率因子（静态）"""
        return pb

    @staticmethod
    def roe(roe: float) -> float:
        """ROE 因子（静态）"""
        return roe

    @staticmethod
    def revenue_growth(revenue_current: float, revenue_prev: float) -> float:
        """营收增长率因子"""
        return (revenue_current - revenue_prev) / revenue_prev if revenue_prev > 0 else 0.0

    @staticmethod
    def net_profit_growth(net_profit_current: float, net_profit_prev: float) -> float:
        """净利润增长率因子"""
        return (net_profit_current - net_profit_prev) / net_profit_prev if net_profit_prev > 0 else 0.0


class MLStockSelector:
    """机器学习选股器"""

    # 预定义因子库
    FACTOR_LIBRARY = {
        # 技术面因子
        "ma_trend_5": FactorConfig("ma_trend_5", FactorCategory.TECHNICAL, "5 日均线偏离度", "%"),
        "ma_trend_20": FactorConfig("ma_trend_20", FactorCategory.TECHNICAL, "20 日均线偏离度", "%"),
        "ma_trend_60": FactorConfig("ma_trend_60", FactorCategory.TECHNICAL, "60 日均线偏离度", "%"),
        "momentum_5": FactorConfig("momentum_5", FactorCategory.TECHNICAL, "5 日动量", "%"),
        "momentum_20": FactorConfig("momentum_20", FactorCategory.TECHNICAL, "20 日动量", "%"),
        "volatility_20": FactorConfig("volatility_20", FactorCategory.TECHNICAL, "20 日波动率", "%"),
        "rs_momentum": FactorConfig("rs_momentum", FactorCategory.TECHNICAL, "相对强度", ""),

        # 资金流因子
        "volume_ratio": FactorConfig("volume_ratio", FactorCategory.MONEY_FLOW, "量比", ""),
        "money_flow_inout": FactorConfig("money_flow_inout", FactorCategory.MONEY_FLOW, "资金净流入比例", "%"),
        "obv_momentum": FactorConfig("obv_momentum", FactorCategory.MONEY_FLOW, "OBV 动量", "%"),
        "turnover_rate": FactorConfig("turnover_rate", FactorCategory.MONEY_FLOW, "换手率", "%"),

        # 基本面因子
        "pe_ttm": FactorConfig("pe_ttm", FactorCategory.FUNDAMENTAL, "市盈率 (TTM)", ""),
        "pb": FactorConfig("pb", FactorCategory.FUNDAMENTAL, "市净率", ""),
        "roe": FactorConfig("roe", FactorCategory.FUNDAMENTAL, "净资产收益率", "%"),
        "revenue_growth": FactorConfig("revenue_growth", FactorCategory.FUNDAMENTAL, "营收增长率", "%"),
        "net_profit_growth": FactorConfig("net_profit_growth", FactorCategory.FUNDAMENTAL, "净利润增长率", "%"),
    }

    # 因子权重配置（默认）
    DEFAULT_WEIGHTS = {
        # 技术面（40%）
        "ma_trend_5": 0.05,
        "ma_trend_20": 0.10,
        "momentum_20": 0.15,
        "volatility_20": -0.05,  # 负权重，低波动更好
        "rs_momentum": 0.15,

        # 资金流（30%）
        "volume_ratio": 0.10,
        "money_flow_inout": 0.15,
        "obv_momentum": 0.05,

        # 基本面（30%）
        "pe_ttm": -0.05,  # 负权重，低 PE 更好
        "roe": 0.15,
        "net_profit_growth": 0.20,
    }

    def __init__(self, data_provider=None):
        """
        初始化选股器

        Args:
            data_provider: 数据提供者（TdxConnector 等）
        """
        self.data_provider = data_provider
        self.factor_weights = self.DEFAULT_WEIGHTS.copy()
        self.selected_factors = list(self.DEFAULT_WEIGHTS.keys())
        self.ml_model = None
        self.ml_model_type = None  # 'lightgbm' or 'xgboost'

    def set_weights(self, weights: Dict[str, float]):
        """
        设置因子权重

        Args:
            weights: 因子权重的字典
        """
        self.factor_weights = weights
        self.selected_factors = list(weights.keys())
        logger.info(f"因子权重已更新：{len(weights)}个因子")

    def calculate_factors(self, stock_data: Dict[str, pd.DataFrame],
                          benchmark_data: Optional[pd.DataFrame] = None) -> Dict[str, Dict[str, float]]:
        """
        计算股票池的因子值

        Args:
            stock_data: 股票数据字典 {股票代码：OHLCV 数据}
            benchmark_data: 基准数据（可选）

        Returns:
            因子值字典 {股票代码：{因子名：因子值}}
        """
        factors_dict = {}

        for stock_code, df in stock_data.items():
            try:
                factors = {}

                # 确保有足够的数据
                if len(df) < 60:
                    logger.debug(f"股票 {stock_code} 数据不足 60 条，跳过")
                    continue

                # 技术面因子
                factors["ma_trend_5"] = FactorCalculator.ma_trend(df['close'], 5)
                factors["ma_trend_20"] = FactorCalculator.ma_trend(df['close'], 20)
                factors["ma_trend_60"] = FactorCalculator.ma_trend(df['close'], 60)
                factors["momentum_5"] = FactorCalculator.momentum(df['close'], 5)
                factors["momentum_20"] = FactorCalculator.momentum(df['close'], 20)
                factors["volatility_20"] = FactorCalculator.volatility(df['close'], 20)
                factors["rs_momentum"] = FactorCalculator.rs_momentum(
                    df['close'],
                    benchmark_data['close'] if benchmark_data is not None else None
                )

                # 资金流因子
                factors["volume_ratio"] = FactorCalculator.volume_ratio(df['volume'], 20)
                factors["money_flow_inout"] = FactorCalculator.money_flow_inout(
                    df['close'], df['high'], df['low'], df['volume'], df['amount']
                )
                factors["obv_momentum"] = FactorCalculator.obv_momentum(df['close'], df['volume'], 10)

                # 换手率（假设总股本，实际应从基本面数据获取）
                if 'total_shares' in df.columns:
                    factors["turnover_rate"] = FactorCalculator.turnover_rate(
                        df['volume'], df['total_shares'].iloc[-1]
                    ).iloc[-1]

                # 基本面因子（如果数据可用）
                if 'pe_ttm' in df.columns:
                    factors["pe_ttm"] = df['pe_ttm'].iloc[-1]
                if 'pb' in df.columns:
                    factors["pb"] = df['pb'].iloc[-1]
                if 'roe' in df.columns:
                    factors["roe"] = df['roe'].iloc[-1]

                factors_dict[stock_code] = factors

            except Exception as e:
                logger.error(f"计算股票 {stock_code} 因子值失败：{e}")
                continue

        logger.info(f"已完成 {len(factors_dict)} 只股票的因子计算")
        return factors_dict

    def normalize_factors(self, factors_dict: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
        """
        标准化因子值（Z-score 标准化）

        Args:
            factors_dict: 因子值字典

        Returns:
            标准化后的因子值字典
        """
        # 转换为 DataFrame 方便计算
        factor_df = pd.DataFrame(factors_dict).T

        normalized_df = factor_df.copy()

        for factor in factor_df.columns:
            mean = factor_df[factor].mean()
            std = factor_df[factor].std()
            if std > 0:
                # Z-score 标准化
                normalized_df[factor] = (factor_df[factor] - mean) / std
            else:
                normalized_df[factor] = 0.0

        return normalized_df.to_dict(orient='index')

    def rank_minmax_normalize(self, factors_dict: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
        """
        排名归一化（Min-Max 标准化到 0-1）

        Args:
            factors_dict: 因子值字典

        Returns:
            归一化后的因子值字典
        """
        factor_df = pd.DataFrame(factors_dict).T
        normalized_df = factor_df.copy()

        for factor in factor_df.columns:
            min_val = factor_df[factor].min()
            max_val = factor_df[factor].max()
            if max_val - min_val > 0:
                normalized_df[factor] = (factor_df[factor] - min_val) / (max_val - min_val)
            else:
                normalized_df[factor] = 0.5

        return normalized_df.to_dict(orient='index')

    def calculate_scores(self, normalized_factors: Dict[str, Dict[str, float]],
                        stock_names: Dict[str, str] = None) -> List[StockScore]:
        """
        计算股票综合评分

        Args:
            normalized_factors: 标准化后的因子值
            stock_names: 股票代码到名称的映射

        Returns:
            股票评分列表
        """
        scores = []

        for stock_code, factors in normalized_factors.items():
            total_score = 0.0
            category_scores = {
                FactorCategory.TECHNICAL: 0.0,
                FactorCategory.FUNDAMENTAL: 0.0,
                FactorCategory.MONEY_FLOW: 0.0,
            }
            category_weights = {
                FactorCategory.TECHNICAL: 0.0,
                FactorCategory.FUNDAMENTAL: 0.0,
                FactorCategory.MONEY_FLOW: 0.0,
            }

            for factor_name, factor_value in factors.items():
                if factor_name not in self.factor_weights:
                    continue

                weight = self.factor_weights[factor_name]
                config = self.FACTOR_LIBRARY.get(factor_name)

                # 根据因子类别累加
                if config:
                    category = config.category
                    # 反转负权重因子的值用于分类得分计算
                    effective_value = factor_value if weight >= 0 else (1 - factor_value)
                    category_scores[category] += abs(weight) * effective_value
                    category_weights[category] += abs(weight)

                # 综合评分
                total_score += weight * factor_value

            # 计算各类别得分（归一化到 0-100）
            for category in category_scores:
                if category_weights[category] > 0:
                    category_scores[category] = category_scores[category] / category_weights[category] * 100

            # 转换为 0-100 分制
            total_score = total_score * 100 + 50  # 平分为 50

            score = StockScore(
                stock_code=stock_code,
                stock_name=stock_names.get(stock_code, "") if stock_names else "",
                total_score=max(0, min(100, total_score)),  # 限制在 0-100
                technical_score=category_scores[FactorCategory.TECHNICAL],
                fundamental_score=category_scores[FactorCategory.FUNDAMENTAL],
                money_flow_score=category_scores[FactorCategory.MONEY_FLOW],
                factor_values=factors.copy()
            )

            # 买入信号：总分>70 且各维度分数不太低
            score.buy_signal = (
                score.total_score > 70 and
                score.technical_score > 50 and
                score.money_flow_score > 50
            )

            scores.append(score)

        # 按总分排序
        scores.sort(key=lambda x: x.total_score, reverse=True)

        # 设置排名
        for i, score in enumerate(scores):
            score.rank = i + 1

        return scores

    def select_stocks(self, stock_data: Dict[str, pd.DataFrame],
                     benchmark_data: Optional[pd.DataFrame] = None,
                     stock_names: Optional[Dict[str, str]] = None,
                     top_n: int = 10,
                     min_score: float = 60.0) -> List[StockScore]:
        """
        选股主函数

        Args:
            stock_data: 股票数据字典
            benchmark_data: 基准数据
            stock_names: 股票代码到名称的映射
            top_n: 返回前 N 只股票
            min_score: 最低分数要求

        Returns:
            选中的股票评分列表
        """
        # 1. 计算因子值
        factors_dict = self.calculate_factors(stock_data, benchmark_data)

        if not factors_dict:
            logger.warning("没有股票满足因子计算条件")
            return []

        # 2. 标准化因子值（使用排名归一化）
        normalized_factors = self.rank_minmax_normalize(factors_dict)

        # 3. 计算综合评分
        scores = self.calculate_scores(normalized_factors, stock_names)

        # 4. 过滤和排序
        selected = [s for s in scores if s.total_score >= min_score]

        # 5. 返回前 N 只
        result = selected[:top_n]

        logger.info(f"选股完成：{len(result)}只股票入选（最低分数：{min_score}）")

        return result

    def train_ml_model(self, train_data: pd.DataFrame,
                      target_col: str = 'future_return',
                      model_type: str = 'lightgbm',
                      **model_params) -> object:
        """
        训练机器学习模型

        Args:
            train_data: 训练数据（包含因子值和目标）
            target_col: 目标列名
            model_type: 模型类型 ('lightgbm' 或 'xgboost')
            **model_params: 模型参数

        Returns:
            训练好的模型
        """
        try:
            if model_type == 'lightgbm':
                import lightgbm as lgb
                self.ml_model_type = 'lightgbm'

                # 准备数据
                X = train_data.drop(columns=[target_col])
                y = train_data[target_col]

                # 创建数据集
                train_data_lgb = lgb.Dataset(X, label=y)

                # 默认参数
                params = {
                    'objective': 'regression',
                    'metric': 'mse',
                    'boosting_type': 'gbdt',
                    'num_leaves': 31,
                    'learning_rate': 0.05,
                    'feature_fraction': 0.9,
                    'verbose': -1
                }
                params.update(model_params)

                # 训练模型
                self.ml_model = lgb.train(params, train_data_lgb, num_boost_round=1000)

                logger.info("LightGBM 模型训练完成")

            elif model_type == 'xgboost':
                import xgboost as xgb
                self.ml_model_type = 'xgboost'

                # 准备数据
                X = train_data.drop(columns=[target_col])
                y = train_data[target_col]

                # 创建 DMatrix
                dtrain = xgb.DMatrix(X, label=y)

                # 默认参数
                params = {
                    'objective': 'reg:squarederror',
                    'eval_metric': 'rmse',
                    'max_depth': 6,
                    'learning_rate': 0.05,
                    'subsample': 0.8,
                    'colsample_bytree': 0.9,
                    'silent': 1
                }
                params.update(model_params)

                # 训练模型
                self.ml_model = xgb.train(params, dtrain, num_boost_round=1000)

                logger.info("XGBoost 模型训练完成")

            else:
                raise ValueError(f"不支持的模型类型：{model_type}")

            return self.ml_model

        except ImportError as e:
            logger.error(f"缺少依赖库：{e}")
            logger.info("请安装：pip install lightgbm xgboost")
            raise

    def predict_with_ml(self, stock_data: Dict[str, pd.DataFrame],
                       benchmark_data: Optional[pd.DataFrame] = None) -> List[StockScore]:
        """
        使用 ML 模型进行预测选股

        Args:
            stock_data: 股票数据字典
            benchmark_data: 基准数据

        Returns:
            预测的股票评分列表
        """
        if self.ml_model is None:
            raise ValueError("请先训练 ML 模型")

        # 1. 计算因子值
        factors_dict = self.calculate_factors(stock_data, benchmark_data)

        if not factors_dict:
            return []

        # 2. 转换为预测用的 DataFrame
        predict_df = pd.DataFrame(factors_dict).T

        # 只保留模型训练时使用的特征
        if self.ml_model_type == 'lightgbm':
            feature_names = self.ml_model.feature_name()
        elif self.ml_model_type == 'xgboost':
            feature_names = self.ml_model.feature_names
        else:
            feature_names = predict_df.columns.tolist()

        # 确保列顺序和名称一致
        predict_df = predict_df[[f for f in feature_names if f in predict_df.columns]]

        # 3. 预测
        if self.ml_model_type == 'lightgbm':
            predictions = self.ml_model.predict(predict_df)
        elif self.ml_model_type == 'xgboost':
            predict_dmatrix = xgb.DMatrix(predict_df)
            predictions = self.ml_model.predict(predict_dmatrix)

        # 4. 创建评分结果
        scores = []
        for i, (stock_code, _) in enumerate(factors_dict.items()):
            if stock_code not in predict_df.index:
                continue

            score = StockScore(
                stock_code=stock_code,
                stock_name="",
                total_score=float(predictions[i]) * 100 + 50,  # 转换为 0-100 分
                factor_values=factors_dict[stock_code]
            )
            scores.append(score)

        # 排序
        scores.sort(key=lambda x: x.total_score, reverse=True)

        # 设置排名
        for i, score in enumerate(scores):
            score.rank = i + 1

        return scores


class PredefinedMLStrategies:
    """预定义的 ML 选股策略"""

    @staticmethod
    def momentum_strategy() -> Dict[str, float]:
        """动量策略权重"""
        return {
            "momentum_20": 0.30,
            "rs_momentum": 0.25,
            "ma_trend_20": 0.20,
            "money_flow_inout": 0.15,
            "volume_ratio": 0.10,
        }

    @staticmethod
    def value_strategy() -> Dict[str, float]:
        """价值策略权重"""
        return {
            "pe_ttm": -0.25,
            "roe": 0.30,
            "net_profit_growth": 0.25,
            "ma_trend_20": 0.10,
            "money_flow_inout": 0.10,
        }

    @staticmethod
    def growth_strategy() -> Dict[str, float]:
        """成长策略权重"""
        return {
            "net_profit_growth": 0.30,
            "revenue_growth": 0.25,
            "momentum_20": 0.20,
            "rs_momentum": 0.15,
            "money_flow_inout": 0.10,
        }

    @staticmethod
    def balanced_strategy() -> Dict[str, float]:
        """平衡策略权重（默认）"""
        return MLStockSelector.DEFAULT_WEIGHTS.copy()
