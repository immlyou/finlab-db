"""
台股分析系統 - Streamlit 主程式
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

# 設定路徑
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import STREAMLIT_CONFIG
from core.data_loader import get_loader, get_data_summary, load_data, load_benchmark, get_active_stocks
from app.components.charts import create_portfolio_chart
from app.components.sidebar import render_sidebar

# 頁面設定
st.set_page_config(
    page_title=STREAMLIT_CONFIG['page_title'],
    page_icon=STREAMLIT_CONFIG['page_icon'],
    layout=STREAMLIT_CONFIG['layout'],
)

# 標題
st.title('台股分析與選股策略系統')
st.markdown('---')

# 渲染側邊欄
render_sidebar(current_page='home')

# 主頁內容
col1, col2 = st.columns(2)

with col1:
    st.subheader('市場概覽')

    try:
        # 取得加權指數 (TAIEX)
        from core.twse_api import get_taiex
        taiex_index, taiex_change, taiex_date = get_taiex()

        # 載入大盤數據 (用於走勢圖)
        benchmark = load_benchmark()

        # 顯示加權指數
        if taiex_index:
            st.metric(
                '加權指數',
                f'{taiex_index:,.2f}',
                f'{taiex_change:+.2f}%' if taiex_change else None,
                help='發行量加權股價指數 (TAIEX)'
            )
        else:
            st.metric('加權指數', '載入中...', help='發行量加權股價指數 (TAIEX)')

        # 近期走勢
        if len(benchmark) > 0:
            recent_benchmark = benchmark.tail(60)
            fig = create_portfolio_chart(
                recent_benchmark,
                title='大盤近60日走勢'
            )
            st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        st.error(f'載入大盤數據時發生錯誤: {e}')

with col2:
    st.subheader('快速選股')

    # 快速選股按鈕
    strategy_type = st.selectbox(
        '選擇策略',
        ['價值投資', '成長投資', '動能投資', '綜合策略']
    )

    if st.button('執行選股', type='primary'):
        with st.spinner('正在篩選股票...'):
            try:
                # 載入數據
                loader = get_loader()
                data = {
                    'close': loader.get('close'),
                    'pe_ratio': loader.get('pe_ratio'),
                    'pb_ratio': loader.get('pb_ratio'),
                    'dividend_yield': loader.get('dividend_yield'),
                    'revenue_yoy': loader.get('revenue_yoy'),
                    'revenue_mom': loader.get('revenue_mom'),
                    'volume': loader.get('volume'),
                }

                # 選擇策略
                from core.strategies import ValueStrategy, GrowthStrategy, MomentumStrategy, CompositeStrategy

                strategy_map = {
                    '價值投資': ValueStrategy(),
                    '成長投資': GrowthStrategy(),
                    '動能投資': MomentumStrategy(),
                    '綜合策略': CompositeStrategy(),
                }

                strategy = strategy_map[strategy_type]
                result = strategy.run(data)

                # 過濾掉已下市股票
                active_stocks = get_active_stocks()
                result.stocks = [s for s in result.stocks if s in active_stocks]

                # 顯示結果
                st.success(f'找到 {len(result.stocks)} 檔符合條件的股票')

                if len(result.stocks) > 0:
                    # 取得股票資訊
                    stock_info = loader.get_stock_info()

                    # 建立結果表格
                    result_data = []
                    for stock_id in result.stocks[:20]:  # 顯示前20檔
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                        category = info['category'].values[0] if len(info) > 0 else ''
                        score = result.scores.get(stock_id, 0) if result.scores is not None else 0

                        result_data.append({
                            '代號': stock_id,
                            '名稱': name,
                            '產業': category,
                            '評分': f'{score:.1f}',
                        })

                    st.dataframe(
                        pd.DataFrame(result_data),
                        use_container_width=True,
                        hide_index=True,
                    )

            except Exception as e:
                st.error(f'選股時發生錯誤: {e}')

# 最新消息/說明
st.markdown('---')
st.subheader('系統說明')

st.markdown('''
### 選股策略說明

| 策略 | 說明 | 主要指標 |
|------|------|----------|
| 價值投資 | 尋找被低估的股票 | 本益比、股價淨值比、殖利率 |
| 成長投資 | 尋找高成長股票 | 營收年增率、營收月增率 |
| 動能投資 | 尋找強勢股票 | 價格突破、成交量、RSI |
| 綜合策略 | 結合多種因子 | 價值+成長+動能加權評分 |

### 使用提示
1. 使用左側選單進入各功能頁面
2. 選股結果僅供參考，投資前請自行研究
3. 回測結果不代表未來績效
''')

# Footer
st.markdown('---')
st.caption('此系統僅供學習研究使用，不構成任何投資建議。')
