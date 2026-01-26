"""
績效儀表板 - 系統總覽
"""
import streamlit as st
import pandas as pd
import numpy as np
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.data_loader import get_loader, get_data_summary, load_benchmark, get_active_stocks
from core.risk import RiskAnalyzer
from app.components.sidebar import render_sidebar_mini

st.set_page_config(page_title='儀表板', page_icon='📊', layout='wide')

# 渲染側邊欄
render_sidebar_mini(current_page='dashboard')

st.title('📊 績效儀表板')
st.markdown('系統總覽與關鍵指標')
st.markdown('---')

# 載入數據
@st.cache_data(ttl=3600, show_spinner='載入數據中...')
def load_dashboard_data():
    loader = get_loader()
    return {
        'close': loader.get('close'),
        'benchmark': loader.get_benchmark(),
        'stock_info': loader.get_stock_info(),
    }

# 載入投資組合
PORTFOLIO_FILE = Path(__file__).parent.parent.parent / 'data' / 'portfolios.json'

def load_portfolios():
    if PORTFOLIO_FILE.exists():
        with open(PORTFOLIO_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

# 載入選股結果
SCREENING_FILE = Path(__file__).parent.parent.parent / 'data' / 'latest_screening.json'

def load_latest_screening():
    if SCREENING_FILE.exists():
        with open(SCREENING_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

# 載入警報
ALERTS_FILE = Path(__file__).parent.parent.parent / 'data' / 'alerts.json'

def load_alerts():
    if ALERTS_FILE.exists():
        with open(ALERTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'alerts': []}

try:
    data = load_dashboard_data()
    close = data['close']
    benchmark = data['benchmark']
    stock_info = data['stock_info']
except Exception as e:
    st.error(f'載入數據失敗: {e}')
    st.stop()

portfolios = load_portfolios()
latest_screening = load_latest_screening()
alerts_data = load_alerts()

# ========== 第一行：關鍵指標卡片 ==========
st.markdown('### 📈 關鍵指標')

col1, col2, col3, col4 = st.columns(4)

# 大盤指數
with col1:
    if len(benchmark) > 0:
        latest_benchmark = benchmark.iloc[-1]
        prev_benchmark = benchmark.iloc[-2] if len(benchmark) > 1 else latest_benchmark
        benchmark_change = ((latest_benchmark / prev_benchmark) - 1) * 100

        st.metric(
            '大盤指數',
            f'{latest_benchmark:,.0f}',
            f'{benchmark_change:+.2f}%',
            delta_color='normal'
        )

# 投資組合市值
with col2:
    total_portfolio_value = 0
    total_portfolio_cost = 0

    for portfolio_name, portfolio in portfolios.items():
        for holding in portfolio.get('holdings', []):
            stock_id = holding['stock_id']
            shares = holding['shares']
            cost_price = holding['cost_price']

            if stock_id in close.columns:
                latest_price = close[stock_id].dropna().iloc[-1]
                total_portfolio_value += shares * latest_price
                total_portfolio_cost += shares * cost_price

    if total_portfolio_cost > 0:
        portfolio_pnl_pct = (total_portfolio_value / total_portfolio_cost - 1) * 100
        st.metric(
            '投資組合市值',
            f'{total_portfolio_value:,.0f}',
            f'{portfolio_pnl_pct:+.2f}%',
            delta_color='normal'
        )
    else:
        st.metric('投資組合市值', '尚無持股', '')

# 本月報酬
with col3:
    if len(benchmark) > 20:
        month_start = benchmark.iloc[-20]
        month_return = ((latest_benchmark / month_start) - 1) * 100
        st.metric(
            '大盤月報酬',
            f'{month_return:+.2f}%',
            '近20交易日'
        )
    else:
        st.metric('大盤月報酬', '-', '')

# 最新選股
with col4:
    if latest_screening:
        screening_count = latest_screening.get('count', 0)
        screening_date = latest_screening.get('date', '')[:10]
        st.metric(
            '最新選股',
            f'{screening_count} 檔',
            f'{screening_date}'
        )
    else:
        st.metric('最新選股', '尚未執行', '')

st.markdown('---')

# ========== 第二行：圖表區 ==========
chart_col, info_col = st.columns([2, 1])

with chart_col:
    st.markdown('### 📉 大盤走勢')

    import plotly.graph_objects as go

    # 近 60 日大盤走勢
    recent_benchmark = benchmark.tail(60)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=recent_benchmark.index,
        y=recent_benchmark.values,
        mode='lines',
        name='大盤指數',
        line=dict(color='#1f77b4', width=2),
        fill='tozeroy',
        fillcolor='rgba(31, 119, 180, 0.1)'
    ))

    # 添加移動平均線
    ma20 = recent_benchmark.rolling(20).mean()
    fig.add_trace(go.Scatter(
        x=ma20.index,
        y=ma20.values,
        mode='lines',
        name='MA20',
        line=dict(color='orange', width=1, dash='dash'),
    ))

    fig.update_layout(
        title='大盤近 60 日走勢',
        xaxis_title='',
        yaxis_title='指數',
        height=350,
        margin=dict(l=0, r=0, t=40, b=0),
        hovermode='x unified',
        showlegend=True,
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        )
    )

    st.plotly_chart(fig, use_container_width=True)

