"""
K 线图可视化模块
使用 matplotlib/plotly 绘制专业的股票图表
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
from datetime import datetime
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class StockChart:
    """
    股票图表绘制器
    支持 K 线图、指标副图、信号标注等
    """

    # 图表样式配置
    STYLES = {
        'candlestick': {
            'up_color': '#FF0000',      # 阳线颜色（红色）
            'down_color': '#00FF00',    # 阴线颜色（绿色）
            'up_edge': '#FF0000',
            'down_edge': '#00FF00',
            'wick_color': '#333333',
        },
        'volume': {
            'up_color': '#FFAAAA',
            'down_color': '#AAFFAA',
        },
        'grid': {
            'color': '#CCCCCC',
            'alpha': 0.3,
            'linestyle': '--',
        },
        'background': '#FFFFFF',
        'font_size': 10,
    }

    def __init__(self, width: int = 1200, height: int = 600, style: Optional[Dict] = None):
        """
        初始化图表

        Args:
            width: 图表宽度（像素）
            height: 图表高度（像素）
            style: 样式配置字典
        """
        self.width = width
        self.height = height
        self.style = {**self.STYLES, **(style or {})}
        self._fig = None
        self._subplots = []

    def plot_candlestick(
        self,
        df: pd.DataFrame,
        title: str = "K 线图",
        show_volume: bool = True,
        save_path: Optional[str] = None,
        show: bool = False
    ) -> "StockChart":
        """
        绘制 K 线图（使用 matplotlib）

        Args:
            df: DataFrame，包含 open, high, low, close, volume 列
            title: 图表标题
            show_volume: 是否显示成交量
            save_path: 保存路径（可选）
            show: 是否立即显示

        Returns:
            self
        """
        try:
            import matplotlib.pyplot as plt
            import matplotlib.gridspec as gridspec
        except ImportError:
            logger.error("matplotlib 未安装，请运行：pip install matplotlib")
            raise

        # 准备数据
        df = df.dropna().copy()
        if df.empty:
            raise ValueError("数据为空或全部为 NaN")

        # 创建画布
        if show_volume:
            fig = plt.figure(figsize=(self.width/100, self.height/100), dpi=100)
            gs = gridspec.GridSpec(2, 1, height_ratios=[3, 1], hspace=0.05)
            ax_main = fig.add_subplot(gs[0])
            ax_vol = fig.add_subplot(gs[1], sharex=ax_main)
        else:
            fig, ax_main = plt.subplots(figsize=(self.width/100, self.height/100), dpi=100)

        # 绘制 K 线
        self._plot_candles(ax_main, df)

        # 绘制成交量
        if show_volume:
            self._plot_volume(ax_vol, df)

        # 设置标题和网格
        ax_main.set_title(title, fontsize=self.style['font_size'] + 2)
        ax_main.grid(True, **self.style['grid'])
        if show_volume:
            ax_vol.grid(True, **self.style['grid'])

        # 调整 x 轴标签
        plt.setp(ax_main.get_xticklabels(), visible=False)

        self._fig = fig
        self._subplots = [ax_main, ax_vol] if show_volume else [ax_main]

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"图表已保存：{save_path}")

        # 显示图表
        if show:
            plt.show()

        return self

    def _plot_candles(self, ax, df: pd.DataFrame):
        """绘制 K 线"""
        # 计算涨跌
        df['is_up'] = df['close'] >= df['open']

        # 分离阳线阴线
        df_up = df[df['is_up']]
        df_down = df[~df['is_up']]

        # 绘制阳线
        if not df_up.empty:
            # 绘制矩形（实体）
            for idx, row in df_up.iterrows():
                rect = plt.Rectangle(
                    (idx, row['open']),
                    0.6,  # 宽度
                    row['close'] - row['open'],
                    facecolor=self.style['candlestick']['up_color'],
                    edgecolor=self.style['candlestick']['up_edge'],
                    linewidth=0.5
                )
                ax.add_patch(rect)
                # 绘制影线
                ax.plot([idx, idx], [row['low'], row['open']],
                       color=self.style['candlestick']['wick_color'], linewidth=0.5)
                ax.plot([idx, idx], [row['high'], row['close']],
                       color=self.style['candlestick']['wick_color'], linewidth=0.5)

        # 绘制阴线
        if not df_down.empty:
            for idx, row in df_down.iterrows():
                rect = plt.Rectangle(
                    (idx, row['open']),
                    0.6,
                    row['close'] - row['open'],
                    facecolor=self.style['candlestick']['down_color'],
                    edgecolor=self.style['candlestick']['down_edge'],
                    linewidth=0.5
                )
                ax.add_patch(rect)
                # 绘制影线
                ax.plot([idx, idx], [row['low'], row['close']],
                       color=self.style['candlestick']['wick_color'], linewidth=0.5)
                ax.plot([idx, idx], [row['high'], row['open']],
                       color=self.style['candlestick']['wick_color'], linewidth=0.5)

        ax.set_ylabel('价格')

    def _plot_volume(self, ax, df: pd.DataFrame):
        """绘制成交量"""
        colors = []
        for _, row in df.iterrows():
            if row['close'] >= row['open']:
                colors.append(self.style['volume']['up_color'])
            else:
                colors.append(self.style['volume']['down_color'])

        ax.bar(range(len(df)), df['volume'], color=colors, width=0.6, alpha=0.7)
        ax.set_ylabel('成交量')
        ax.set_xlabel('日期')

    def add_ma(self, periods: Optional[List[int]] = None,
               colors: Optional[List[str]] = None,
               linewidth: float = 1.5,
               alpha: float = 0.9):
        """
        添加移动平均线

        Args:
            periods: 周期列表，默认 [5, 10, 20, 60]
            colors: 颜色列表
            linewidth: 线宽
            alpha: 透明度

        Returns:
            self
        """
        if self._fig is None or not self._subplots:
            raise ValueError("请先调用 plot_candlestick 绘制 K 线图")

        if periods is None:
            periods = [5, 10, 20, 60]
        if colors is None:
            colors = ['#FF0000', '#00FF00', '#0000FF', '#FF00FF', '#FFA500', '#800080']

        ax = self._subplots[0]
        df = self._get_plot_data()

        for i, period in enumerate(periods):
            ma = df['close'].rolling(window=period).mean()
            color = colors[i % len(colors)]
            ax.plot(ma.index, ma.values, label=f'MA{period}',
                   color=color, linewidth=linewidth, alpha=alpha)

        ax.legend(loc='upper left', fontsize=8)
        return self

    def add_ema(self, periods: Optional[List[int]] = None,
                colors: Optional[List[str]] = None,
                linewidth: float = 1.5):
        """
        添加指数移动平均线（EMA）

        Args:
            periods: 周期列表，默认 [12, 26, 50]
            colors: 颜色列表
            linewidth: 线宽

        Returns:
            self
        """
        if self._fig is None or not self._subplots:
            raise ValueError("请先绘制 K 线图")

        if periods is None:
            periods = [12, 26, 50]
        if colors is None:
            colors = ['#FF0000', '#00FF00', '#0000FF']

        ax = self._subplots[0]
        df = self._get_plot_data()

        for i, period in enumerate(periods):
            ema = df['close'].ewm(span=period, adjust=False).mean()
            color = colors[i % len(colors)]
            ax.plot(ema.index, ema.values, label=f'EMA{period}',
                   color=color, linewidth=linewidth, linestyle='--', alpha=0.8)

        ax.legend(loc='upper left', fontsize=8)
        return self

    def add_rsi(self, periods: Optional[List[int]] = None,
                colors: Optional[List[str]] = None,
                overlay: bool = False):
        """
        添加 RSI 指标

        Args:
            periods: 周期列表，默认 [6, 12, 24]
            colors: 颜色列表
            overlay: 是否叠加在主图（False 则创建副图）

        Returns:
            self
        """
        import matplotlib.pyplot as plt

        if self._fig is None:
            raise ValueError("请先绘制主图")

        if periods is None:
            periods = [6, 12, 24]
        if colors is None:
            colors = ['#FF0000', '#00FF00', '#0000FF']

        df = self._get_plot_data()

        # 计算 RSI
        def calc_rsi(series, period):
            delta = series.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            return 100 - (100 / (1 + rs))

        if overlay:
            ax = self._subplots[0]
        else:
            # 创建副图
            fig = self._fig
            ax = fig.add_subplot(len(self._subplots) + 1, 1, len(self._subplots) + 1)

            # 添加超买超卖线
            ax.axhline(70, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
            ax.axhline(30, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
            ax.axhline(50, color='gray', linestyle=':', linewidth=0.5, alpha=0.3)
            ax.set_ylabel('RSI')
            ax.set_ylim(0, 100)
            self._subplots.append(ax)

        for i, period in enumerate(periods):
            rsi = calc_rsi(df['close'], period)
            color = colors[i % len(colors)]
            ax.plot(rsi.index, rsi.values, label=f'RSI{period}',
                   color=color, linewidth=1.2, alpha=0.8)

        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, **self.style['grid'])
        return self

    def add_kdj(self, n: int = 9, m1: int = 3, m2: int = 3,
                colors: Optional[List[str]] = None):
        """
        添加 KDJ 指标

        Args:
            n: RSV 计算周期
            m1: K 值周期
            m2: D 值周期
            colors: 颜色列表 [K, D, J]

        Returns:
            self
        """
        import matplotlib.pyplot as plt

        if self._fig is None:
            raise ValueError("请先绘制主图")

        if colors is None:
            colors = ['#FF0000', '#00FF00', '#0000FF']  # K:红，D:绿，J:蓝

        df = self._get_plot_data()

        # 计算 KDJ
        low_min = df['low'].rolling(window=n).min()
        high_max = df['high'].rolling(window=n).max()
        rsv = (df['close'] - low_min) / (high_max - low_min) * 100

        k = rsv.ewm(span=m1, adjust=False).mean()
        d = k.ewm(span=m2, adjust=False).mean()
        j = 3 * k - 2 * d

        # 创建副图
        fig = self._fig
        ax = fig.add_subplot(len(self._subplots) + 1, 1, len(self._subplots) + 1)

        ax.plot(k.index, k.values, label='K', color=colors[0], linewidth=1.2)
        ax.plot(d.index, d.values, label='D', color=colors[1], linewidth=1.2)
        ax.plot(j.index, j.values, label='J', color=colors[2], linewidth=1.2, alpha=0.7)

        ax.axhline(80, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.axhline(20, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.set_ylabel('KDJ')
        ax.set_ylim(0, 100)
        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, **self.style['grid'])

        self._subplots.append(ax)
        return self

    def add_wr(self, n: int = 10, n2: int = 6,
               colors: Optional[List[str]] = None):
        """
        添加威廉指标（WR）

        Args:
            n: 第一周期
            n2: 第二周期
            colors: 颜色列表

        Returns:
            self
        """
        import matplotlib.pyplot as plt

        if self._fig is None:
            raise ValueError("请先绘制主图")

        if colors is None:
            colors = ['#FF0000', '#00FF00']

        df = self._get_plot_data()

        # 计算 WR
        def calc_wr(series_high, series_low, series_close, period):
            highest = series_high.rolling(window=period).max()
            lowest = series_low.rolling(window=period).min()
            wr = (highest - series_close) / (highest - lowest) * 100
            return wr

        wr1 = calc_wr(df['high'], df['low'], df['close'], n)
        wr2 = calc_wr(df['high'], df['low'], df['close'], n2)

        # 创建副图
        fig = self._fig
        ax = fig.add_subplot(len(self._subplots) + 1, 1, len(self._subplots) + 1)

        ax.plot(wr1.index, wr1.values, label=f'WR{n}', color=colors[0], linewidth=1.2)
        ax.plot(wr2.index, wr2.values, label=f'WR{n2}', color=colors[1], linewidth=1.2)

        ax.axhline(80, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.axhline(20, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.set_ylabel('WR')
        ax.set_ylim(0, 100)
        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, **self.style['grid'])

        self._subplots.append(ax)
        return self

    def add_cci(self, n: int = 14, color: str = '#0000FF'):
        """
        添加 CCI 指标

        Args:
            n: 周期
            color: 颜色

        Returns:
            self
        """
        import matplotlib.pyplot as plt

        if self._fig is None:
            raise ValueError("请先绘制主图")

        df = self._get_plot_data()

        # 计算 CCI
        tp = (df['high'] + df['low'] + df['close']) / 3
        ma = tp.rolling(window=n).mean()
        mad = tp.rolling(window=n).apply(lambda x: np.fabs(x - x.mean()).mean())
        cci = (tp - ma) / (mad * 0.015)

        # 创建副图
        fig = self._fig
        ax = fig.add_subplot(len(self._subplots) + 1, 1, len(self._subplots) + 1)

        ax.plot(cci.index, cci.values, label=f'CCI{n}', color=color, linewidth=1.2)
        ax.axhline(100, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.axhline(-100, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.axhline(0, color='gray', linestyle=':', linewidth=0.5, alpha=0.3)
        ax.set_ylabel('CCI')
        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, **self.style['grid'])

        self._subplots.append(ax)
        return self

    def add_bollinger_bands(self, period: int = 20, std_dev: float = 2.0,
                            color: str = '#0000FF', alpha: float = 0.3):
        """
        添加布林带

        Args:
            period: 周期
            std_dev: 标准差倍数
            color: 填充颜色
            alpha: 透明度
        """
        if self._fig is None or not self._subplots:
            raise ValueError("请先绘制 K 线图")

        ax = self._subplots[0]
        df = self._get_plot_data()

        middle = df['close'].rolling(window=period).mean()
        std = df['close'].rolling(window=period).std()
        upper = middle + std_dev * std
        lower = middle - std_dev * std

        ax.plot(upper.index, upper.values, '--', color=color, linewidth=1, alpha=0.5, label='上轨')
        ax.plot(lower.index, lower.values, '--', color=color, linewidth=1, alpha=0.5, label='下轨')
        ax.fill_between(upper.index, upper.values, lower.values,
                       color=color, alpha=alpha, label='布林带')
        ax.legend(loc='upper left', fontsize=8)
        return self

    def add_macd(self, fast: int = 12, slow: int = 26, signal: int = 9,
                 ax = None):
        """
        添加 MACD 副图

        Args:
            fast: 快线周期
            slow: 慢线周期
            signal: 信号线周期
            ax: 坐标轴（可选，默认创建新副图）
        """
        import matplotlib.pyplot as plt

        if self._fig is None:
            raise ValueError("请先绘制主图")

        df = self._get_plot_data()

        # 计算 MACD
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        macd_bar = (dif - dea) * 2

        # 创建副图
        if ax is None:
            fig = self._fig
            ax = fig.add_subplot(len(self._subplots) + 1, 1, len(self._subplots) + 1)

        # 绘制 MACD 柱状图
        colors = ['red' if v > 0 else 'green' for v in macd_bar.values]
        ax.bar(range(len(df)), macd_bar.values, color=colors, width=0.6, alpha=0.7, label='MACD')

        # 绘制 DIF 和 DEA
        ax.plot(range(len(df)), dif.values, color='blue', linewidth=1.5, label='DIF')
        ax.plot(range(len(df)), dea.values, color='orange', linewidth=1.5, label='DEA')

        ax.axhline(0, color='gray', linestyle='--', linewidth=0.5)
        ax.set_ylabel('MACD')
        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, **self.style['grid'])

        self._subplots.append(ax)
        return self

    def add_signals(self, signals: Dict[str, pd.Series],
                    buy_marker: str = '^', sell_marker: str = 'v',
                    buy_color: str = 'red', sell_color: str = 'green',
                    markersize: int = 8):
        """
        添加买卖信号标注

        Args:
            signals: 信号字典 {'buy': Series, 'sell': Series}
            buy_marker: 买入标记符号
            sell_marker: 卖出标记符号
            buy_color: 买入标记颜色
            sell_color: 卖出标记颜色
            markersize: 标记大小
        """
        if self._fig is None or not self._subplots:
            raise ValueError("请先绘制 K 线图")

        ax = self._subplots[0]

        # 标注买入信号
        if 'buy' in signals:
            buy_signals = signals['buy']
            for idx in buy_signals[buy_signals].index:
                if idx in ax.get_xlim():
                    ax.scatter(idx, df.loc[idx, 'low'] * 0.98,
                              marker=buy_marker, color=buy_color,
                              s=markersize * 10, zorder=5)

        # 标注卖出信号
        if 'sell' in signals:
            sell_signals = signals['sell']
            for idx in sell_signals[sell_signals].index:
                if idx in ax.get_xlim():
                    ax.scatter(idx, df.loc[idx, 'high'] * 1.02,
                              marker=sell_marker, color=sell_color,
                              s=markersize * 10, zorder=5)

        return self

    def _get_plot_data(self) -> pd.DataFrame:
        """获取绘图数据"""
        # 从最近的绘图中获取数据
        if hasattr(self, '_last_df'):
            return self._last_df
        raise ValueError("未找到绘图数据")

    def plot_interactive(self, df: pd.DataFrame, title: str = "K 线图",
                        show_volume: bool = True, save_path: Optional[str] = None):
        """
        绘制交互式 K 线图（使用 plotly）

        Args:
            df: DataFrame with OHLCV data
            title: 图表标题
            show_volume: 是否显示成交量
            save_path: 保存路径（HTML）
        """
        try:
            import plotly.graph_objects as go
            from plotly.subplots import make_subplots
        except ImportError:
            logger.error("plotly 未安装，请运行：pip install plotly")
            raise

        df = df.dropna().copy()

        # 创建子图
        if show_volume:
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.03,
                row_heights=[0.7, 0.3],
                specs=[[{"type": "candlestick"}], [{"type": "bar"}]]
            )
        else:
            fig = go.Figure()

        # 添加 K 线图
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='K 线',
                increasing_line_color='#FF0000',
                decreasing_line_color='#00FF00'
            ),
            row=1 if show_volume else 1, col=1
        )

        # 添加成交量
        if show_volume:
            colors = ['#FFAAAA' if c >= o else '#AAFFAA'
                     for o, c in zip(df['open'], df['close'])]
            fig.add_trace(
                go.Bar(x=df.index, y=df['volume'],
                      marker_color=colors, name='成交量',
                      opacity=0.7),
                row=2, col=1
            )

        # 更新布局
        fig.update_layout(
            title=title,
            xaxis_rangeslider_visible=False,
            showlegend=False,
            width=self.width,
            height=self.height,
            template='plotly_light'
        )

        fig.update_xaxes(title_text="日期", row=2 if show_volume else 1, col=1)
        fig.update_yaxes(title_text="价格", row=1, col=1)
        if show_volume:
            fig.update_yaxes(title_text="成交量", row=2, col=1)

        self._fig = fig

        # 保存图表
        if save_path:
            if save_path.endswith('.html'):
                fig.write_html(save_path)
            else:
                fig.write_image(save_path)
            logger.info(f"图表已保存：{save_path}")

        return self

    def save(self, path: str, **kwargs):
        """
        保存图表

        Args:
            path: 保存路径
            **kwargs: 额外参数
        """
        if self._fig is None:
            raise ValueError("没有可保存的图表")

        import matplotlib.pyplot as plt

        plt.savefig(path, dpi=150, bbox_inches='tight', **kwargs)
        logger.info(f"图表已保存：{path}")


# ==================== 便捷函数 ====================

def quick_chart(df: pd.DataFrame, title: str = "股票走势",
                save_path: Optional[str] = None, show: bool = False,
                interactive: bool = False):
    """
    快速绘制 K 线图

    Args:
        df: DataFrame with OHLCV data
        title: 图表标题
        save_path: 保存路径
        show: 是否显示
        interactive: 是否使用交互式图表

    Returns:
        StockChart 实例
    """
    chart = StockChart()

    if interactive:
        chart.plot_interactive(df, title=title, save_path=save_path)
    else:
        chart.plot_candlestick(df, title=title, save_path=save_path, show=show)

    return chart


def plot_with_indicators(df: pd.DataFrame, indicators: Dict,
                        title: str = "股票分析",
                        save_path: Optional[str] = None,
                        show: bool = False):
    """
    绘制带技术指标的 K 线图

    Args:
        df: DataFrame with OHLCV data
        indicators: 指标字典（包含 MA, BOLL, MACD 等）
        title: 图表标题
        save_path: 保存路径
        show: 是否显示

    Returns:
        StockChart 实例
    """
    chart = StockChart()
    chart.plot_candlestick(df, title=title, show_volume=True)

    # 添加 MA
    if 'MA' in indicators:
        chart.add_ma()

    # 添加 BOLL
    if 'BOLL' in indicators:
        chart.add_bollinger_bands()

    # 保存/显示
    if save_path:
        chart.save(save_path)
    if show:
        import matplotlib.pyplot as plt
        plt.show()

    return chart


# ==================== 主程序（测试） ====================

if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))

    from tdx_data_access import get_sample_data

    logging.basicConfig(level=logging.INFO)

    # 获取示例数据
    df = get_sample_data()
    print(f"数据形状：{df.shape}")

    # 测试 matplotlib 图表
    print("\n生成静态 K 线图...")
    chart = StockChart()
    chart.plot_candlestick(df, title="测试 K 线图", show_volume=True)
    chart.add_ma()
    chart.save("test_candlestick.png")
    print("图表已保存：test_candlestick.png")

    # 测试 plotly 交互式图表
    print("\n生成交互式 K 线图...")
    chart.plot_interactive(df, title="交互式 K 线图", save_path="test_interactive.html")
    print("图表已保存：test_interactive.html")

    print("\n测试完成")
