"""
每日晨報頁面 - 新聞掃描與開盤提醒
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.data_loader import get_loader, get_active_stocks
from core.news_scanner import NewsScanner, RSS_FEEDS
from core.social_scanner import XScanner
from core.ptt_scanner import PTTScanner
from core.dcard_scanner import DcardScanner
from app.components.sidebar import render_sidebar_mini

st.set_page_config(page_title='每日晨報', page_icon='📰', layout='wide')

# 渲染側邊欄
render_sidebar_mini(current_page='morning_report')

st.title('📰 每日晨報')
st.markdown('開盤前新聞掃描，掌握利多利空訊息')
st.markdown('---')

# 載入股票資訊
@st.cache_data(ttl=3600)
def load_stock_info():
    loader = get_loader()
    return loader.get_stock_info()

try:
    stock_info = load_stock_info()
except Exception as e:
    st.error(f'載入股票資訊失敗: {e}')
    stock_info = None

# 初始化新聞掃描器 (不使用 cache_resource 以便更新)
def get_scanner():
    return NewsScanner(stock_info)

# 使用 session_state 儲存 scanner
if 'news_scanner' not in st.session_state:
    st.session_state.news_scanner = get_scanner()
    # 嘗試載入快取
    st.session_state.news_scanner.load_cache()

scanner = st.session_state.news_scanner

# 初始化社群掃描器
def get_x_scanner():
    return XScanner()

def get_ptt_scanner():
    return PTTScanner()

def get_dcard_scanner():
    return DcardScanner()

if 'x_scanner' not in st.session_state:
    st.session_state.x_scanner = get_x_scanner()
    st.session_state.x_scanner.load_cache()

if 'ptt_scanner' not in st.session_state:
    st.session_state.ptt_scanner = get_ptt_scanner()
    st.session_state.ptt_scanner.load_cache()

if 'dcard_scanner' not in st.session_state:
    st.session_state.dcard_scanner = get_dcard_scanner()
    st.session_state.dcard_scanner.load_cache()

x_scanner = st.session_state.x_scanner
ptt_scanner = st.session_state.ptt_scanner
dcard_scanner = st.session_state.dcard_scanner

# Tab 選擇
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(['📊 晨報總覽', '🔥 熱門股票', '🔀 交叉比對', '📋 新聞列表', '💬 社群討論', '⚙️ 設定'])

# ========== 晨報總覽 ==========
with tab1:
    st.markdown('### 今日晨報')

    col1, col2 = st.columns([3, 1])

    with col2:
        if st.button('🔄 更新新聞', type='primary', use_container_width=True):
            with st.spinner('正在抓取新聞...'):
                try:
                    news_list = scanner.fetch_all_feeds()
                    st.success(f'新聞已更新！共取得 {len(news_list)} 則新聞')
                    st.rerun()
                except Exception as e:
                    st.error(f'抓取新聞失敗: {e}')

    if scanner.news_cache:
        # 產生晨報 (不重新抓取，使用現有快取)
        report = scanner.generate_morning_report(refresh=False)

        # 摘要指標
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric('📰 新聞總數', report['summary']['total_news'])

        with col2:
            st.metric(
                '📈 利多新聞',
                report['summary']['positive_count'],
                delta=None,
                delta_color='normal'
            )

        with col3:
            st.metric(
                '📉 利空新聞',
                report['summary']['negative_count'],
                delta=None,
                delta_color='inverse'
            )

        with col4:
            hot_count = len(report['hot_stocks'])
            st.metric('🔥 熱門股票', hot_count)

        st.markdown('---')

        # 利多/利空並排顯示
        col1, col2 = st.columns(2)

        with col1:
            st.markdown('#### 📈 利多消息')
            if report['positive_news']:
                for news_idx, news in enumerate(report['positive_news']):
                    with st.container():
                        st.markdown(f"**{news['title'][:60]}{'...' if len(news['title']) > 60 else ''}**")
                        # 顯示摘要
                        summary = news.get('summary', '')
                        if summary:
                            display_summary = summary[:100] + '...' if len(summary) > 100 else summary
                            st.markdown(f"<p style='color: #666; font-size: 0.85em; margin: 3px 0 8px 0;'>{display_summary}</p>", unsafe_allow_html=True)
                        col_a, col_b = st.columns([2, 1])
                        with col_a:
                            if news['stocks']:
                                # 股票代號改為可點擊按鈕
                                btn_cols = st.columns(min(len(news['stocks'][:3]) + 1, 4))
                                with btn_cols[0]:
                                    st.caption("📌")
                                for idx, stock_id in enumerate(news['stocks'][:3]):
                                    with btn_cols[idx + 1]:
                                        if st.button(stock_id, key=f"pos_{news_idx}_{idx}_{stock_id}", help=f"分析 {stock_id}"):
                                            st.session_state['analyze_stock'] = stock_id
                                            st.switch_page("pages/3_個股分析.py")
                        with col_b:
                            st.caption(f"📡 {news['source']}")
                        st.markdown(f"[閱讀全文]({news['link']})")
                        st.markdown('---')
            else:
                st.info('目前沒有利多新聞')

        with col2:
            st.markdown('#### 📉 利空消息')
            if report['negative_news']:
                for news_idx, news in enumerate(report['negative_news']):
                    with st.container():
                        st.markdown(f"**{news['title'][:60]}{'...' if len(news['title']) > 60 else ''}**")
                        # 顯示摘要
                        summary = news.get('summary', '')
                        if summary:
                            display_summary = summary[:100] + '...' if len(summary) > 100 else summary
                            st.markdown(f"<p style='color: #666; font-size: 0.85em; margin: 3px 0 8px 0;'>{display_summary}</p>", unsafe_allow_html=True)
                        col_a, col_b = st.columns([2, 1])
                        with col_a:
                            if news['stocks']:
                                # 股票代號改為可點擊按鈕
                                btn_cols = st.columns(min(len(news['stocks'][:3]) + 1, 4))
                                with btn_cols[0]:
                                    st.caption("📌")
                                for idx, stock_id in enumerate(news['stocks'][:3]):
                                    with btn_cols[idx + 1]:
                                        if st.button(stock_id, key=f"neg_{news_idx}_{idx}_{stock_id}", help=f"分析 {stock_id}"):
                                            st.session_state['analyze_stock'] = stock_id
                                            st.switch_page("pages/3_個股分析.py")
                        with col_b:
                            st.caption(f"📡 {news['source']}")
                        st.markdown(f"[閱讀全文]({news['link']})")
                        st.markdown('---')
            else:
                st.info('目前沒有利空新聞')

        # 最新要聞
        st.markdown('#### 📋 最新要聞')

        for news in report['market_news'][:8]:
            sentiment_icon = {
                'positive': '📈',
                'negative': '📉',
                'neutral': '➖'
            }.get(news['sentiment'], '➖')

            with st.container():
                col1, col2, col3, col4 = st.columns([0.5, 4, 1, 1])

                with col1:
                    st.write(sentiment_icon)

                with col2:
                    st.markdown(f"**{news['title'][:70]}{'...' if len(news['title']) > 70 else ''}**")

                with col3:
                    st.caption(news['source'])

                with col4:
                    st.caption(news['published'])

                # 顯示摘要
                summary = news.get('summary', '')
                if summary:
                    display_summary = summary[:120] + '...' if len(summary) > 120 else summary
                    st.markdown(f"<p style='color: #666; font-size: 0.85em; margin: 0 0 5px 30px;'>{display_summary} <a href='{news['link']}' target='_blank'>閱讀全文</a></p>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<p style='margin: 0 0 5px 30px;'><a href='{news['link']}' target='_blank'>閱讀全文</a></p>", unsafe_allow_html=True)

    else:
        st.info('點擊「更新新聞」按鈕開始抓取最新新聞')

        if st.button('🚀 立即抓取新聞', use_container_width=True):
            with st.spinner('正在抓取新聞，這可能需要一些時間...'):
                scanner.fetch_all_feeds()
                st.success('新聞抓取完成！')
                st.rerun()

# ========== 熱門股票 ==========
with tab2:
    st.markdown('### 🔥 熱門股票')

    # 時間範圍選擇
    hot_hours = st.selectbox(
        '時間範圍',
        [('全部新聞', 0), ('最近 24 小時', 24), ('最近 48 小時', 48), ('最近 72 小時', 72)],
        format_func=lambda x: x[0],
        key='hot_hours'
    )
    hot_hours_val = hot_hours[1]

    if scanner.news_cache:
        # hours=0 表示不限制時間
        hot_stocks = scanner.get_hot_stocks(hot_hours_val) if hot_hours_val > 0 else scanner.get_hot_stocks(99999)

        if hot_stocks:
            # 準備數據
            hot_data = []
            for stock_id, count in list(hot_stocks.items())[:20]:
                # 取得股票名稱
                if stock_info is not None:
                    info = stock_info[stock_info['stock_id'] == stock_id]
                    name = info['name'].values[0] if len(info) > 0 else ''
                else:
                    name = ''

                # 計算情緒 (使用相同時間範圍)
                stock_news = scanner.get_stock_news(stock_id, hot_hours_val if hot_hours_val > 0 else 99999)
                positive = sum(1 for n in stock_news if n.sentiment == 'positive')
                negative = sum(1 for n in stock_news if n.sentiment == 'negative')
                neutral = sum(1 for n in stock_news if n.sentiment == 'neutral')

                if positive > negative:
                    sentiment = '📈 利多'
                    sentiment_score = positive - negative
                elif negative > positive:
                    sentiment = '📉 利空'
                    sentiment_score = negative - positive
                else:
                    sentiment = '➖ 中性'
                    sentiment_score = 0

                hot_data.append({
                    '股票代碼': stock_id,
                    '股票名稱': name,
                    '提及次數': count,
                    '利多': positive,
                    '利空': negative,
                    '中性': neutral,
                    '情緒判斷': sentiment,
                })

            df = pd.DataFrame(hot_data)

            # 顯示熱門股票表格，股票代碼可點擊
            st.markdown("##### 點擊股票代碼進行個股分析")

            # 建立熱門股票按鈕列表
            for i, row in df.iterrows():
                stock_id = row['股票代碼']
                stock_name = row['股票名稱']
                mention_count = row['提及次數']
                sentiment = row['情緒判斷']

                col1, col2, col3, col4, col5 = st.columns([1.5, 2, 1, 1, 1.5])

                with col1:
                    if st.button(f"📈 {stock_id}", key=f"hot_{stock_id}", help=f"分析 {stock_id} {stock_name}"):
                        st.session_state['analyze_stock'] = stock_id
                        st.switch_page("pages/3_個股分析.py")

                with col2:
                    st.write(stock_name)

                with col3:
                    st.write(f"🔥 {mention_count}")

                with col4:
                    st.write(f"📈 {row['利多']} / 📉 {row['利空']}")

                with col5:
                    st.write(sentiment)

            # 選擇股票查看相關新聞
            st.markdown('---')
            st.markdown('#### 查看個股新聞')

            selected_stock = st.selectbox(
                '選擇股票',
                [f"{row['股票代碼']} {row['股票名稱']}" for _, row in df.iterrows()]
            )

            if selected_stock:
                stock_id = selected_stock.split(' ')[0]
                stock_news = scanner.get_stock_news(stock_id, 48)

                if stock_news:
                    st.markdown(f'##### {selected_stock} 相關新聞 (近 48 小時)')

                    for news in stock_news[:10]:
                        sentiment_icon = {
                            'positive': '📈',
                            'negative': '📉',
                            'neutral': '➖'
                        }.get(news.sentiment, '➖')

                        with st.expander(f"{sentiment_icon} {news.title[:60]}"):
                            st.caption(f"📡 {news.source} | 🕐 {news.published.strftime('%m/%d %H:%M')}")
                            if news.summary:
                                st.write(news.summary[:200] + '...' if len(news.summary) > 200 else news.summary)
                            if news.keywords:
                                st.caption(f"🏷️ 關鍵字: {', '.join(news.keywords)}")
                            st.markdown(f"[閱讀全文]({news.link})")
                else:
                    st.info('該股票近期沒有相關新聞')

        else:
            st.info('目前沒有熱門股票數據')
    else:
        st.info('請先更新新聞')

# ========== 交叉比對 ==========
with tab3:
    st.markdown('### 🔀 新聞 × 社群 交叉比對')
    st.markdown('比對新聞熱門股票與社群討論，找出同時受到關注的標的')

    # 更新按鈕區域
    st.markdown('#### 🔄 資料來源更新')
    update_col1, update_col2, update_col3, update_col4, update_col5 = st.columns(5)

    with update_col1:
        if st.button('📰 更新新聞', use_container_width=True, key='cross_update_news'):
            with st.spinner('正在抓取新聞...'):
                try:
                    news_list = scanner.fetch_all_feeds()
                    st.success(f'新聞已更新！共 {len(news_list)} 則')
                    st.rerun()
                except Exception as e:
                    st.error(f'抓取失敗: {e}')

    with update_col2:
        if st.button('🗣️ 更新 PTT', use_container_width=True, key='cross_update_ptt'):
            with st.spinner('正在抓取 PTT...'):
                try:
                    posts = ptt_scanner.fetch_posts(pages=3)
                    if posts:
                        st.success(f'PTT 已更新！共 {len(posts)} 篇')
                        st.rerun()
                    else:
                        st.warning('未取得文章')
                except Exception as e:
                    st.error(f'抓取失敗: {e}')

    with update_col3:
        if st.button('💬 更新 Dcard', use_container_width=True, key='cross_update_dcard'):
            with st.spinner('正在抓取 Dcard...'):
                try:
                    posts = dcard_scanner.fetch_posts(limit=50)
                    if posts:
                        st.success(f'Dcard 已更新！共 {len(posts)} 篇')
                        st.rerun()
                    else:
                        st.warning('暫時無法抓取')
                except Exception as e:
                    st.error(f'抓取失敗: {e}')

    with update_col4:
        if x_scanner.bearer_token:
            if st.button('🐦 更新 X', use_container_width=True, key='cross_update_x'):
                with st.spinner('正在抓取 X...'):
                    try:
                        posts = x_scanner.fetch_all()
                        if posts:
                            st.success(f'X 已更新！共 {len(posts)} 則')
                            st.rerun()
                        else:
                            st.warning('API 額度已用完')
                    except Exception as e:
                        st.error(f'抓取失敗: {e}')
        else:
            st.button('🐦 X (未設定)', use_container_width=True, disabled=True, key='cross_update_x_disabled')

    with update_col5:
        if st.button('🔄 全部更新', type='primary', use_container_width=True, key='cross_update_all'):
            progress = st.progress(0)
            status = st.empty()

            # 更新新聞
            status.text('正在更新新聞...')
            try:
                scanner.fetch_all_feeds()
            except Exception:
                pass
            progress.progress(25)

            # 更新 PTT
            status.text('正在更新 PTT...')
            try:
                ptt_scanner.fetch_posts(pages=3)
            except Exception:
                pass
            progress.progress(50)

            # 更新 Dcard
            status.text('正在更新 Dcard...')
            try:
                dcard_scanner.fetch_posts(limit=50)
            except Exception:
                pass
            progress.progress(75)

            # 更新 X
            if x_scanner.bearer_token:
                status.text('正在更新 X...')
                try:
                    x_scanner.fetch_all()
                except Exception:
                    pass
            progress.progress(100)

            status.text('更新完成！')
            st.rerun()

    st.markdown('---')

    # 設定區域：時間範圍和資料來源選擇
    setting_col1, setting_col2 = st.columns([1, 2])

    with setting_col1:
        cross_hours = st.selectbox(
            '⏰ 時間範圍',
            [('最近 24 小時', 24), ('最近 48 小時', 48), ('最近 72 小時', 72)],
            format_func=lambda x: x[0],
            key='cross_hours'
        )
        cross_hours_val = cross_hours[1]

    with setting_col2:
        st.markdown('**📊 選擇交叉比對來源**')

        source_col1, source_col2 = st.columns(2)

        with source_col1:
            include_news = st.checkbox('📰 新聞', value=True, key='cross_include_news')

        with source_col2:
            # 社群來源多選
            social_options = []
            if ptt_scanner.posts_cache:
                social_options.append('PTT')
            if dcard_scanner.posts_cache:
                social_options.append('Dcard')
            if x_scanner.posts_cache:
                social_options.append('X')

            if social_options:
                selected_social = st.multiselect(
                    '💬 社群來源',
                    options=social_options,
                    default=social_options,
                    key='cross_social_sources'
                )
            else:
                selected_social = []
                st.caption('⚠️ 請先更新社群資料')

    st.markdown('---')

    # 取得新聞熱門股票
    news_hot_stocks = {}
    news_positive_stocks = {}
    news_negative_stocks = {}

    if include_news and scanner.news_cache:
        news_hot_stocks = scanner.get_hot_stocks(cross_hours_val) if cross_hours_val > 0 else scanner.get_hot_stocks(99999)

        # 分別統計利多/利空
        cutoff = datetime.now() - timedelta(hours=cross_hours_val)
        for news in scanner.news_cache:
            if news.published >= cutoff:
                for stock_id in news.stocks:
                    if news.sentiment == 'positive':
                        news_positive_stocks[stock_id] = news_positive_stocks.get(stock_id, 0) + 1
                    elif news.sentiment == 'negative':
                        news_negative_stocks[stock_id] = news_negative_stocks.get(stock_id, 0) + 1

    # 取得社群熱門股票 (根據選擇的來源)
    social_hot_stocks = {}
    social_positive_stocks = {}
    social_negative_stocks = {}

    cutoff = datetime.now() - timedelta(hours=cross_hours_val)

    # PTT
    if 'PTT' in selected_social and ptt_scanner.posts_cache:
        ptt_hot = ptt_scanner.get_hot_stocks(cross_hours_val)
        for stock_id, count in ptt_hot.items():
            social_hot_stocks[stock_id] = social_hot_stocks.get(stock_id, 0) + count
        for post in ptt_scanner.posts_cache:
            if post.created_at >= cutoff:
                for stock_id in post.stocks:
                    if post.sentiment == 'positive':
                        social_positive_stocks[stock_id] = social_positive_stocks.get(stock_id, 0) + 1
                    elif post.sentiment == 'negative':
                        social_negative_stocks[stock_id] = social_negative_stocks.get(stock_id, 0) + 1

    # Dcard
    if 'Dcard' in selected_social and dcard_scanner.posts_cache:
        dcard_hot = dcard_scanner.get_hot_stocks(cross_hours_val)
        for stock_id, count in dcard_hot.items():
            social_hot_stocks[stock_id] = social_hot_stocks.get(stock_id, 0) + count
        for post in dcard_scanner.posts_cache:
            if post.created_at >= cutoff:
                for stock_id in post.stocks:
                    if post.sentiment == 'positive':
                        social_positive_stocks[stock_id] = social_positive_stocks.get(stock_id, 0) + 1
                    elif post.sentiment == 'negative':
                        social_negative_stocks[stock_id] = social_negative_stocks.get(stock_id, 0) + 1

    # X (Twitter)
    if 'X' in selected_social and x_scanner.posts_cache:
        x_hot = x_scanner.get_hot_stocks(cross_hours_val)
        for stock_id, count in x_hot.items():
            social_hot_stocks[stock_id] = social_hot_stocks.get(stock_id, 0) + count
        for post in x_scanner.posts_cache:
            if post.created_at >= cutoff:
                for stock_id in post.stocks:
                    if post.sentiment == 'positive':
                        social_positive_stocks[stock_id] = social_positive_stocks.get(stock_id, 0) + 1
                    elif post.sentiment == 'negative':
                        social_negative_stocks[stock_id] = social_negative_stocks.get(stock_id, 0) + 1

    # 計算交集
    news_stocks_set = set(news_hot_stocks.keys())
    social_stocks_set = set(social_hot_stocks.keys())
    common_stocks = news_stocks_set & social_stocks_set

    # 顯示統計
    st.markdown('#### 📈 統計摘要')
    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
    with stat_col1:
        news_status = '✅' if include_news and scanner.news_cache else '❌'
        st.metric(f'{news_status} 新聞熱門股', len(news_stocks_set) if include_news else 0)
    with stat_col2:
        social_status = '✅' if selected_social else '❌'
        st.metric(f'{social_status} 社群熱議股', len(social_stocks_set), help=f"來源: {', '.join(selected_social) if selected_social else '無'}")
    with stat_col3:
        st.metric('🎯 交集股票', len(common_stocks), help='同時出現在新聞與社群的股票')
    with stat_col4:
        total_social = 0
        if 'PTT' in selected_social:
            total_social += len(ptt_scanner.posts_cache)
        if 'Dcard' in selected_social:
            total_social += len(dcard_scanner.posts_cache)
        if 'X' in selected_social:
            total_social += len(x_scanner.posts_cache)
        st.metric('📊 社群文章數', total_social)

    st.markdown('---')

    # 交集股票分析
    if common_stocks:
        st.markdown('#### 🎯 雙重關注股票 (新聞 + 社群)')
        st.caption('這些股票同時出現在新聞報導與社群討論中，值得特別關注')

        cross_data = []
        for stock_id in common_stocks:
            # 取得股票名稱
            if stock_info is not None:
                info = stock_info[stock_info['stock_id'] == stock_id]
                name = info['name'].values[0] if len(info) > 0 else ''
            else:
                name = ''

            news_count = news_hot_stocks.get(stock_id, 0)
            social_count = social_hot_stocks.get(stock_id, 0)
            news_pos = news_positive_stocks.get(stock_id, 0)
            news_neg = news_negative_stocks.get(stock_id, 0)
            social_pos = social_positive_stocks.get(stock_id, 0)
            social_neg = social_negative_stocks.get(stock_id, 0)

            # 綜合情緒判斷
            total_pos = news_pos + social_pos
            total_neg = news_neg + social_neg

            if total_pos > total_neg:
                overall_sentiment = '🟢 雙重利多'
                sentiment_score = total_pos - total_neg
            elif total_neg > total_pos:
                overall_sentiment = '🔴 雙重利空'
                sentiment_score = total_neg - total_pos
            else:
                overall_sentiment = '⚪ 中性'
                sentiment_score = 0

            cross_data.append({
                'stock_id': stock_id,
                'name': name,
                'news_count': news_count,
                'social_count': social_count,
                'news_pos': news_pos,
                'news_neg': news_neg,
                'social_pos': social_pos,
                'social_neg': social_neg,
                'overall_sentiment': overall_sentiment,
                'sentiment_score': sentiment_score,
                'total_mentions': news_count + social_count,
            })

        # 按總提及次數排序
        cross_data.sort(key=lambda x: x['total_mentions'], reverse=True)

        # 顯示交叉比對結果
        for row in cross_data:
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([1.5, 2, 2, 2, 2])

                with col1:
                    if st.button(f"📊 {row['stock_id']}", key=f"cross_{row['stock_id']}", help=f"分析 {row['stock_id']} {row['name']}"):
                        st.session_state['analyze_stock'] = row['stock_id']
                        st.switch_page("pages/3_個股分析.py")

                with col2:
                    st.write(f"**{row['name']}**")

                with col3:
                    st.write(f"📰 新聞: {row['news_count']} (📈{row['news_pos']}/📉{row['news_neg']})")

                with col4:
                    st.write(f"💬 社群: {row['social_count']} (📈{row['social_pos']}/📉{row['social_neg']})")

                with col5:
                    st.write(row['overall_sentiment'])

                st.markdown('---')

        # 詳細分析
        st.markdown('#### 📋 選擇股票查看詳細資訊')

        selected_cross_stock = st.selectbox(
            '選擇股票',
            [f"{row['stock_id']} {row['name']}" for row in cross_data],
            key='cross_stock_select'
        )

        if selected_cross_stock:
            cross_stock_id = selected_cross_stock.split(' ')[0]

            detail_col1, detail_col2 = st.columns(2)

            with detail_col1:
                st.markdown('##### 📰 相關新聞')
                if include_news:
                    stock_news = scanner.get_stock_news(cross_stock_id, cross_hours_val)
                    if stock_news:
                        for news in stock_news[:5]:
                            sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(news.sentiment, '➖')
                            with st.expander(f"{sentiment_icon} {news.title[:40]}..."):
                                st.caption(f"📡 {news.source} | 🕐 {news.published.strftime('%m/%d %H:%M')}")
                                if news.summary:
                                    st.write(news.summary[:150] + '...' if len(news.summary) > 150 else news.summary)
                                st.markdown(f"[閱讀全文]({news.link})")
                    else:
                        st.info('無相關新聞')
                else:
                    st.info('未選擇新聞來源')

            with detail_col2:
                st.markdown('##### 💬 相關社群討論')

                # 顯示各選擇的社群來源
                if 'PTT' in selected_social:
                    ptt_sentiment = ptt_scanner.get_stock_sentiment(cross_stock_id, cross_hours_val)
                    if ptt_sentiment['posts']:
                        st.markdown('**🗣️ PTT**')
                        for post in ptt_sentiment['posts'][:3]:
                            sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')
                            with st.expander(f"{sentiment_icon} {post.title[:35]}..."):
                                st.caption(f"👤 {post.author} | 推: {post.push_count}")
                                if post.url:
                                    st.markdown(f"[查看原文]({post.url})")

                if 'Dcard' in selected_social:
                    dcard_sentiment = dcard_scanner.get_stock_sentiment(cross_stock_id, cross_hours_val)
                    if dcard_sentiment['posts']:
                        st.markdown('**💬 Dcard**')
                        for post in dcard_sentiment['posts'][:3]:
                            sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')
                            with st.expander(f"{sentiment_icon} {post.title[:35]}..."):
                                if post.excerpt:
                                    st.write(post.excerpt[:100] + '...' if len(post.excerpt) > 100 else post.excerpt)
                                st.caption(f"❤️ {post.like_count} | 💬 {post.comment_count}")
                                if post.url:
                                    st.markdown(f"[查看原文]({post.url})")

                if 'X' in selected_social:
                    x_sentiment = x_scanner.get_stock_sentiment(cross_stock_id, cross_hours_val)
                    if x_sentiment['posts']:
                        st.markdown('**🐦 X (Twitter)**')
                        for post in x_sentiment['posts'][:3]:
                            sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')
                            with st.expander(f"{sentiment_icon} @{post.author}"):
                                st.write(post.text[:100] + '...' if len(post.text) > 100 else post.text)
                                st.caption(f"❤️ {post.likes} | 🔄 {post.retweets}")
                                if post.url:
                                    st.markdown(f"[查看原文]({post.url})")

                if not selected_social:
                    st.info('未選擇社群來源')

    else:
        # 沒有交集時，顯示各自的熱門股
        if include_news and selected_social:
            st.info('目前新聞與社群沒有共同關注的股票')
        elif not include_news:
            st.warning('請勾選「新聞」來源進行交叉比對')
        elif not selected_social:
            st.warning('請選擇至少一個社群來源進行交叉比對')

        no_cross_col1, no_cross_col2 = st.columns(2)

        with no_cross_col1:
            st.markdown('#### 📰 新聞熱門股 (Top 10)')
            if include_news and news_hot_stocks:
                for i, (stock_id, count) in enumerate(list(news_hot_stocks.items())[:10]):
                    if stock_info is not None:
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                    else:
                        name = ''
                    news_pos = news_positive_stocks.get(stock_id, 0)
                    news_neg = news_negative_stocks.get(stock_id, 0)
                    sentiment = '📈' if news_pos > news_neg else ('📉' if news_neg > news_pos else '➖')
                    st.write(f"{i+1}. {stock_id} {name} - {count}則 {sentiment}")
            elif not include_news:
                st.caption('未勾選新聞來源')
            else:
                st.caption('請先更新新聞')

        with no_cross_col2:
            st.markdown('#### 💬 社群熱議股 (Top 10)')
            if selected_social and social_hot_stocks:
                # 按熱門程度排序
                sorted_social = sorted(social_hot_stocks.items(), key=lambda x: x[1], reverse=True)
                for i, (stock_id, count) in enumerate(sorted_social[:10]):
                    if stock_info is not None:
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                    else:
                        name = ''
                    social_pos = social_positive_stocks.get(stock_id, 0)
                    social_neg = social_negative_stocks.get(stock_id, 0)
                    sentiment = '📈' if social_pos > social_neg else ('📉' if social_neg > social_pos else '➖')
                    st.write(f"{i+1}. {stock_id} {name} - {count}則 {sentiment}")
            elif not selected_social:
                st.caption('未選擇社群來源')
            else:
                st.caption('請先更新社群')

    # 交叉比對說明
    with st.expander('📖 交叉比對說明'):
        st.markdown('''
        **交叉比對邏輯：**
        1. 分別取得新聞與社群中提及的熱門股票
        2. 找出同時出現在兩個來源的股票 (交集)
        3. 綜合分析兩邊的情緒傾向

        **資料來源：**
        - 📰 **新聞**: Yahoo 財經、鉅亨網、MoneyDJ 等 RSS 來源
        - 🗣️ **PTT**: PTT Stock 版 (網頁爬蟲)
        - 💬 **Dcard**: Dcard 股票版 (需 Playwright)
        - 🐦 **X (Twitter)**: 台股相關推文 (需 API Token)

        **情緒判斷：**
        - 🟢 **雙重利多**: 新聞利多 + 社群看多
        - 🔴 **雙重利空**: 新聞利空 + 社群看空
        - ⚪ **中性**: 情緒分歧或無明顯傾向

        **使用建議：**
        - 可以單獨選擇某個社群來源，或多選進行綜合分析
        - 🟢 雙重利多的股票可能有較強的上漲動能
        - 🔴 雙重利空的股票需要謹慎評估風險
        - 交集股票代表市場關注度較高，波動可能較大
        - 定期點擊「全部更新」確保資料新鮮度
        ''')

# ========== 新聞列表 ==========
with tab4:
    st.markdown('### 📋 完整新聞列表')

    if scanner.news_cache:
        # 篩選器
        col1, col2, col3 = st.columns(3)

        with col1:
            sentiment_filter = st.selectbox(
                '情緒篩選',
                ['全部', '利多', '利空', '中性']
            )

        with col2:
            source_filter = st.selectbox(
                '新聞來源',
                ['全部'] + list(set(n.source for n in scanner.news_cache))
            )

        with col3:
            hours_filter = st.selectbox(
                '時間範圍',
                [('全部新聞', 0), ('最近 6 小時', 6), ('最近 12 小時', 12), ('最近 24 小時', 24), ('最近 48 小時', 48), ('最近 72 小時', 72)],
                format_func=lambda x: x[0]
            )

        # 篩選新聞 (hours=0 表示不限制時間)
        if hours_filter[1] > 0:
            cutoff = datetime.now() - timedelta(hours=hours_filter[1])
            filtered_news = [n for n in scanner.news_cache if n.published >= cutoff]
        else:
            filtered_news = list(scanner.news_cache)  # 全部新聞

        if sentiment_filter == '利多':
            filtered_news = [n for n in filtered_news if n.sentiment == 'positive']
        elif sentiment_filter == '利空':
            filtered_news = [n for n in filtered_news if n.sentiment == 'negative']
        elif sentiment_filter == '中性':
            filtered_news = [n for n in filtered_news if n.sentiment == 'neutral']

        if source_filter != '全部':
            filtered_news = [n for n in filtered_news if n.source == source_filter]

        st.caption(f'共 {len(filtered_news)} 則新聞')

        # 顯示新聞
        for news_idx, news in enumerate(filtered_news[:50]):  # 最多顯示 50 則
            sentiment_color = {
                'positive': '🟢',
                'negative': '🔴',
                'neutral': '⚪'
            }.get(news.sentiment, '⚪')

            with st.container():
                st.markdown(f"{sentiment_color} **{news.title}**")

                # 顯示摘要
                if news.summary:
                    display_summary = news.summary[:150] + '...' if len(news.summary) > 150 else news.summary
                    st.markdown(f"<p style='color: #666; font-size: 0.9em; margin: 5px 0 10px 0;'>{display_summary}</p>", unsafe_allow_html=True)

                col1, col2 = st.columns([4, 1])

                with col1:
                    info_parts = [f"📡 {news.source}", f"🕐 {news.published.strftime('%m/%d %H:%M')}"]
                    st.caption(' | '.join(info_parts))
                    # 顯示股票按鈕
                    if news.stocks:
                        stock_btn_cols = st.columns(min(len(news.stocks[:3]) + 1, 4))
                        with stock_btn_cols[0]:
                            st.caption("📌")
                        for idx, stock_id in enumerate(news.stocks[:3]):
                            with stock_btn_cols[idx + 1]:
                                if st.button(stock_id, key=f"list_{news_idx}_{idx}_{stock_id}", help=f"分析 {stock_id}"):
                                    st.session_state['analyze_stock'] = stock_id
                                    st.switch_page("pages/3_個股分析.py")

                with col2:
                    st.markdown(f"[閱讀全文]({news.link})")

                st.markdown('---')

    else:
        st.info('請先更新新聞')

# ========== 社群討論 ==========
with tab5:
    st.markdown('### 💬 社群討論')
    st.markdown('掃描 PTT、Dcard、X 上的台股討論，觀察社群熱度與情緒')

    # 社群平台 Sub-tabs
    social_tab1, social_tab2, social_tab3 = st.tabs(['🗣️ PTT Stock', '💬 Dcard 股票', '🐦 X (Twitter)'])

    # ===== PTT Stock 版 =====
    with social_tab1:
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button('🔄 更新 PTT', type='primary', use_container_width=True, key='update_ptt'):
                with st.spinner('正在抓取 PTT Stock 版...'):
                    try:
                        posts = ptt_scanner.fetch_posts(pages=3)
                        if posts:
                            st.success(f'PTT 已更新！共取得 {len(posts)} 篇文章')
                            st.rerun()
                        else:
                            st.warning('未取得文章')
                    except Exception as e:
                        st.error(f'抓取 PTT 失敗: {e}')

        if ptt_scanner.posts_cache:
            st.markdown('#### 🔥 PTT 熱門股票')

            ptt_hours = st.selectbox(
                '時間範圍',
                [('最近 24 小時', 24), ('最近 48 小時', 48), ('最近 72 小時', 72)],
                format_func=lambda x: x[0],
                key='ptt_hours'
            )

            hot_stocks_ptt = ptt_scanner.get_hot_stocks(ptt_hours[1])

            if hot_stocks_ptt:
                for stock_id, count in list(hot_stocks_ptt.items())[:10]:
                    if stock_info is not None:
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                    else:
                        name = ''

                    sentiment_data = ptt_scanner.get_stock_sentiment(stock_id, ptt_hours[1])
                    pos = sentiment_data['positive']
                    neg = sentiment_data['negative']
                    sentiment = '📈' if pos > neg else ('📉' if neg > pos else '➖')

                    col1, col2, col3, col4 = st.columns([1.5, 2, 1.5, 1])
                    with col1:
                        if st.button(f"📊 {stock_id}", key=f"ptt_{stock_id}", help=f"分析 {stock_id}"):
                            st.session_state['analyze_stock'] = stock_id
                            st.switch_page("pages/3_個股分析.py")
                    with col2:
                        st.write(name)
                    with col3:
                        st.write(f"💬 {count} 篇 (📈{pos}/📉{neg})")
                    with col4:
                        st.write(sentiment)

                st.markdown('---')

            # 最新文章
            st.markdown('#### 📱 PTT 最新文章')
            for post in ptt_scanner.posts_cache[:15]:
                sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')
                push_color = '🔥' if post.push_count >= 50 else ('👍' if post.push_count > 0 else '👎' if post.push_count < 0 else '')

                with st.expander(f"{sentiment_icon} {post.title[:50]}... {push_color}"):
                    st.caption(f"👤 {post.author} | 📅 {post.date} | 推: {post.push_count}")
                    if post.stocks:
                        st.caption(f"📌 提及股票: {', '.join(post.stocks)}")
                    st.markdown(f"[查看原文]({post.url})")
        else:
            st.info('點擊「更新 PTT」按鈕開始抓取 PTT Stock 版討論')

    # ===== Dcard 股票版 =====
    with social_tab2:
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button('🔄 更新 Dcard', type='primary', use_container_width=True, key='update_dcard'):
                with st.spinner('正在抓取 Dcard 股票版...'):
                    try:
                        posts = dcard_scanner.fetch_posts(limit=50)
                        if posts:
                            st.success(f'Dcard 已更新！共取得 {len(posts)} 篇文章')
                            st.rerun()
                        else:
                            st.warning('Dcard 有防爬蟲機制，暫時無法抓取')
                    except Exception as e:
                        st.error(f'抓取 Dcard 失敗: {e}')

        # Dcard 使用說明
        st.info('''
        ℹ️ **Dcard 抓取說明**

        Dcard 使用 Cloudflare 防護機制。系統會使用 Playwright 瀏覽器抓取資料。

        - 首次抓取可能需要較長時間（約 15-20 秒）
        - 如果在無圖形介面的環境可能無法抓取
        - 抓取成功後會快取資料供後續使用
        ''')

        if dcard_scanner.posts_cache:
            st.markdown('#### 🔥 Dcard 熱門股票')

            dcard_hours = st.selectbox(
                '時間範圍',
                [('最近 24 小時', 24), ('最近 48 小時', 48), ('最近 72 小時', 72)],
                format_func=lambda x: x[0],
                key='dcard_hours'
            )

            hot_stocks_dcard = dcard_scanner.get_hot_stocks(dcard_hours[1])

            if hot_stocks_dcard:
                for stock_id, count in list(hot_stocks_dcard.items())[:10]:
                    if stock_info is not None:
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                    else:
                        name = ''

                    sentiment_data = dcard_scanner.get_stock_sentiment(stock_id, dcard_hours[1])
                    pos = sentiment_data['positive']
                    neg = sentiment_data['negative']
                    sentiment = '📈' if pos > neg else ('📉' if neg > pos else '➖')

                    col1, col2, col3, col4 = st.columns([1.5, 2, 1.5, 1])
                    with col1:
                        if st.button(f"📊 {stock_id}", key=f"dcard_{stock_id}", help=f"分析 {stock_id}"):
                            st.session_state['analyze_stock'] = stock_id
                            st.switch_page("pages/3_個股分析.py")
                    with col2:
                        st.write(name)
                    with col3:
                        st.write(f"💬 {count} 篇 (📈{pos}/📉{neg})")
                    with col4:
                        st.write(sentiment)

                st.markdown('---')

            # 最新文章
            st.markdown('#### 📱 Dcard 最新文章')
            for post in dcard_scanner.posts_cache[:15]:
                sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')

                with st.expander(f"{sentiment_icon} {post.title[:50]}..."):
                    st.caption(f"❤️ {post.like_count} | 💬 {post.comment_count}")
                    if post.excerpt:
                        st.write(post.excerpt[:150] + '...' if len(post.excerpt) > 150 else post.excerpt)
                    if post.stocks:
                        st.caption(f"📌 提及股票: {', '.join(post.stocks)}")
                    if post.url:
                        st.markdown(f"[查看原文]({post.url})")
        else:
            st.warning('目前沒有 Dcard 快取資料')

    # ===== X (Twitter) =====
    with social_tab3:
        col1, col2 = st.columns([3, 1])

        with col2:
            if x_scanner.bearer_token:
                if st.button('🔄 更新 X', type='primary', use_container_width=True, key='update_x'):
                    with st.spinner('正在抓取 X 社群討論...'):
                        try:
                            posts = x_scanner.fetch_all()
                            if posts:
                                st.success(f'X 已更新！共取得 {len(posts)} 則推文')
                                st.rerun()
                            else:
                                st.warning('未取得推文，可能是 API 額度已用完')
                        except Exception as e:
                            st.error(f'抓取 X 失敗: {e}')
            else:
                st.warning('未設定 X API Token')
                st.caption('請在 .env 設定 X_BEARER_TOKEN')

        if x_scanner.posts_cache:
            st.markdown('#### 🔥 X 熱門股票')

            x_hours = st.selectbox(
                '時間範圍',
                [('最近 6 小時', 6), ('最近 12 小時', 12), ('最近 24 小時', 24), ('最近 48 小時', 48)],
                format_func=lambda x: x[0],
                key='x_hours'
            )

            hot_stocks_x = x_scanner.get_hot_stocks(x_hours[1])

            if hot_stocks_x:
                for stock_id, count in list(hot_stocks_x.items())[:10]:
                    if stock_info is not None:
                        info = stock_info[stock_info['stock_id'] == stock_id]
                        name = info['name'].values[0] if len(info) > 0 else ''
                    else:
                        name = ''

                    sentiment_data = x_scanner.get_stock_sentiment(stock_id, x_hours[1])
                    pos = sentiment_data['positive']
                    neg = sentiment_data['negative']
                    sentiment = '📈' if pos > neg else ('📉' if neg > pos else '➖')

                    col1, col2, col3, col4 = st.columns([1.5, 2, 1.5, 1])
                    with col1:
                        if st.button(f"📊 {stock_id}", key=f"x_{stock_id}", help=f"分析 {stock_id}"):
                            st.session_state['analyze_stock'] = stock_id
                            st.switch_page("pages/3_個股分析.py")
                    with col2:
                        st.write(name)
                    with col3:
                        st.write(f"💬 {count} 則 (📈{pos}/📉{neg})")
                    with col4:
                        st.write(sentiment)

                st.markdown('---')

            # 最新推文
            st.markdown('#### 📱 X 最新推文')
            for post in x_scanner.posts_cache[:15]:
                sentiment_icon = {'positive': '📈', 'negative': '📉', 'neutral': '➖'}.get(post.sentiment, '➖')

                with st.expander(f"{sentiment_icon} @{post.author}: {post.text[:50]}..."):
                    st.write(post.text)
                    st.caption(f"❤️ {post.likes} | 🔄 {post.retweets} | 🕐 {post.created_at.strftime('%m/%d %H:%M')}")
                    if post.stocks:
                        st.caption(f"📌 提及股票: {', '.join(post.stocks)}")
                    if post.url:
                        st.markdown(f"[查看原文]({post.url})")
        else:
            if x_scanner.bearer_token:
                st.info('點擊「更新 X」按鈕開始抓取 X 社群討論')
            else:
                st.warning('⚠️ 未設定 X API Token')
                st.markdown('''
                要使用 X 社群功能，請：
                1. 前往 [X Developer Portal](https://developer.x.com/) 申請 API
                2. 取得 Bearer Token
                3. 在 `.env` 設定 `X_BEARER_TOKEN=你的token`

                **注意**: X API 免費版有額度限制
                ''')

# ========== 設定 ==========
with tab6:
    st.markdown('### ⚙️ 新聞來源設定')

    st.markdown('#### 可用的 RSS Feed 來源')

    for key, config in RSS_FEEDS.items():
        col1, col2, col3 = st.columns([2, 3, 1])

        with col1:
            st.write(f"**{config['name']}**")

        with col2:
            st.caption(config['url'][:50] + '...')

        with col3:
            st.caption(config['category'])

    st.markdown('---')

    st.markdown('#### 排程設定說明')

    st.markdown('''
    要實現每日早上 8:00 自動掃描新聞，可以使用以下方式：

    **方法 1: 使用 cron (Linux/Mac)**
    ```bash
    # 編輯 crontab
    crontab -e

    # 加入以下行 (每天早上 8:00 執行)
    0 8 * * * cd /path/to/finlab_db && python scripts/morning_scan.py
    ```

    **方法 2: 使用 Windows 工作排程器**
    1. 開啟「工作排程器」
    2. 建立基本工作
    3. 設定觸發程序為每天 08:00
    4. 動作設定執行 `python scripts/morning_scan.py`

    **方法 3: 搭配通知發送**
    掃描完成後可以透過 LINE Notify 或 Telegram 發送晨報摘要。
    ''')

    st.markdown('---')

    st.markdown('#### 手動執行掃描')

    if st.button('🔄 執行完整掃描', use_container_width=True):
        with st.spinner('正在掃描所有新聞來源...'):
            progress = st.progress(0)

            feeds = list(RSS_FEEDS.keys())
            for i, feed_key in enumerate(feeds):
                scanner.fetch_feed(feed_key)
                progress.progress((i + 1) / len(feeds))

            scanner._save_cache()
            st.success(f'掃描完成！共取得 {len(scanner.news_cache)} 則新聞')
            st.rerun()

# ========== 說明 ==========
with st.expander('📖 使用說明'):
    st.markdown('''
    ### 每日晨報功能說明

    #### 新聞來源
    - Yahoo 奇摩股市
    - 鉅亨網 (台股/美股)
    - 非凡新聞
    - MoneyDJ
    - 工商時報

    #### 社群來源
    - X (Twitter) - 需設定 API Token

    #### 情緒分析
    系統會自動分析新聞標題和摘要中的關鍵字：
    - **利多關鍵字**: 上漲、創高、成長、獲利、訂單、擴產等
    - **利空關鍵字**: 下跌、衰退、虧損、砍單、風險等

    #### 社群情緒分析
    掃描 X 上的台股討論：
    - **看多關鍵字**: 看多、做多、利多、噴、飆、買進、加碼等
    - **看空關鍵字**: 看空、做空、利空、崩、殺、賣出、減碼等

    #### 建議使用方式
    1. 每日開盤前 (8:00-9:00) 查看晨報
    2. 關注「熱門股票」中情緒變化較大的標的
    3. 查看「社群討論」了解散戶/投資人討論熱度
    4. 持有的股票如有利空消息要特別注意
    5. 搭配自選股功能追蹤關注股票的新聞

    #### 注意事項
    - 新聞情緒分析僅供參考
    - 社群討論可能含有謠言或誤導資訊
    - 投資決策應結合多方資訊
    - RSS Feed 可能有延遲
    - X API 有請求次數限制
    ''')
