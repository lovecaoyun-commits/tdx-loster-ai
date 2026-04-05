"""
条件选股功能测试
"""

import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.stock_screener import (
    StockScreener, StockCondition, StockResult,
    IndicatorType, ConditionType, TechnicalIndicators,
    PredefinedStrategies, create_screener
)


class TestTechnicalIndicators:
    """测试技术指标计算器"""

    @pytest.fixture
    def sample_data(self):
        """创建示例 K 线数据"""
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        np.random.seed(42)

        # 生成模拟股票数据
        close = 100 + np.cumsum(np.random.randn(30) * 2)
        high = close + np.abs(np.random.randn(30))
        low = close - np.abs(np.random.randn(30))
        open_price = 100 + np.cumsum(np.random.randn(30) * 2)
        volume = np.random.randint(1000000, 10000000, 30)

        df = pd.DataFrame({
            'Date': dates,
            'Open': open_price,
            'High': high,
            'Low': low,
            'Close': close,
            'Volume': volume
        })
        return df

    def test_ma(self, sample_data):
        """测试均线计算"""
        ma5 = TechnicalIndicators.ma(sample_data['Close'], 5)
        assert len(ma5) == len(sample_data)
        assert pd.isna(ma5.iloc[:4]).all()  # 前 4 个值应该是 NaN
        assert not pd.isna(ma5.iloc[4:])  # 从第 5 个开始有值

    def test_ema(self, sample_data):
        """测试指数均线计算"""
        ema12 = TechnicalIndicators.ema(sample_data['Close'], 12)
        assert len(ema12) == len(sample_data)
        assert pd.isna(ema12.iloc[:11]).any() or not pd.isna(ema12.iloc[-1])

    def test_macd(self, sample_data):
        """测试 MACD 计算"""
        macd_data = TechnicalIndicators.macd(sample_data['Close'])
        assert 'dif' in macd_data
        assert 'dea' in macd_data
        assert 'macd' in macd_data
        assert len(macd_data['dif']) == len(sample_data)

    def test_kdj(self, sample_data):
        """测试 KDJ 计算"""
        kdj_data = TechnicalIndicators.kdj(
            sample_data['High'],
            sample_data['Low'],
            sample_data['Close']
        )
        assert 'k' in kdj_data
        assert 'd' in kdj_data
        assert 'j' in kdj_data
        assert len(kdj_data['k']) == len(sample_data)

    def test_rsi(self, sample_data):
        """测试 RSI 计算"""
        rsi14 = TechnicalIndicators.rsi(sample_data['Close'], 14)
        assert len(rsi14) == len(sample_data)
        # RSI 值应该在 0-100 之间 (除去 NaN)
        valid_rsi = rsi14.dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()

    def test_boll(self, sample_data):
        """测试布林带计算"""
        boll_data = TechnicalIndicators.boll(sample_data['Close'], 20)
        assert 'upper' in boll_data
        assert 'middle' in boll_data
        assert 'lower' in boll_data
        # 上轨应该大于中轨，中轨应该大于下轨
        valid_idx = ~boll_data['middle'].isna()
        assert (boll_data['upper'][valid_idx] >= boll_data['middle'][valid_idx]).all()
        assert (boll_data['middle'][valid_idx] >= boll_data['lower'][valid_idx]).all()


class TestStockCondition:
    """测试选股条件"""

    def test_condition_creation(self):
        """测试条件创建"""
        condition = StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.GREATER,
            value=100.0
        )
        assert condition.indicator == IndicatorType.PRICE
        assert condition.condition == ConditionType.GREATER
        assert condition.value == 100.0
        assert condition.period == 1

    def test_condition_str(self):
        """测试条件字符串表示"""
        condition = StockCondition(
            indicator=IndicatorType.VOLUME,
            condition=ConditionType.LESS,
            value=500000
        )
        assert "volume" in str(condition).lower()
        assert "<" in str(condition)


