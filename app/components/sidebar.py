"""
共用側邊欄元件 - 統一側邊欄樣式與功能
"""
import streamlit as st
from core.data_loader import get_loader, get_data_summary


def apply_sidebar_style():
    """套用側邊欄樣式"""
    st.markdown("""
    <style>
        /* 隱藏 Streamlit 原生頁面導航 */
        [data-testid="stSidebarNav"] {
            display: none !important;
        }
        /* 側邊欄整體樣式 */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #e8e8e8;
        }
        [data-testid="stSidebar"] .stMetric {
            background: rgba(255, 255, 255, 0.05);
            padding: 12px;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        [data-testid="stSidebar"] [data-testid="stMetricValue"] {
            color: #4fc3f7 !important;
        }
        [data-testid="stSidebar"] [data-testid="stMetricLabel"] {
            color: #b0b0b0 !important;
        }
        /* 側邊欄標題樣式 */
        .sidebar-title {
            color: #ffffff;
            font-size: 1.5rem;
            font-weight: 700;
            text-align: center;
            padding: 20px 0;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        /* 導航分組標題 */
        .nav-group-title {
            color: #a0a0a0;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            margin: 15px 0 8px 5px;
            padding-left: 5px;
            border-left: 2px solid #667eea;
        }
        /* 導航項目樣式 */
        .nav-item {
            display: flex;
            align-items: center;
            padding: 10px 12px;
            margin: 3px 0;
            border-radius: 8px;
            color: #d0d0d0;
            text-decoration: none;
            transition: all 0.2s ease;
            cursor: pointer;
        }
        .nav-item:hover {
            background: rgba(255, 255, 255, 0.1);
            color: #ffffff;
        }
        .nav-item-active {
            background: rgba(102, 126, 234, 0.3);
            color: #ffffff;
            border-left: 3px solid #667eea;
        }
        .nav-item-icon {
            font-size: 1.1rem;
            margin-right: 10px;
            width: 24px;
            text-align: center;
        }
        .nav-item-text {
            font-size: 0.9rem;
        }
        /* 狀態指示器 */
        .status-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }
        .status-online { background: #4caf50; }
        .status-offline { background: #f44336; }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        /* 分隔線樣式 */
        .sidebar-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
            margin: 15px 0;
        }
        /* 小標題樣式 */
        .sidebar-section-title {
            color: #ffffff;
            font-size: 0.9rem;
            font-weight: 600;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }
        /* 頁面標籤 */
        .page-tag {
            display: inline-block;
            background: linear-gradient(90deg, #667eea, #764ba2);
            color: white;
            padding: 4px 12px;
            border-radius: 15px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        /* Expander 樣式調整 */
        [data-testid="stSidebar"] .stExpander {
            background: transparent;
            border: none;
        }
        [data-testid="stSidebar"] .stExpander > div:first-child {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 8px;
        }
    </style>
    """, unsafe_allow_html=True)


