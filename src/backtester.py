"""
策略回测框架
支持对选股策略进行历史回测，评估策略表现
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

try:
    from .stock_screener import StockScreener, StockCondition, IndicatorType, ConditionType, PredefinedStrategies
    from .tdx_connector import TdxConnector
except ImportError:
    from stock_screener import StockScreener, StockCondition, IndicatorType, ConditionType, PredefinedStrategies
    from tdx_connector import TdxConnector

logger = logging.getLogger(__name__)


@dataclass
class BacktestConfig:
    """回测配置"""
    start_date: str  # 开始日期 YYYY-MM-DD
    end_date: str  # 结束日期 YYYY-MM-DD
    initial_capital: float = 100000.0  # 初始资金
    commission_rate: float = 0.0003  # 佣金费率（万分之三）
    stamp_duty_rate: float = 0.001  # 印花税（千分之一，仅卖出收取）
    slippage: float = 0.002  # 滑点（0.2%）
    max_positions: int = 10  # 最大持仓数量
    position_size: float = 0.1  # 单笔仓位比例（10%）
    stop_loss: float = 0.05  # 止损比例（5%）
    take_profit: float = 0.20  # 止盈比例（20%）
    holding_period: int = 5  # 持仓周期（天）


@dataclass
class Trade:
    """交易记录"""
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    direction: str  # 买卖方向 (buy/sell)
    price: float  # 成交价格
    volume: int  # 成交数量
    amount: float  # 成交金额
    commission: float  # 佣金
    stamp_duty: float  # 印花税
    slippage_cost: float  # 滑点成本
    timestamp: str  # 时间戳
    reason: str = ""  # 交易原因


@dataclass
class Position:
    """持仓信息"""
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    volume: int  # 持仓数量
    cost_price: float  # 成本价
    current_price: float  # 当前价
    market_value: float  # 市值
    profit_loss: float  # 盈亏金额
    profit_rate: float  # 盈亏比例
    buy_date: str  # 买入日期
    buy_price: float  # 买入价格


@dataclass
class BacktestResult:
    """回测结果"""
    # 基本信息
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float

    # 收益指标
    total_return: float  # 总收益率
    annualized_return: float  # 年化收益率
    benchmark_return: float  # 基准收益率
    alpha: float  # 超额收益
    max_drawdown: float  # 最大回撤
    max_drawdown_duration: int  # 最大回撤持续期

    # 风险指标
    volatility: float  # 年化波动率
    sharpe_ratio: float  # 夏普比率
    sortino_ratio: float  # 索提诺比率
    calmar_ratio: float  # 卡玛比率

    # 交易统计
    total_trades: int  # 总交易次数
    win_rate: float  # 胜率
    avg_win: float  # 平均盈利
    avg_loss: float  # 平均亏损
    profit_factor: float  # 盈亏比
    avg_holding_period: float  # 平均持仓周期

    # 资金曲线
    capital_curve: List[float] = field(default_factory=list)
    daily_returns: List[float] = field(default_factory=list)

    # 交易记录
    trades: List[Trade] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "start_date": self.start_date,
            "end_date": self.end_date,
            "initial_capital": self.initial_capital,
            "final_capital": self.final_capital,
            "total_return": self.total_return,
            "annualized_return": self.annualized_return,
            "benchmark_return": self.benchmark_return,
            "alpha": self.alpha,
            "max_drawdown": self.max_drawdown,
            "max_drawdown_duration": self.max_drawdown_duration,
            "volatility": self.volatility,
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "calmar_ratio": self.calmar_ratio,
            "total_trades": self.total_trades,
            "win_rate": self.win_rate,
            "avg_win": self.avg_win,
            "avg_loss": self.avg_loss,
            "profit_factor": self.profit_factor,
            "avg_holding_period": self.avg_holding_period,
            "capital_curve_summary": {
                "min": min(self.capital_curve) if self.capital_curve else 0,
                "max": max(self.capital_curve) if self.capital_curve else 0,
                "final": self.capital_curve[-1] if self.capital_curve else 0
            }
        }


class Backtester:
    """策略回测器"""

    def __init__(self, data_provider: TdxConnector = None):
        """
        初始化回测器

        Args:
            data_provider: 数据提供者
        """
        self.data_provider = data_provider
        self.config: Optional[BacktestConfig] = None
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.capital: float = 0.0
        self.capital_curve: List[float] = []
        self.daily_values: List[Dict] = []

    def set_config(self, config: BacktestConfig):
        """设置回测配置"""
        self.config = config
        self.capital = config.initial_capital
        logger.info(f"回测配置已设置：{config.start_date} 至 {config.end_date}, 初始资金：{config.initial_capital}")

    def run_backtest(self, conditions: List[StockCondition], stock_pool: List[str] = None) -> BacktestResult:
        """
        执行回测

        Args:
            conditions: 选股条件列表
            stock_pool: 股票池，为空则使用全部 A 股

        Returns:
            BacktestResult: 回测结果
        """
        if not self.config:
            raise ValueError("请先设置回测配置")

        logger.info(f"开始回测，股票池：{len(stock_pool) if stock_pool else '全部 A 股'}只股票")

        # 初始化
        self.positions.clear()
        self.trades.clear()
        self.capital = self.config.initial_capital
        self.capital_curve = [self.capital]
        self.daily_values = []

        # 生成交易日历
        trading_days = self._generate_trading_days()
        logger.info(f"交易日历：{len(trading_days)}天")

        # 逐日回测
        for i, date in enumerate(trading_days):
            logger.debug(f"回测第 {i+1}/{len(trading_days)} 天：{date}")

            # 1. 更新持仓股票价格
            self._update_positions(date)

            # 2. 检查止盈止损
            self._check_stop_loss_take_profit(date)

            # 3. 执行选股策略
            if i < len(trading_days) - self.config.holding_period:  # 留出不卖出的天数
                signals = self._generate_signals(conditions, stock_pool, date)

                # 4. 执行买入
                self._execute_buy(signals, date)

            # 5. 检查持仓到期卖出
            self._check_holding_period(date)

            # 6. 记录当日资金
            total_value = self._calculate_total_value(date)
            self.capital_curve.append(total_value)
            self.daily_values.append({
                "date": date,
                "capital": total_value,
                "positions": len(self.positions),
                "trades": len(self.trades)
            })

        # 计算回测结果
        result = self._calculate_result()

        logger.info(f"回测完成：总收益率 {result.total_return:.2%}, 夏普比率 {result.sharpe_ratio:.2f}")
        return result

    def _generate_trading_days(self) -> List[str]:
        """生成交易日历"""
        start = pd.to_datetime(self.config.start_date)
        end = pd.to_datetime(self.config.end_date)

        # 生成日期范围
        all_days = pd.date_range(start=start, end=end, freq='B')  # 工作日

        # 转换为字符串
        trading_days = [day.strftime('%Y-%m-%d') for day in all_days]

        return trading_days

    def _get_historical_data(self, stock_code: str, end_date: str, days: int = 60) -> Optional[pd.DataFrame]:
        """获取历史 K 线数据"""
        if not self.data_provider:
            return None

        try:
            # 计算开始日期
            end_dt = pd.to_datetime(end_date)
            start_dt = end_dt - timedelta(days=days * 2)  # 多获取一些数据用于计算指标

            result = self.data_provider.get_market_data(
                stock_list=[stock_code],
                period="1d",
                start_time=start_dt.strftime('%Y-%m-%d'),
                end_time=end_dt.strftime('%Y-%m-%d'),
                count=days
            )

            if not result or stock_code not in result:
                return None

            df = pd.DataFrame(result[stock_code])
            return df

        except Exception as e:
            logger.error(f"获取历史数据失败 {stock_code}: {e}")
            return None

    def _generate_signals(self, conditions: List[StockCondition], stock_pool: List[str], date: str) -> List[str]:
        """
        生成选股信号

        Args:
            conditions: 选股条件
            stock_pool: 股票池
            date: 当前日期

        Returns:
            满足条件的股票代码列表
        """
        signals = []

        if not stock_pool:
            # 默认使用一个测试股票池
            stock_pool = ['600519.SH', '000858.SZ', '002415.SZ', '601318.SH', '600036.SH']

        for stock_code in stock_pool[:20]:  # 限制数量以提高回测速度
            try:
                df = self._get_historical_data(stock_code, date, days=60)
                if df is None or df.empty:
                    continue

                # 检查是否满足所有条件
                all_matched = True
                for condition in conditions:
                    if not self._check_condition_on_df(df, condition):
                        all_matched = False
                        break

                if all_matched:
                    signals.append(stock_code)

            except Exception as e:
                logger.error(f"检查信号失败 {stock_code}: {e}")
                continue

        logger.debug(f"日期 {date} 生成信号：{len(signals)}只股票")
        return signals

    def _check_condition_on_df(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """在 DataFrame 上检查条件"""
        screener = StockScreener()
        return screener._check_single_condition(df, condition)

    def _update_positions(self, date: str):
        """更新持仓股票价格"""
        for stock_code in list(self.positions.keys()):
            try:
                # 获取最新价格
                data = self._get_historical_data(stock_code, date, days=1)
                if data is None or data.empty:
                    continue

                current_price = data['Close'].iloc[-1]
                position = self.positions[stock_code]

                # 更新持仓信息
                position.current_price = current_price
                position.market_value = current_price * position.volume
                position.profit_loss = (current_price - position.cost_price) * position.volume
                position.profit_rate = (current_price - position.cost_price) / position.cost_price

            except Exception as e:
                logger.error(f"更新持仓失败 {stock_code}: {e}")

    def _check_stop_loss_take_profit(self, date: str):
        """检查止盈止损"""
        for stock_code in list(self.positions.keys()):
            position = self.positions[stock_code]

            # 检查止损
            if position.profit_rate <= -self.config.stop_loss:
                self._execute_sell(stock_code, date, reason="止损")
                logger.info(f"触发止损：{stock_code}, 盈亏率 {position.profit_rate:.2%}")

            # 检查止盈
            elif position.profit_rate >= self.config.take_profit:
                self._execute_sell(stock_code, date, reason="止盈")
                logger.info(f"触发止盈：{stock_code}, 盈亏率 {position.profit_rate:.2%}")

    def _check_holding_period(self, date: str):
        """检查持仓到期"""
        for stock_code in list(self.positions.keys()):
            position = self.positions[stock_code]

            # 计算持仓天数
            buy_date = pd.to_datetime(position.buy_date)
            current_date = pd.to_datetime(date)
            holding_days = (current_date - buy_date).days

            if holding_days >= self.config.holding_period:
                self._execute_sell(stock_code, date, reason=f"持仓到期 ({holding_days}天)")

    def _execute_buy(self, signals: List[str], date: str):
        """执行买入"""
        # 计算可用资金
        current_value = sum(p.market_value for p in self.positions.values())
        total_value = self.capital + current_value
        available_cash = self.capital

        for stock_code in signals:
            # 检查是否已持仓
            if stock_code in self.positions:
                continue

            # 检查最大持仓数
            if len(self.positions) >= self.config.max_positions:
                break

            # 计算买入金额
            buy_amount = total_value * self.config.position_size

            if buy_amount > available_cash:
                continue

            try:
                # 获取最新价格
                data = self._get_historical_data(stock_code, date, days=1)
                if data is None or data.empty:
                    continue

                price = data['Close'].iloc[-1]

                # 考虑滑点
                exec_price = price * (1 + self.config.slippage)

                # 计算数量（100 股的整数倍）
                volume = int(buy_amount / exec_price / 100) * 100
                if volume < 100:
                    continue

                # 计算成本
                amount = volume * exec_price
                commission = max(amount * self.config.commission_rate, 5)  # 最低 5 元
                slippage_cost = volume * exec_price * self.config.slippage
                total_cost = amount + commission + slippage_cost

                if total_cost > available_cash:
                    continue

                # 更新资金
                self.capital -= total_cost

                # 创建持仓
                position = Position(
                    stock_code=stock_code,
                    stock_name="",
                    volume=volume,
                    cost_price=exec_price,
                    current_price=exec_price,
                    market_value=volume * exec_price,
                    profit_loss=0,
                    profit_rate=0,
                    buy_date=date,
                    buy_price=exec_price
                )
                self.positions[stock_code] = position

                # 记录交易
                trade = Trade(
                    stock_code=stock_code,
                    stock_name="",
                    direction="buy",
                    price=exec_price,
                    volume=volume,
                    amount=amount,
                    commission=commission,
                    stamp_duty=0,
                    slippage_cost=slippage_cost,
                    timestamp=date,
                    reason="选股信号"
                )
                self.trades.append(trade)

                available_cash -= total_cost
                logger.debug(f"买入：{stock_code}, 价格 {exec_price:.2f}, 数量 {volume}")

            except Exception as e:
                logger.error(f"买入失败 {stock_code}: {e}")

    def _execute_sell(self, stock_code: str, date: str, reason: str = ""):
        """执行卖出"""
        if stock_code not in self.positions:
            return

        try:
            position = self.positions[stock_code]

            # 获取最新价格
            data = self._get_historical_data(stock_code, date, days=1)
            if data is None or data.empty:
                price = position.current_price
            else:
                price = data['Close'].iloc[-1]

            # 考虑滑点
            exec_price = price * (1 - self.config.slippage)

            # 计算卖出金额
            amount = position.volume * exec_price

            # 计算费用
            commission = max(amount * self.config.commission_rate, 5)
            stamp_duty = amount * self.config.stamp_duty_rate  # 仅卖出收取
            slippage_cost = position.volume * exec_price * self.config.slippage

            # 更新资金
            self.capital += amount - commission - stamp_duty - slippage_cost

            # 记录交易
            trade = Trade(
                stock_code=stock_code,
                stock_name=position.stock_name,
                direction="sell",
                price=exec_price,
                volume=position.volume,
                amount=amount,
                commission=commission,
                stamp_duty=stamp_duty,
                slippage_cost=slippage_cost,
                timestamp=date,
                reason=reason
            )
            self.trades.append(trade)

            # 移除持仓
            del self.positions[stock_code]

            logger.debug(f"卖出：{stock_code}, 价格 {exec_price:.2f}, 盈亏 {position.profit_rate:.2%}")

        except Exception as e:
            logger.error(f"卖出失败 {stock_code}: {e}")

    def _calculate_total_value(self, date: str) -> float:
        """计算总资产"""
        # 更新持仓市值
        self._update_positions(date)

        # 总资产 = 现金 + 持仓市值
        position_value = sum(p.market_value for p in self.positions.values())
        return self.capital + position_value

    def _calculate_result(self) -> BacktestResult:
        """计算回测结果"""
        if not self.capital_curve:
            return BacktestResult(
                start_date=self.config.start_date,
                end_date=self.config.end_date,
                initial_capital=self.config.initial_capital,
                final_capital=self.config.initial_capital,
                total_return=0,
                annualized_return=0,
                benchmark_return=0,
                alpha=0,
                max_drawdown=0,
                max_drawdown_duration=0,
                volatility=0,
                sharpe_ratio=0,
                sortino_ratio=0,
                calmar_ratio=0,
                total_trades=0,
                win_rate=0,
                avg_win=0,
                avg_loss=0,
                profit_factor=0,
                avg_holding_period=0
            )

        # 基本指标
        final_capital = self.capital_curve[-1]
        total_return = (final_capital - self.config.initial_capital) / self.config.initial_capital

        # 计算年化收益
        days = (pd.to_datetime(self.config.end_date) - pd.to_datetime(self.config.start_date)).days
        annualized_return = (1 + total_return) ** (365 / days) - 1 if days > 0 else 0

        # 计算资金曲线和日收益
        capital_series = pd.Series(self.capital_curve)
        daily_returns = capital_series.pct_change().dropna().tolist()

        # 计算最大回撤和回撤持续期
        max_drawdown, max_drawdown_duration = self._calculate_max_drawdown_with_duration()

        # 计算波动率
        volatility = np.std(daily_returns) * np.sqrt(252) if daily_returns else 0

        # 计算夏普比率（假设无风险利率为 3%）
        risk_free_rate = 0.03
        sharpe_ratio = (annualized_return - risk_free_rate) / volatility if volatility > 0 else 0

        # 计算索提诺比率（只考虑下行波动）
        sortino_ratio = self._calculate_sortino_ratio(daily_returns, annualized_return, risk_free_rate)

        # 计算卡玛比率
        calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0

        # 计算交易统计
        total_trades = len(self.trades)
        sell_trades = [t for t in self.trades if t.direction == "sell"]

        # 计算盈亏（通过比较买卖价格）
        trade_pnl = self._calculate_trade_pnl(sell_trades)
        profitable_trades = [t for t, pnl in trade_pnl if pnl > 0]
        loss_trades = [t for t, pnl in trade_pnl if pnl <= 0]

        # 胜率
        win_rate = len(profitable_trades) / len(sell_trades) if sell_trades else 0

        # 平均盈亏
        if profitable_trades:
            avg_win = np.mean([pnl for t, pnl in trade_pnl if pnl > 0])
        else:
            avg_win = 0

        if loss_trades:
            avg_loss = abs(np.mean([pnl for t, pnl in trade_pnl if pnl <= 0]))
        else:
            avg_loss = 0

        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else float('inf') if avg_win > 0 else 0

        # 平均持仓周期
        avg_holding_period = self._calculate_avg_holding_period(sell_trades)

        # 创建结果
        result = BacktestResult(
            start_date=self.config.start_date,
            end_date=self.config.end_date,
            initial_capital=self.config.initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            annualized_return=annualized_return,
            benchmark_return=0,  # TODO: 获取基准指数数据
            alpha=annualized_return,  # 简化处理
            max_drawdown=max_drawdown,
            max_drawdown_duration=max_drawdown_duration,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            total_trades=total_trades,
            win_rate=win_rate,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            avg_holding_period=avg_holding_period,
            capital_curve=self.capital_curve,
            daily_returns=daily_returns,
            trades=self.trades
        )

        return result

    def _calculate_sortino_ratio(self, daily_returns: List[float], annualized_return: float, risk_free_rate: float) -> float:
        """
        计算索提诺比率（只考虑下行波动率）

        Args:
            daily_returns: 日收益率列表
            annualized_return: 年化收益率
            risk_free_rate: 无风险利率

        Returns:
            索提诺比率
        """
        if not daily_returns:
            return 0

        # 只考虑负收益（下行波动）
        downside_returns = [r for r in daily_returns if r < 0]
        if not downside_returns:
            return float('inf') if annualized_return > risk_free_rate else 0

        # 下行标准差
        downside_std = np.std(downside_returns) * np.sqrt(252)

        if downside_std == 0:
            return float('inf') if annualized_return > risk_free_rate else 0

        return (annualized_return - risk_free_rate) / downside_std

    def _calculate_max_drawdown_with_duration(self) -> Tuple[float, int]:
        """
        计算最大回撤和回撤持续期

        Returns:
            (最大回撤比例，最大回撤持续天数)
        """
        if not self.capital_curve:
            return 0, 0

        peak = self.capital_curve[0]
        peak_idx = 0
        max_dd = 0
        max_dd_start = 0
        max_dd_end = 0

        for i, value in enumerate(self.capital_curve):
            if value > peak:
                peak = value
                peak_idx = i

            drawdown = (peak - value) / peak if peak > 0 else 0

            if drawdown > max_dd:
                max_dd = drawdown
                max_dd_start = peak_idx
                max_dd_end = i

        # 计算回撤持续期
        duration = max_dd_end - max_dd_start

        return max_dd, duration

    def _calculate_trade_pnl(self, sell_trades: List[Trade]) -> List[Tuple[Trade, float]]:
        """
        计算每笔交易的盈亏

        Args:
            sell_trades: 卖出交易列表

        Returns:
            (交易记录，盈亏金额) 列表
        """
        trade_pnl = []

        for sell_trade in sell_trades:
            # 找到对应的买入交易
            buy_trades = [
                t for t in self.trades
                if t.stock_code == sell_trade.stock_code
                and t.direction == "buy"
                and t.timestamp < sell_trade.timestamp
            ]

            if not buy_trades:
                continue

            # 取最近一次买入（简化处理）
            buy_trade = max(buy_trades, key=lambda t: t.timestamp)

            # 计算盈亏
            pnl = (sell_trade.price - buy_trade.price) * sell_trade.volume
            pnl -= (sell_trade.commission + sell_trade.stamp_duty + sell_trade.slippage_cost)
            pnl -= (buy_trade.commission + buy_trade.slippage_cost)

            trade_pnl.append((sell_trade, pnl))

        return trade_pnl

    def _calculate_avg_holding_period(self, sell_trades: List[Trade]) -> float:
        """
        计算平均持仓周期

        Args:
            sell_trades: 卖出交易列表

        Returns:
            平均持仓天数
        """
        if not sell_trades:
            return 0

        holding_periods = []

        for sell_trade in sell_trades:
            # 找到对应的买入交易
            buy_trades = [
                t for t in self.trades
                if t.stock_code == sell_trade.stock_code
                and t.direction == "buy"
                and t.timestamp < sell_trade.timestamp
            ]

            if buy_trades:
                buy_trade = max(buy_trades, key=lambda t: t.timestamp)
                days = (pd.to_datetime(sell_trade.timestamp) - pd.to_datetime(buy_trade.timestamp)).days
                holding_periods.append(days)

        return np.mean(holding_periods) if holding_periods else 0

    def generate_report(self, result: BacktestResult, output_path: str = None) -> str:
        """
        生成 HTML 回测报告

        Args:
            result: 回测结果
            output_path: 输出路径，默认生成到 reports/backtest_report_YYYYMMDD.html

        Returns:
            报告文件路径
        """
        try:
            from jinja2 import Template
            has_jinja2 = True
        except ImportError:
            logger.warning("jinja2 未安装，使用基础 HTML 模板")
            Template = None
            has_jinja2 = False

        import os
        from datetime import datetime

        # 创建 reports 目录
        reports_dir = os.path.dirname(output_path) if output_path else "reports"
        if reports_dir:
            os.makedirs(reports_dir, exist_ok=True)

        # 生成默认输出路径
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/backtest_report_{timestamp}.html"

        # 准备报告数据
        report_data = {
            "title": "策略回测报告",
            "generate_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "config": self.config,
            "result": result,
            "summary_metrics": {
                "总收益率": f"{result.total_return:.2%}",
                "年化收益率": f"{result.annualized_return:.2%}",
                "最大回撤": f"{result.max_drawdown:.2%}",
                "夏普比率": f"{result.sharpe_ratio:.2f}",
                "索提诺比率": f"{result.sortino_ratio:.2f}",
                "卡玛比率": f"{result.calmar_ratio:.2f}",
                "胜率": f"{result.win_rate:.2%}",
                "盈亏比": f"{result.profit_factor:.2f}",
                "总交易次数": result.total_trades,
                "平均持仓周期": f"{result.avg_holding_period:.1f}天"
            }
        }

        # 使用 Jinja2 模板或基础模板
        if has_jinja2 and Template:
            html_content = self._generate_jinja_report(report_data)
        else:
            html_content = self._generate_basic_report(report_data)

        # 保存报告
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"回测报告已保存至：{output_path}")
        return output_path

    def _generate_jinja_report(self, data: Dict) -> str:
        """使用 Jinja2 生成报告"""
        from jinja2 import Template

        template_str = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{{ title }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }
        h2 { color: #555; margin-top: 30px; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }
        .metric-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px; border-radius: 8px; }
        .metric-card h3 { margin: 0; font-size: 14px; opacity: 0.9; }
        .metric-card p { margin: 10px 0 0; font-size: 24px; font-weight: bold; }
        .positive { color: #28a745; }
        .negative { color: #dc3545; }
        table { width: 100%; border-collapse: collapse; margin: 15px 0; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #f8f9fa; font-weight: 600; }
        tr:hover { background: #f5f5f5; }
        .config-section { background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0; }
        .chart-placeholder { background: #f8f9fa; border: 2px dashed #ddd; padding: 40px; text-align: center; margin: 20px 0; border-radius: 8px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>{{ title }}</h1>
        <p>生成时间：{{ generate_time }}</p>

        <div class="config-section">
            <h2>📋 回测配置</h2>
            <table>
                <tr><th>开始日期</th><td>{{ config.start_date }}</td></tr>
                <tr><th>结束日期</th><td>{{ config.end_date }}</td></tr>
                <tr><th>初始资金</th><td>¥{{ "{:,.2f}".format(config.initial_capital) }}</td></tr>
                <tr><th>最大持仓数</th><td>{{ config.max_positions }}</td></tr>
                <tr><th>持仓周期</th><td>{{ config.holding_period }}天</td></tr>
                <tr><th>止损比例</th><td>{{ "%.2f"|format(config.stop_loss * 100) }}%</td></tr>
                <tr><th>止盈比例</th><td>{{ "%.2f"|format(config.take_profit * 100) }}%</td></tr>
            </table>
        </div>

        <h2>📊 核心指标</h2>
        <div class="metrics-grid">
            {% for name, value in summary_metrics.items() %}
            <div class="metric-card">
                <h3>{{ name }}</h3>
                <p>{{ value }}</p>
            </div>
            {% endfor %}
        </div>

        <h2>💰 收益指标</h2>
        <table>
            <tr><th>总收益率</th><td class="{{ 'positive' if result.total_return > 0 else 'negative' }}">{{ "%.2f"|format(result.total_return * 100) }}%</td></tr>
            <tr><th>年化收益率</th><td class="{{ 'positive' if result.annualized_return > 0 else 'negative' }}">{{ "%.2f"|format(result.annualized_return * 100) }}%</td></tr>
            <tr><th>最大回撤</th><td class="negative">{{ "%.2f"|format(result.max_drawdown * 100) }}%</td></tr>
            <tr><th>最大回撤持续期</th><td>{{ result.max_drawdown_duration }}天</td></tr>
        </table>

        <h2>📈 风险指标</h2>
        <table>
            <tr><th>年化波动率</th><td>{{ "%.2f"|format(result.volatility * 100) }}%</td></tr>
            <tr><th>夏普比率</th><td>{{ "%.2f"|format(result.sharpe_ratio) }}</td></tr>
            <tr><th>索提诺比率</th><td>{{ "%.2f"|format(result.sortino_ratio) }}</td></tr>
            <tr><th>卡玛比率</th><td>{{ "%.2f"|format(result.calmar_ratio) }}</td></tr>
        </table>

        <h2>💼 交易统计</h2>
        <table>
            <tr><th>总交易次数</th><td>{{ result.total_trades }}</td></tr>
            <tr><th>胜率</th><td>{{ "%.2f"|format(result.win_rate * 100) }}%</td></tr>
            <tr><th>平均盈利</th><td class="positive">¥{{ "{:,.2f}".format(result.avg_win) }}</td></tr>
            <tr><th>平均亏损</th><td class="negative">¥{{ "{:,.2f}".format(result.avg_loss) }}</td></tr>
            <tr><th>盈亏比</th><td>{{ "%.2f"|format(result.profit_factor) }}</td></tr>
            <tr><th>平均持仓周期</th><td>{{ "%.1f"|format(result.avg_holding_period) }}天</td></tr>
        </table>

        <h2>📝 交易记录</h2>
        <table>
            <tr><th>时间</th><th>股票代码</th><th>方向</th><th>价格</th><th>数量</th><th>金额</th><th>原因</th></tr>
            {% for trade in result.trades[:50] %}
            <tr>
                <td>{{ trade.timestamp }}</td>
                <td>{{ trade.stock_code }}</td>
                <td>{{ "买入" if trade.direction == "buy" else "卖出" }}</td>
                <td>{{ "%.2f"|format(trade.price) }}</td>
                <td>{{ trade.volume }}</td>
                <td>¥{{ "{:,.2f}".format(trade.amount) }}</td>
                <td>{{ trade.reason }}</td>
            </tr>
            {% endfor %}
        </table>
        {% if result.trades|length > 50 %}
        <p>显示前 50 条，共 {{ result.trades|length }} 条记录</p>
        {% endif %}
    </div>
</body>
</html>
        """
        template = Template(template_str)
        return template.render(**data)

    def _generate_basic_report(self, data: Dict) -> str:
        """生成基础 HTML 报告（无 Jinja2 依赖）"""
        config = data["config"]
        result = data["result"]

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{data['title']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .positive {{ color: #28a745; }}
        .negative {{ color: #dc3545; }}
        .config-section {{ background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{data['title']}</h1>
        <p>生成时间：{data['generate_time']}</p>

        <div class="config-section">
            <h2>📋 回测配置</h2>
            <table>
                <tr><th>开始日期</th><td>{config.start_date}</td></tr>
                <tr><th>结束日期</th><td>{config.end_date}</td></tr>
                <tr><th>初始资金</th><td>¥{config.initial_capital:,.2f}</td></tr>
                <tr><th>最大持仓数</th><td>{config.max_positions}</td></tr>
                <tr><th>持仓周期</th><td>{config.holding_period}天</td></tr>
            </table>
        </div>

        <h2>📊 核心指标</h2>
        <table>
            <tr><th>总收益率</th><td class="{'positive' if result.total_return > 0 else 'negative'}">{result.total_return:.2%}</td></tr>
            <tr><th>年化收益率</th><td class="{'positive' if result.annualized_return > 0 else 'negative'}">{result.annualized_return:.2%}</td></tr>
            <tr><th>夏普比率</th><td>{result.sharpe_ratio:.2f}</td></tr>
            <tr><th>最大回撤</th><td class="negative">{result.max_drawdown:.2%}</td></tr>
            <tr><th>胜率</th><td>{result.win_rate:.2%}</td></tr>
            <tr><th>总交易次数</th><td>{result.total_trades}</td></tr>
        </table>

        <h2>📝 交易记录（前 50 条）</h2>
        <table>
            <tr><th>时间</th><th>股票代码</th><th>方向</th><th>价格</th><th>数量</th><th>原因</th></tr>
"""
        for trade in result.trades[:50]:
            direction = "买入" if trade.direction == "buy" else "卖出"
            html += f"""
            <tr>
                <td>{trade.timestamp}</td>
                <td>{trade.stock_code}</td>
                <td>{direction}</td>
                <td>{trade.price:.2f}</td>
                <td>{trade.volume}</td>
                <td>{trade.reason}</td>
            </tr>
"""

        html += """
        </table>
    </div>
</body>
</html>
"""
        return html


# ============== 便捷函数 ==============

class StrategyLibrary:
    """
    策略库
    提供多种经典交易策略模板
    """

    @staticmethod
    def dual_ma_strategy(short_period: int = 5, long_period: int = 20) -> List[StockCondition]:
        """
        双均线策略（金叉买入，死叉卖出）

        Args:
            short_period: 短期均线周期
            long_period: 长期均线周期

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.MA,
                condition=ConditionType.CROSS_ABOVE,
                value=0,
                period=short_period,
                extra_params={"cross_ma": long_period}
            )
        ]

    @staticmethod
    def macd_golden_cross() -> List[StockCondition]:
        """
        MACD 金叉策略

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.MACD,
                condition=ConditionType.CROSS_ABOVE,
                value=0,
                period=1,
                extra_params={"macd_cross": "zero_line"}  # DIF 上穿零轴
            )
        ]

    @staticmethod
    def macd_divergence() -> List[StockCondition]:
        """
        MACD 背离策略（价格创新低，MACD 未创新低）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.MACD,
                condition=ConditionType.GREATER,
                value=0,
                period=1,
                extra_params={"divergence": True}
            )
        ]

    @staticmethod
    def rsi_oversold(oversold_level: float = 20) -> List[StockCondition]:
        """
        RSI 超卖策略

        Args:
            oversold_level: 超卖水平（默认 20）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.RSI,
                condition=ConditionType.LESS,
                value=oversold_level,
                period=14
            )
        ]

    @staticmethod
    def rsi_overbought(overbought_level: float = 80) -> List[StockCondition]:
        """
        RSI 超买策略（用于卖出信号）

        Args:
            overbought_level: 超买水平（默认 80）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.RSI,
                condition=ConditionType.GREATER,
                value=overbought_level,
                period=14
            )
        ]

    @staticmethod
    def boll_breakout_upper() -> List[StockCondition]:
        """
        布林带上轨突破策略

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.PRICE,
                condition=ConditionType.CROSS_ABOVE,
                value=0,
                extra_params={"cross_boll_upper": True}
            )
        ]

    @staticmethod
    def boll_mean_reversion() -> List[StockCondition]:
        """
        布林带均值回归策略（触及下轨反弹）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.PRICE,
                condition=ConditionType.LESS,
                value=0,
                extra_params={"below_boll_lower": True}
            )
        ]

    @staticmethod
    def kdj_golden_cross() -> List[StockCondition]:
        """
        KDJ 金叉策略（K 线上穿 D 值）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.KDJ,
                condition=ConditionType.CROSS_ABOVE,
                value=0,
                period=1,
                extra_params={"kdj_cross": "d", "kdj_line": "k"}
            )
        ]

    @staticmethod
    def volume_price_confirmation() -> List[StockCondition]:
        """
        量价确认策略（放量上涨）

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.CHANGE,
                condition=ConditionType.GREATER,
                value=3.0  # 涨幅超过 3%
            ),
            StockCondition(
                indicator=IndicatorType.VOLUME,
                condition=ConditionType.GREATER,
                value=1.5,
                extra_params={"volume_ratio": "5MA"}  # 成交量是 5 日均量的 1.5 倍
            )
        ]

    @staticmethod
    def momentum_strategy(lookback_period: int = 20) -> List[StockCondition]:
        """
        动量策略（N 日涨幅排名靠前）

        Args:
            lookback_period: 回看周期

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.PRICE,
                condition=ConditionType.GREATER,
                value=10,  # N 日涨幅超过 10%
                extra_params={"momentum_period": lookback_period}
            )
        ]

    @staticmethod
    def mean_reversion_strategy(deviation: float = 2.0) -> List[StockCondition]:
        """
        均值回归策略（偏离均线过远）

        Args:
            deviation: 标准差倍数

        Returns:
            选股条件列表
        """
        return [
            StockCondition(
                indicator=IndicatorType.PRICE,
                condition=ConditionType.LESS,
                value=0,
                extra_params={"below_ma_by_std": (20, deviation)}  # 低于 20 日均线 2 个标准差
            )
        ]


def quick_backtest(
    strategy: str,
    start_date: str,
    end_date: str,
    data_provider: TdxConnector = None,
    initial_capital: float = 100000.0
) -> BacktestResult:
    """
    快速回测预定义策略

    Args:
        strategy: 策略名称 (golden_cross, low_kdj, high_rsi, volume_surge, etc.)
        start_date: 开始日期
        end_date: 结束日期
        data_provider: 数据提供者
        initial_capital: 初始资金

    Returns:
        回测结果
    """
    # 获取策略条件
    if strategy == "golden_cross":
        conditions = PredefinedStrategies.golden_cross()
    elif strategy == "low_kdj":
        conditions = PredefinedStrategies.low_kdj()
    elif strategy == "high_rsi":
        conditions = PredefinedStrategies.high_rsi()
    elif strategy == "volume_surge":
        conditions = PredefinedStrategies.volume_surge()
    elif strategy == "continuous_increase":
        conditions = PredefinedStrategies.continuous_increase()
    elif strategy == "boll_breakout":
        conditions = PredefinedStrategies.boll_breakout()
    # 新增策略
    elif strategy == "dual_ma":
        conditions = StrategyLibrary.dual_ma_strategy()
    elif strategy == "macd_golden_cross":
        conditions = StrategyLibrary.macd_golden_cross()
    elif strategy == "rsi_oversold":
        conditions = StrategyLibrary.rsi_oversold()
    elif strategy == "kdj_golden_cross":
        conditions = StrategyLibrary.kdj_golden_cross()
    elif strategy == "volume_price_confirmation":
        conditions = StrategyLibrary.volume_price_confirmation()
    elif strategy == "momentum":
        conditions = StrategyLibrary.momentum_strategy()
    elif strategy == "boll_mean_reversion":
        conditions = StrategyLibrary.boll_mean_reversion()
    else:
        raise ValueError(f"未知策略：{strategy}")

    # 创建回测器
    backtester = Backtester(data_provider)

    # 设置配置
    config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital
    )
    backtester.set_config(config)

    # 执行回测
    result = backtester.run_backtest(conditions)

    return result