with info_col:
    st.markdown('### 📋 快速資訊')

    # 數據摘要
    try:
        summary = get_data_summary()
        st.markdown(f'''
        **系統數據**
        - 活躍股票: {summary.get('total_stocks', '-')} 檔
        - 交易日數: {summary.get('total_days', '-')} 天
        - 數據範圍: {summary.get('date_range', '-').split(' ~ ')[1] if '~' in summary.get('date_range', '') else '-'}
        ''')
    except:
        pass

    st.markdown('---')

    # 投資組合摘要
    st.markdown('**投資組合**')
    if portfolios:
        for name, portfolio in list(portfolios.items())[:3]:
            holdings_count = len(portfolio.get('holdings', []))
            st.markdown(f'- {name}: {holdings_count} 檔持股')
    else:
        st.markdown('- 尚未建立投資組合')

    st.markdown('---')

    # 警報摘要
    st.markdown('**警報狀態**')
    active_alerts = [a for a in alerts_data.get('alerts', []) if a.get('enabled', False)]
    triggered_alerts = [a for a in active_alerts if a.get('triggered', False)]
    st.markdown(f'- 啟用中: {len(active_alerts)} 個')
    st.markdown(f'- 已觸發: {len(triggered_alerts)} 個')

st.markdown('---')

# ========== 第三行：持股損益 + 最新選股 ==========
holdings_col, screening_col = st.columns(2)

with holdings_col:
    st.markdown('### 💰 持股損益排行')

    all_holdings = []
    for portfolio_name, portfolio in portfolios.items():
        for holding in portfolio.get('holdings', []):
            stock_id = holding['stock_id']
            shares = holding['shares']
            cost_price = holding['cost_price']

            if stock_id in close.columns:
                latest_price = close[stock_id].dropna().iloc[-1]
                pnl = (latest_price - cost_price) * shares
                pnl_pct = (latest_price / cost_price - 1) * 100

                info = stock_info[stock_info['stock_id'] == stock_id]
                name = info['name'].values[0] if len(info) > 0 else stock_id

                all_holdings.append({
                    '股票': f'{stock_id} {name}',
                    '損益': pnl,
                    '報酬率': pnl_pct,
                    '組合': portfolio_name,
                })

    if all_holdings:
        holdings_df = pd.DataFrame(all_holdings)
        holdings_df = holdings_df.sort_values('損益', ascending=False)

        # 格式化顯示
        display_df = holdings_df.head(10).copy()
        display_df['損益'] = display_df['損益'].apply(lambda x: f'{x:+,.0f}')
        display_df['報酬率'] = display_df['報酬率'].apply(lambda x: f'{x:+.2f}%')

        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info('尚無持股資料')

with screening_col:
    st.markdown('### 🔍 最新選股結果')

    if latest_screening and latest_screening.get('stocks'):
        screening_stocks = latest_screening['stocks'][:10]
        screening_df_data = []

        for stock_id in screening_stocks:
            info = stock_info[stock_info['stock_id'] == stock_id]
            name = info['name'].values[0] if len(info) > 0 else ''
            category = info['category'].values[0] if len(info) > 0 else ''

            if stock_id in close.columns:
                latest_price = close[stock_id].dropna().iloc[-1]
            else:
                latest_price = 0

            screening_df_data.append({
                '代號': stock_id,
                '名稱': name,
                '產業': category,
                '現價': f'{latest_price:.2f}',
            })

        st.dataframe(pd.DataFrame(screening_df_data), use_container_width=True, hide_index=True)
        st.caption(f"策略: {latest_screening.get('strategy', '-')} | 日期: {latest_screening.get('date', '-')[:10]}")
    else:
        st.info('尚未執行選股，請前往「選股篩選」頁面')

st.markdown('---')

# ========== 第四行：市場熱度 ==========
st.markdown('### 🔥 市場熱度')

# 計算各產業今日漲跌幅
col1, col2 = st.columns(2)

with col1:
    st.markdown('**今日強勢產業 TOP 5**')

    try:
        # 計算產業漲跌幅
        industry_returns = {}

        for _, row in stock_info.iterrows():
            stock_id = row['stock_id']
            category = row['category']

            if stock_id in close.columns and category:
                stock_close = close[stock_id].dropna()
                if len(stock_close) >= 2:
                    daily_return = (stock_close.iloc[-1] / stock_close.iloc[-2] - 1) * 100

                    if category not in industry_returns:
                        industry_returns[category] = []
                    industry_returns[category].append(daily_return)

        # 計算產業平均報酬
        industry_avg = {k: np.mean(v) for k, v in industry_returns.items() if len(v) >= 3}

        # 排序
        sorted_industries = sorted(industry_avg.items(), key=lambda x: x[1], reverse=True)

        top_industries = sorted_industries[:5]
        for i, (industry, ret) in enumerate(top_industries, 1):
            color = '🟢' if ret > 0 else '🔴'
            st.markdown(f'{i}. {color} **{industry}**: {ret:+.2f}%')

    except Exception as e:
        st.error(f'計算產業漲跌幅失敗: {e}')

with col2:
    st.markdown('**今日弱勢產業 TOP 5**')

    try:
        bottom_industries = sorted_industries[-5:][::-1]
        for i, (industry, ret) in enumerate(bottom_industries, 1):
            color = '🟢' if ret > 0 else '🔴'
            st.markdown(f'{i}. {color} **{industry}**: {ret:+.2f}%')
    except:
        pass

st.markdown('---')

# ========== 快速操作 ==========
st.markdown('### ⚡ 快速操作')

btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)

with btn_col1:
    if st.button('🔍 執行選股', use_container_width=True):
        st.switch_page('pages/1_選股篩選.py')

with btn_col2:
    if st.button('📊 回測分析', use_container_width=True):
        st.switch_page('pages/2_回測分析.py')

with btn_col3:
    if st.button('💼 投資組合', use_container_width=True):
        st.switch_page('pages/8_投資組合.py')

with btn_col4:
    if st.button('⚙️ 系統設定', use_container_width=True):
        st.switch_page('pages/9_系統設定.py')
