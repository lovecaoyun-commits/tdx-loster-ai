# 技术指标系统文档

## 概述

本系统实现了完整的技术指标计算功能，充分参考了通达信 TDXQuant 和 TA-Lib 的设计理念，支持所有常用技术指标的计算和信号生成。

## 核心模块

### 1. technical_indicators_enhanced.py

主指标计算模块，包含所有技术指标的实现。

#### 支持的指标类型

**趋势指标 (Trend Indicators)**
- **MA** - 移动平均线 (支持 SMA/EMA/WMA/DEMA/TEMA 等多种类型)
- **MACD** - 异同移动平均线 (DIF, DEA, MACD 柱)
- **KDJ** - 随机指标 (K, D, J 三线)
- **RSI** - 相对强弱指标 (多周期)
- **BOLL** - 布林带 (上轨/中轨/下轨/带宽/位置)
- **OBV** - 能量潮指标

**动量指标 (Momentum Indicators)**
- **CCI** - 顺势指标
- **WR** - 威廉指标
- **ROC** - 变动率指标
- **MOM** - 动量指标
- **ARBR** - 人气意愿指标 (AR 人气/BR 意愿)

**成交量指标 (Volume Indicators)**
- **MFI** - 资金流量指标
- **VR** - 成交量比率
- **OBV_TREND** - OBV 趋势线

**波动率指标 (Volatility Indicators)**
- **ATR** - 平均真实波幅
- **NATR** - 归一化平均真实波幅
- **KELTNER** - 肯特纳通道

**其他指标**
- **DMA** - 平行线差指标
- **TRIX** - 三重指数平滑移动平均
- **ASI** - 振动升降指标
- **BBI** - 多空均线
- **VWAP** - 成交量加权平均价格
- **PSY** - 心理线指标

### 2. SignalGenerator

信号生成器，基于技术指标生成买卖信号。

#### 信号级别
- `strong_buy` - 强烈买入
- `buy` - 买入
- `hold` - 持有
- `neutral` - 中性
- `sell` - 卖出
- `strong_sell` - 强烈卖出

## 使用示例

### 基础使用

```python
from technical_indicators_enhanced import TechnicalIndicators, SignalGenerator
import pandas as pd

# 准备数据 (需要包含 open, high, low, close, volume 列)
df = pd.read_csv('stock_data.csv', index_col='date', parse_dates=True)

# 创建指标引擎
engine = TechnicalIndicators()

# 计算单个指标
close = df['close']
ma20 = engine.ma(close, 20)
macd_data = engine.macd(close)
kdj_data = engine.kdj(df['high'], df['low'], close)

# 计算所有指标
all_indicators = engine.calculate_all(df)

# 生成信号
macd_signal = SignalGenerator.macd_signal(macd_data)
kdj_signal = SignalGenerator.kdj_signal(kdj_data)
rsi_signal = SignalGenerator.rsi_signal(engine.rsi(close, 14))

# 综合信号
signals = {
    'MACD': macd_signal,
    'KDJ': kdj_signal,
    'RSI': rsi_signal
}
result = SignalGenerator.multi_signal(signals)
print(f"综合建议：{result['recommendation']}")
```

### 批量计算所有指标

```python
from technical_indicators_enhanced import get_all_indicators

# 一次性计算所有指标
all_indicators = get_all_indicators(df)

# 访问具体指标
ma_data = all_indicators['MA']
macd_data = all_indicators['MACD']
rsi_data = all_indicators['RSI']
```

### 与通达信数据集成

```python
from tdx_connector import get_connector
from technical_indicators_enhanced import TechnicalIndicators

# 获取通达信数据
connector = get_connector()
kline_data = connector.get_market_data(
    stock_list=["600519.SH"],
    period="1d",
    count=100
)

# 转换为 DataFrame
df = pd.DataFrame(kline_data["600519.SH"])
df.columns = df.columns.str.lower()  # 转换为小写列名

# 计算指标
engine = TechnicalIndicators()
indicators = engine.calculate_all(df)
```

