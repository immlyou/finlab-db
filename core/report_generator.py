"""
報告生成模組 - 產生 PDF 和 Excel 報告
"""
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import io

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))


class ReportGenerator:
    """
    報告生成器

    支援格式:
    - Excel (xlsx)
    - CSV
    """

    def __init__(self, output_dir: Optional[Path] = None):
        """
        初始化報告生成器

        Parameters:
        -----------
        output_dir : Path, optional
            報告輸出目錄
        """
        self.output_dir = output_dir or Path(__file__).parent.parent / 'reports'
        self.output_dir.mkdir(exist_ok=True)

    def generate_backtest_excel(self, backtest_result, filename: Optional[str] = None) -> bytes:
        """
        產生回測報告 Excel

        Parameters:
        -----------
        backtest_result : BacktestResult
            回測結果
        filename : str, optional
            輸出檔名

        Returns:
        --------
        bytes
            Excel 檔案內容
        """
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # 績效摘要
            metrics = backtest_result.metrics
            summary_data = {
                '指標': [
                    '總報酬率 (%)',
                    '年化報酬率 (%)',
                    '年化波動率 (%)',
                    'Sharpe Ratio',
                    'Sortino Ratio',
                    '最大回撤 (%)',
                    '勝率 (%)',
                    '總交易次數',
                ],
                '數值': [
                    f'{metrics.total_return:.2f}',
                    f'{metrics.annual_return:.2f}',
                    f'{metrics.volatility:.2f}',
                    f'{metrics.sharpe_ratio:.2f}',
                    f'{metrics.sortino_ratio:.2f}',
                    f'{metrics.max_drawdown:.2f}',
                    f'{metrics.win_rate:.2f}',
                    f'{metrics.total_trades}',
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='績效摘要', index=False)

            # 與大盤比較
            if backtest_result.benchmark_comparison:
                benchmark_data = {
                    '指標': list(backtest_result.benchmark_comparison.keys()),
                    '數值': [f'{v:.4f}' if isinstance(v, float) else str(v)
                            for v in backtest_result.benchmark_comparison.values()]
                }
                benchmark_df = pd.DataFrame(benchmark_data)
                benchmark_df.to_excel(writer, sheet_name='與大盤比較', index=False)

            # 交易記錄
            if not backtest_result.trades.empty:
                trades_df = backtest_result.trades.copy()
                trades_df.to_excel(writer, sheet_name='交易記錄', index=False)

            # 淨值走勢
            portfolio_df = pd.DataFrame({
                '日期': backtest_result.portfolio_values.index,
                '淨值': backtest_result.portfolio_values.values
            })
            portfolio_df.to_excel(writer, sheet_name='淨值走勢', index=False)

            # 回測設定
            config_data = {
                '設定項': list(backtest_result.config.keys()),
                '設定值': [str(v) for v in backtest_result.config.values()]
            }
            config_df = pd.DataFrame(config_data)
            config_df.to_excel(writer, sheet_name='回測設定', index=False)

        output.seek(0)
        return output.getvalue()

    def generate_screening_excel(self,
                                  stocks: List[str],
                                  scores: Optional[pd.Series],
                                  stock_info: pd.DataFrame,
                                  close: pd.DataFrame,
                                  strategy_name: str) -> bytes:
        """
        產生選股報告 Excel

        Parameters:
        -----------
        stocks : list
            選股結果股票列表
        scores : pd.Series
            股票評分
        stock_info : pd.DataFrame
            股票資訊
        close : pd.DataFrame
            收盤價數據
        strategy_name : str
            策略名稱

        Returns:
        --------
        bytes
            Excel 檔案內容
        """
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # 選股結果
            result_data = []

            for stock_id in stocks:
                info = stock_info[stock_info['stock_id'] == stock_id]
                name = info['name'].values[0] if len(info) > 0 else ''
                category = info['category'].values[0] if len(info) > 0 else ''

                # 取得股價
                if stock_id in close.columns:
                    stock_close = close[stock_id].dropna()
                    latest_price = stock_close.iloc[-1] if len(stock_close) > 0 else None

                    # 計算報酬
                    if len(stock_close) > 5:
                        week_return = (stock_close.iloc[-1] / stock_close.iloc[-5] - 1) * 100
                    else:
                        week_return = None

                    if len(stock_close) > 20:
                        month_return = (stock_close.iloc[-1] / stock_close.iloc[-20] - 1) * 100
                    else:
                        month_return = None
                else:
                    latest_price = None
                    week_return = None
                    month_return = None

                score = scores.get(stock_id, 0) if scores is not None and stock_id in scores.index else 0

                result_data.append({
                    '代號': stock_id,
                    '名稱': name,
                    '產業': category,
                    '現價': latest_price,
                    '評分': score,
                    '週報酬%': week_return,
                    '月報酬%': month_return,
                })

            result_df = pd.DataFrame(result_data)
            result_df.to_excel(writer, sheet_name='選股結果', index=False)

            # 報告資訊
            info_data = {
                '項目': ['策略名稱', '選股數量', '報告日期'],
                '內容': [strategy_name, len(stocks), datetime.now().strftime('%Y-%m-%d %H:%M')]
            }
            info_df = pd.DataFrame(info_data)
            info_df.to_excel(writer, sheet_name='報告資訊', index=False)

            # 產業分布
            if len(result_df) > 0:
                industry_counts = result_df['產業'].value_counts().reset_index()
                industry_counts.columns = ['產業', '數量']
                industry_counts.to_excel(writer, sheet_name='產業分布', index=False)

        output.seek(0)
        return output.getvalue()

    def generate_portfolio_excel(self,
                                  holdings: List[Dict],
                                  stock_info: pd.DataFrame,
                                  close: pd.DataFrame,
                                  portfolio_name: str) -> bytes:
        """
        產生投資組合報告 Excel

        Parameters:
        -----------
        holdings : list
            持股列表
        stock_info : pd.DataFrame
            股票資訊
        close : pd.DataFrame
            收盤價數據
        portfolio_name : str
            投資組合名稱

        Returns:
        --------
        bytes
            Excel 檔案內容
        """
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # 持股明細
            holdings_data = []
            total_cost = 0
            total_value = 0

            for holding in holdings:
                stock_id = holding['stock_id']
                shares = holding['shares']
                cost_price = holding['cost_price']
                buy_date = holding.get('buy_date', '')

                info = stock_info[stock_info['stock_id'] == stock_id]
                name = info['name'].values[0] if len(info) > 0 else ''
                category = info['category'].values[0] if len(info) > 0 else ''

                if stock_id in close.columns:
                    latest_price = close[stock_id].dropna().iloc[-1]
                else:
                    latest_price = cost_price

                cost_total = shares * cost_price
                value_total = shares * latest_price
                pnl = value_total - cost_total
                pnl_pct = (latest_price / cost_price - 1) * 100

                total_cost += cost_total
                total_value += value_total

                holdings_data.append({
                    '代號': stock_id,
                    '名稱': name,
                    '產業': category,
                    '股數': shares,
                    '成本價': cost_price,
                    '現價': latest_price,
                    '成本': cost_total,
                    '市值': value_total,
                    '損益': pnl,
                    '報酬率%': pnl_pct,
                    '買入日期': buy_date,
                })

            holdings_df = pd.DataFrame(holdings_data)
            holdings_df.to_excel(writer, sheet_name='持股明細', index=False)

            # 投資組合摘要
            total_pnl = total_value - total_cost
            total_pnl_pct = (total_value / total_cost - 1) * 100 if total_cost > 0 else 0

            summary_data = {
                '項目': ['投資組合名稱', '總成本', '總市值', '總損益', '總報酬率%', '持股檔數', '報告日期'],
                '數值': [
                    portfolio_name,
                    f'{total_cost:,.0f}',
                    f'{total_value:,.0f}',
                    f'{total_pnl:+,.0f}',
                    f'{total_pnl_pct:+.2f}',
                    str(len(holdings)),
                    datetime.now().strftime('%Y-%m-%d %H:%M'),
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='投資組合摘要', index=False)

        output.seek(0)
        return output.getvalue()


def generate_backtest_report(backtest_result, format: str = 'excel') -> bytes:
    """
    快速產生回測報告

    Parameters:
    -----------
    backtest_result : BacktestResult
        回測結果
    format : str
        輸出格式 ('excel' 或 'csv')

    Returns:
    --------
    bytes
        報告檔案內容
    """
    generator = ReportGenerator()

    if format == 'excel':
        return generator.generate_backtest_excel(backtest_result)
    else:
        # CSV 格式
        output = io.StringIO()
        backtest_result.trades.to_csv(output, index=False)
        return output.getvalue().encode('utf-8-sig')