# 頁面分組定義
PAGE_GROUPS = {
    'dashboard': {
        'title': '總覽',
        'icon': '🏠',
        'pages': [
            {'id': 'dashboard', 'icon': '📊', 'title': '儀表板', 'page': 'pages/0_儀表板.py'},
            {'id': 'morning_report', 'icon': '📰', 'title': '每日晨報', 'page': 'pages/16_每日晨報.py'},
        ]
    },
    'analysis': {
        'title': '分析工具',
        'icon': '🔍',
        'pages': [
            {'id': 'screening', 'icon': '🔍', 'title': '選股篩選', 'page': 'pages/1_選股篩選.py'},
            {'id': 'backtest', 'icon': '📊', 'title': '回測分析', 'page': 'pages/2_回測分析.py'},
            {'id': 'stock', 'icon': '📈', 'title': '個股分析', 'page': 'pages/3_個股分析.py'},
            {'id': 'compare', 'icon': '⚖️', 'title': '比較分析', 'page': 'pages/12_比較分析.py'},
        ]
    },
    'strategy': {
        'title': '策略管理',
        'icon': '🎯',
        'pages': [
            {'id': 'strategy', 'icon': '📋', 'title': '策略管理', 'page': 'pages/4_策略管理.py'},
            {'id': 'optimizer', 'icon': '🎯', 'title': '參數優化', 'page': 'pages/5_參數優化.py'},
        ]
    },
    'research': {
        'title': '研究分析',
        'icon': '📑',
        'pages': [
            {'id': 'risk', 'icon': '⚠️', 'title': '風險分析', 'page': 'pages/6_風險分析.py'},
            {'id': 'industry', 'icon': '🏭', 'title': '產業分析', 'page': 'pages/7_產業分析.py'},
            {'id': 'margin', 'icon': '💰', 'title': '籌碼分析', 'page': 'pages/13_籌碼分析.py'},
            {'id': 'financial', 'icon': '📑', 'title': '財報分析', 'page': 'pages/14_財報分析.py'},
        ]
    },
    'portfolio': {
        'title': '投資管理',
        'icon': '💼',
        'pages': [
            {'id': 'portfolio', 'icon': '💼', 'title': '投資組合', 'page': 'pages/8_投資組合.py'},
            {'id': 'watchlist', 'icon': '⭐', 'title': '自選股', 'page': 'pages/10_自選股.py'},
            {'id': 'journal', 'icon': '📝', 'title': '交易日誌', 'page': 'pages/15_交易日誌.py'},
        ]
    },
    'tools': {
        'title': '工具與設定',
        'icon': '🔧',
        'pages': [
            {'id': 'alerts', 'icon': '🔔', 'title': '警報設定', 'page': 'pages/11_警報設定.py'},
            {'id': 'settings', 'icon': '⚙️', 'title': '系統設定', 'page': 'pages/9_系統設定.py'},
        ]
    },
}


def get_page_display_name(page_id: str) -> str:
    """取得頁面顯示名稱"""
    for group in PAGE_GROUPS.values():
        for page in group['pages']:
            if page['id'] == page_id:
                return f"{page['icon']} {page['title']}"
    return page_id