## 指标计算公式

### MACD
```
DIF = EMA(CLOSE, 12) - EMA(CLOSE, 26)
DEA = EMA(DIF, 9)
MACD = (DIF - DEA) * 2
```

### KDJ
```
RSV = (CLOSE - LLV(LOW, N)) / (HHV(HIGH, N) - LLV(LOW, N)) * 100
K = SMA(RSV, M1, 1)
D = SMA(K, M2, 1)
J = 3 * K - 2 * D
```

### RSI
```
RS = AVG_GAIN / AVG_LOSS
RSI = 100 - (100 / (1 + RS))
```

### BOLL
```
MID = MA(CLOSE, N)
UPPER = MID + STD(CLOSE, N) * P
LOWER = MID - STD(CLOSE, N) * P
```

### CCI
```
TP = (HIGH + LOW + CLOSE) / 3
CCI = (TP - MA(TP, N)) / (0.015 * AVEDEV(TP, N))
```

## 信号判断规则

### MACD 信号
- **强烈买入**: 水上金叉 (DIF>0, DEA>0, DIF>DEA, MACD>0)
- **买入**: 水下金叉 (DIF>DEA, MACD>0)
- **强烈卖出**: 水下死叉 (DIF<0, DEA<0, DIF<DEA, MACD<0)
- **卖出**: 水上死叉 (DIF<DEA, MACD<0)

### KDJ 信号
- **强烈买入**: 超卖区金叉 (K<20, D<20, K>D)
- **买入**: 超卖区 (K<20, D<20) 或 低位金叉 (K>D, K<50)
- **强烈卖出**: 超买区死叉 (K>80, D>80, K<D)
- **卖出**: 超买区 (K>80, D>80) 或 高位死叉 (K<D, K>50)

### RSI 信号
- **强烈买入**: RSI < 20
- **买入**: RSI < 30
- **强烈卖出**: RSI > 80
- **卖出**: RSI > 70

### CCI 信号
- **买入**: CCI < -100
- **卖出**: CCI > 100

## 测试

运行测试脚本验证所有功能：

```bash
cd tdx-loster-ai
python test_talib.py
```

## 性能优化

1. **批量计算**: 使用 `calculate_all()` 一次性计算所有指标，避免重复计算
2. **缓存机制**: 可以结合 Redis 缓存历史指标计算结果
3. **向量化运算**: 所有指标使用 pandas/numpy 向量化运算，性能优于循环

## 扩展开发

### 添加新指标

```python
class TechnicalIndicators:
    @staticmethod
    def new_indicator(data: pd.Series, period: int = 10) -> pd.Series:
        """
        新指标

        Args:
            data: 价格数据
            period: 周期

        Returns:
            指标值
        """
        # 实现计算逻辑
        result = data.rolling(window=period).mean()
        return result
```

### 自定义信号策略

```python
class CustomSignalGenerator:
    @staticmethod
    def custom_strategy(macd_data, kdj_data, rsi_data) -> str:
        """
        自定义策略信号

        Returns:
            'buy', 'sell', 'neutral'
        """
        # 实现策略逻辑
        if (macd_data['dif'].iloc[-1] > macd_data['dea'].iloc[-1] and
            kdj_data['k'].iloc[-1] < 20 and
            rsi_data.iloc[-1] < 30):
            return "strong_buy"
        return "neutral"
```

## 注意事项

1. **数据质量**: 确保输入数据完整，无缺失值
2. **数据格式**: 列名必须为小写 (open, high, low, close, volume)
3. **索引**: 建议使用日期作为 DataFrame 索引
4. **计算周期**: 确保数据量足够计算所需周期的指标
5. **前视偏差**: 信号生成使用历史数据，避免使用未来数据

## 参考资料

- [通达信公式教程](https://www.tdx.com.cn)
- [TA-Lib 文档](https://ta-lib.org)
- [技术分析经典指标](https://www.investopedia.com/technical-analysis-4689657)