class TestStockScreener:
    """测试选股器"""

    @pytest.fixture
    def mock_data_provider(self):
        """创建模拟数据提供者"""
        provider = Mock()

        # 创建模拟 K 线数据
        dates = pd.date_range(start='2024-01-01', periods=60, freq='D')
        np.random.seed(42)

        close = 100 + np.cumsum(np.random.randn(60) * 2)
        high = close + np.abs(np.random.randn(60))
        low = close - np.abs(np.random.randn(60))
        open_price = 100 + np.cumsum(np.random.randn(60) * 2)
        volume = np.random.randint(1000000, 10000000, 60)
        change = np.random.randn(60) * 3

        df = pd.DataFrame({
            'Date': dates,
            'Open': open_price,
            'High': high,
            'Low': low,
            'Close': close,
            'Volume': volume,
            'Change': change,
            'Amount': close * volume
        })

        provider.get_market_data.return_value = {
            "600519.SH": df.to_dict('records')
        }
        return provider

    def test_set_stock_pool(self, mock_data_provider):
        """测试设置股票池"""
        screener = StockScreener(mock_data_provider)
        stocks = ["600519.SH", "000001.SZ", "300750.SZ"]
        screener.set_stock_pool(stocks)
        assert screener.stock_pool == stocks

    def test_add_condition(self, mock_data_provider):
        """测试添加条件"""
        screener = StockScreener(mock_data_provider)
        condition = StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.GREATER,
            value=100.0
        )
        screener.add_condition(condition)
        assert len(screener.conditions) == 1

    def test_clear_conditions(self, mock_data_provider):
        """测试清空条件"""
        screener = StockScreener(mock_data_provider)
        condition = StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.GREATER,
            value=100.0
        )
        screener.add_condition(condition)
        screener.clear_conditions()
        assert len(screener.conditions) == 0

    def test_screen_with_no_conditions(self, mock_data_provider):
        """测试无条件筛选"""
        screener = StockScreener(mock_data_provider)
        screener.set_stock_pool(["600519.SH"])
        results = screener.screen()
        assert len(results) == 0  # 无条件应该返回空结果

    def test_screen_price_greater(self, mock_data_provider):
        """测试价格大于条件"""
        screener = StockScreener(mock_data_provider)
        screener.set_stock_pool(["600519.SH"])
        screener.add_condition(StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.GREATER,
            value=50.0  # 设置一个较低的价格确保匹配
        ))

        results = screener.screen()
        # 应该返回结果 (如果数据满足条件)
        assert isinstance(results, list)


class TestPredefinedStrategies:
    """测试预定义策略"""

    def test_golden_cross_strategy(self):
        """测试金叉策略"""
        conditions = PredefinedStrategies.golden_cross()
        assert len(conditions) >= 1
        assert any(c.indicator == IndicatorType.MA for c in conditions)

    def test_low_kdj_strategy(self):
        """测试 KDJ 低位策略"""
        conditions = PredefinedStrategies.low_kdj()
        assert len(conditions) == 1
        assert conditions[0].indicator == IndicatorType.KDJ
        assert conditions[0].condition == ConditionType.LESS
        assert conditions[0].value == 20

    def test_high_rsi_strategy(self):
        """测试 RSI 强势策略"""
        conditions = PredefinedStrategies.high_rsi()
        assert len(conditions) == 1
        assert conditions[0].indicator == IndicatorType.RSI
        assert conditions[0].condition == ConditionType.GREATER
        assert conditions[0].value == 70

    def test_volume_surge_strategy(self):
        """测试放量策略"""
        conditions = PredefinedStrategies.volume_surge(multiple=2.5)
        assert len(conditions) == 1
        assert conditions[0].indicator == IndicatorType.VOLUME
        assert conditions[0].value == 2.5

    def test_continuous_increase_strategy(self):
        """测试连续上涨策略"""
        conditions = PredefinedStrategies.continuous_increase(days=5)
        assert len(conditions) == 1
        assert conditions[0].condition == ConditionType.CONTINUOUS_INCREASE
        assert conditions[0].value == 5


class TestCreateScreener:
    """测试选股器创建"""

    def test_create_with_strategy(self, mock_data_provider):
        """测试使用策略创建选股器"""
        screener = create_screener(mock_data_provider, strategy="low_kdj")
        assert len(screener.conditions) > 0

    def test_create_without_strategy(self, mock_data_provider):
        """测试无策略创建选股器"""
        screener = create_screener(mock_data_provider)
        assert len(screener.conditions) == 0

    def test_create_with_invalid_strategy(self, mock_data_provider):
        """测试无效策略"""
        screener = create_screener(mock_data_provider, strategy="invalid_strategy")
        assert len(screener.conditions) == 0


# 模拟 Mock 类
class Mock:
    def __init__(self, return_value=None, side_effect=None):
        self.return_value = return_value
        self.side_effect = side_effect
        self.call_args_list = []

    def __call__(self, *args, **kwargs):
        self.call_args_list.append((args, kwargs))
        if self.side_effect:
            raise self.side_effect
        return self.return_value


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