def render_sidebar(current_page: str = None):
    """
    渲染側邊欄

    Parameters:
    -----------
    current_page : str
        當前頁面名稱，用於高亮導航
    """
    apply_sidebar_style()

    with st.sidebar:
        # Logo 與標題
        st.markdown('<div class="sidebar-title">📊 台股分析系統</div>', unsafe_allow_html=True)

        # 系統狀態
        summary = get_data_summary()
        if 'error' not in summary:
            st.markdown('''
            <div style="text-align: center; padding: 10px;">
                <span class="status-indicator status-online"></span>
                <span style="color: #4caf50; font-size: 0.9rem;">系統運行中</span>
            </div>
            ''', unsafe_allow_html=True)
        else:
            st.markdown('''
            <div style="text-align: center; padding: 10px;">
                <span class="status-indicator status-offline"></span>
                <span style="color: #f44336; font-size: 0.9rem;">系統異常</span>
            </div>
            ''', unsafe_allow_html=True)

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 數據摘要區塊
        st.markdown('<div class="sidebar-section-title">📈 數據概覽</div>', unsafe_allow_html=True)

        if 'error' not in summary:
            col1, col2 = st.columns(2)
            with col1:
                st.metric('上市股票', f"{summary['total_stocks']:,}",
                          help=f"排除 {summary.get('delisted_stocks', 0)} 檔已下市股票")
            with col2:
                st.metric('交易日', f"{summary['total_days']:,}")

            st.metric('📅 最新日期', summary['latest_date'])

            # 顯示加權指數
            if summary.get('taiex_index'):
                change_str = f"{summary['taiex_change']:+.2f}%" if summary.get('taiex_change') else ""
                st.metric('📊 加權指數', f"{summary['taiex_index']:,.0f}",
                          change_str, help='發行量加權股價指數 (TAIEX)')
        else:
            st.error(f"數據載入錯誤: {summary['error']}")

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 功能導覽 - 分組顯示
        st.markdown('<div class="sidebar-section-title">🧭 功能導覽</div>', unsafe_allow_html=True)

        for group_key, group in PAGE_GROUPS.items():
            with st.expander(f"{group['icon']} {group['title']}", expanded=(group_key in ['dashboard', 'analysis'])):
                for page in group['pages']:
                    is_active = current_page == page['id']
                    btn_type = 'primary' if is_active else 'secondary'

                    if st.button(
                        f"{page['icon']} {page['title']}",
                        key=f"nav_{page['id']}",
                        use_container_width=True,
                        type=btn_type
                    ):
                        st.switch_page(page['page'])

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 快速操作
        st.markdown('<div class="sidebar-section-title">⚡ 快速操作</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            if st.button('🔄 更新', use_container_width=True, help='重新載入數據'):
                st.cache_data.clear()
                st.rerun()
        with col2:
            if st.button('📋 清除', use_container_width=True, help='清除快取'):
                get_loader().clear_cache()
                st.toast('快取已清除！', icon='✅')

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 版本資訊
        st.markdown('''
        <div style="text-align: center; padding: 10px; color: #666;">
            <small>v2.2.0 | 2026</small><br>
            <small style="color: #888;">Powered by FinLab</small>
        </div>
        ''', unsafe_allow_html=True)


def render_sidebar_mini(current_page: str = None):
    """
    渲染簡化版側邊欄 (用於子頁面)

    Parameters:
    -----------
    current_page : str
        當前頁面名稱
    """
    apply_sidebar_style()

    with st.sidebar:
        # Logo 與標題
        st.markdown('<div class="sidebar-title">📊 台股分析系統</div>', unsafe_allow_html=True)

        # 當前頁面標籤
        if current_page:
            page_display = get_page_display_name(current_page)
            st.markdown(f'<div style="text-align: center;"><span class="page-tag">{page_display}</span></div>',
                        unsafe_allow_html=True)

        # 系統狀態
        summary = get_data_summary()
        if 'error' not in summary:
            st.markdown('''
            <div style="text-align: center; padding: 10px;">
                <span class="status-indicator status-online"></span>
                <span style="color: #4caf50; font-size: 0.9rem;">系統正常</span>
            </div>
            ''', unsafe_allow_html=True)

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 數據摘要
        st.markdown('<div class="sidebar-section-title">📈 數據資訊</div>', unsafe_allow_html=True)

        if 'error' not in summary:
            st.metric('📅 資料日期', summary['latest_date'])
            st.metric('📊 上市股票', f"{summary['total_stocks']:,}",
                      help=f"排除 {summary.get('delisted_stocks', 0)} 檔已下市股票")

            # 顯示加權指數
            if summary.get('taiex_index'):
                st.metric('📊 加權指數', f"{summary['taiex_index']:,.0f}",
                          help='發行量加權股價指數 (TAIEX)')

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 頁面導航 - 分組可摺疊
        st.markdown('<div class="sidebar-section-title">🧭 快速導覽</div>', unsafe_allow_html=True)

        # 找出當前頁面所屬的分組
        current_group = None
        for group_key, group in PAGE_GROUPS.items():
            for page in group['pages']:
                if page['id'] == current_page:
                    current_group = group_key
                    break

        for group_key, group in PAGE_GROUPS.items():
            # 當前分組預設展開
            is_expanded = (group_key == current_group)

            with st.expander(f"{group['icon']} {group['title']}", expanded=is_expanded):
                for page in group['pages']:
                    is_active = current_page == page['id']
                    btn_type = 'primary' if is_active else 'secondary'

                    if st.button(
                        f"{page['icon']} {page['title']}",
                        key=f"mini_nav_{page['id']}",
                        use_container_width=True,
                        type=btn_type,
                        disabled=is_active
                    ):
                        st.switch_page(page['page'])

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 快速操作
        col1, col2 = st.columns(2)
        with col1:
            if st.button('🔄 更新', use_container_width=True, key='mini_refresh'):
                st.cache_data.clear()
                get_loader().clear_cache()
                st.rerun()
        with col2:
            if st.button('🏠 首頁', use_container_width=True, key='mini_home'):
                st.switch_page("pages/0_儀表板.py")

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

        # 版本資訊
        st.markdown('''
        <div style="text-align: center; padding: 10px;">
            <small style="color: #666;">v2.2.0</small>
        </div>
        ''', unsafe_allow_html=True)
