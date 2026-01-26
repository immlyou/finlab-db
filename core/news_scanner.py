"""
新聞掃描模組 - RSS Feed 整合與股票新聞分析
"""
import re
import json
import feedparser
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class NewsItem:
    """新聞項目"""
    title: str
    link: str
    source: str
    published: datetime
    summary: str = ''
    stocks: List[str] = field(default_factory=list)
    sentiment: str = 'neutral'  # positive, negative, neutral
    keywords: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            'title': self.title,
            'link': self.link,
            'source': self.source,
            'published': self.published.isoformat(),
            'summary': self.summary,
            'stocks': self.stocks,
            'sentiment': self.sentiment,
            'keywords': self.keywords,
        }


# RSS Feed 來源設定
RSS_FEEDS = {
    # ===== Yahoo 奇摩股市 =====
    'yahoo_news': {
        'name': 'Yahoo 最新新聞',
        'url': 'https://tw.stock.yahoo.com/rss?category=news',
        'category': 'news',
    },
    'yahoo_tw_market': {
        'name': 'Yahoo 台股動態',
        'url': 'https://tw.stock.yahoo.com/rss?category=tw-market',
        'category': 'market',
    },
    'yahoo_intl': {
        'name': 'Yahoo 國際財經',
        'url': 'https://tw.stock.yahoo.com/rss?category=intl-markets',
        'category': 'international',
    },
    'yahoo_finance': {
        'name': 'Yahoo 小資理財',
        'url': 'https://tw.stock.yahoo.com/rss?category=personal-finance',
        'category': 'finance',
    },
    'yahoo_funds': {
        'name': 'Yahoo 基金動態',
        'url': 'https://tw.stock.yahoo.com/rss?category=funds-news',
        'category': 'funds',
    },

    # ===== 聯合新聞網 =====
    'udn_stock': {
        'name': '聯合新聞 股市',
        'url': 'https://money.udn.com/rssfeed/news/1001/5641?ch=money',
        'category': 'market',
    },

    # ===== 中央社 =====
    'cna_finance': {
        'name': '中央社 財經',
        'url': 'https://feeds.feedburner.com/rsscna/finance?format=xml',
        'category': 'news',
    },

    # ===== 自由時報 =====
    'ltn_business': {
        'name': '自由時報 財經',
        'url': 'https://news.ltn.com.tw/rss/business.xml',
        'category': 'news',
    },

    # ===== 天下雜誌 =====
    'cw_content': {
        'name': '天下雜誌',
        'url': 'https://www.cw.com.tw/RSS/cw_content.xml',
        'category': 'column',
    },

    # ===== 金管會 =====
    'fsc_news': {
        'name': '金管會 新聞稿',
        'url': 'https://www.fsc.gov.tw/RSS/Messages?language=chinese&serno=201202290001',
        'category': 'regulation',
    },
    'fsc_policy': {
        'name': '金管會 政策消息',
        'url': 'https://www.fsc.gov.tw/RSS/Messages?language=chinese&serno=201202290009',
        'category': 'regulation',
    },
    'fsc_law': {
        'name': '金管會 法規動態',
        'url': 'https://www.fsc.gov.tw/RSS/Newlaw?language=chinese&serno=201202290008',
        'category': 'regulation',
    },
    'fsc_announce': {
        'name': '金管會 公告',
        'url': 'https://www.fsc.gov.tw/RSS/Messages?language=chinese&serno=201202290004',
        'category': 'regulation',
    },

    # ===== 證期局 =====
    'sfb_news': {
        'name': '證期局 新聞稿',
        'url': 'https://www.sfb.gov.tw/RSS/sfb/Messages?language=chinese&serno=201501270006',
        'category': 'regulation',
    },
    'sfb_policy': {
        'name': '證期局 政策法規',
        'url': 'https://www.sfb.gov.tw/RSS/sfb/Messages?language=chinese&serno=201501270001',
        'category': 'regulation',
    },
    'sfb_announce': {
        'name': '證期局 公告',
        'url': 'https://www.sfb.gov.tw/RSS/sfb/Messages?language=chinese&serno=201501270003',
        'category': 'regulation',
    },

    # ===== 銀行局 =====
    'banking_news': {
        'name': '銀行局 新聞稿',
        'url': 'https://www.banking.gov.tw/RSS/banking/Messages?language=chinese&serno=201203060004',
        'category': 'regulation',
    },

    # ===== 美股新聞 (Yahoo Finance US) =====
    'yahoo_us_market': {
        'name': 'Yahoo 美股市場',
        'url': 'https://tw.stock.yahoo.com/rss?category=us-market',
        'category': 'us_stock',
    },

    # ===== 鉅亨網 美股 =====
    'cnyes_us': {
        'name': '鉅亨網 美股',
        'url': 'https://news.cnyes.com/api/v3/news/category/us_stock?limit=30',
        'category': 'us_stock',
        'is_json': True,  # 鉅亨網使用 JSON API
    },
    'cnyes_global': {
        'name': '鉅亨網 國際股',
        'url': 'https://news.cnyes.com/api/v3/news/category/wd_stock?limit=30',
        'category': 'international',
        'is_json': True,
    },

    # ===== MoneyDJ 美股 =====
    'moneydj_us': {
        'name': 'MoneyDJ 美股',
        'url': 'https://www.moneydj.com/KMDJ/RssCenter.aspx?svc=NR&fno=100&arg=MB07',
        'category': 'us_stock',
    },

    # ===== 經濟日報 國際 =====
    'udn_intl': {
        'name': '經濟日報 國際財經',
        'url': 'https://money.udn.com/rssfeed/news/1001/5641?ch=money',
        'category': 'international',
    },
}

# 情緒分析關鍵字
POSITIVE_KEYWORDS = [
    # 台股
    '利多', '看好', '上漲', '大漲', '飆漲', '創高', '突破', '成長', '獲利',
    '營收增', '年增', '月增', '季增', '超預期', '優於預期', '轉盈', '加碼',
    '買進', '目標價調升', '評等調升', '訂單', '出貨', '擴產', '投資',
    '股利', '配息', '殖利率', '法說會', '財報亮眼', '業績', '動能',
    '題材', '熱門', '強勢', '漲停', '紅盤', '反彈', '回升',
    # 美股相關
    '道瓊上漲', '那斯達克漲', 'S&P漲', '費半漲', '科技股漲',
    '輝達漲', '蘋果漲', '特斯拉漲', '微軟漲', 'AI概念',
    '降息', '通膨降', 'Fed鴿派', '就業強勁', '經濟擴張',
]

NEGATIVE_KEYWORDS = [
    # 台股
    '利空', '看淡', '下跌', '大跌', '重挫', '創低', '跌破', '衰退', '虧損',
    '營收減', '年減', '月減', '季減', '低於預期', '轉虧', '減碼',
    '賣出', '目標價調降', '評等調降', '砍單', '庫存', '減產', '撤資',
    '風險', '警示', '警訊', '利空', '跌停', '綠盤', '破底', '下殺',
    '疲軟', '萎縮', '低迷', '觀望', '保守',
    # 美股相關
    '道瓊下跌', '那斯達克跌', 'S&P跌', '費半跌', '科技股跌',
    '輝達跌', '蘋果跌', '特斯拉跌', '微軟跌',
    '升息', '通膨升', 'Fed鷹派', '衰退疑慮', '經濟放緩', '裁員',
]


class NewsScanner:
    """
    新聞掃描器

    功能:
    - 從多個 RSS Feed 抓取新聞
    - 識別新聞中提到的股票
    - 簡易情緒分析
    - 產生每日晨報摘要
    """

    def __init__(self, stock_info_df=None):
        """
        Parameters:
        -----------
        stock_info_df : pd.DataFrame, optional
            股票資訊 DataFrame，包含 stock_id 和 name
        """
        self.stock_info = stock_info_df
        self.stock_patterns = self._build_stock_patterns()
        self.news_cache: List[NewsItem] = []
        self.cache_file = Path(__file__).parent.parent / 'data' / 'news_cache.json'
        self.cache_file.parent.mkdir(exist_ok=True)

    def _build_stock_patterns(self) -> Dict[str, str]:
        """建立股票名稱對應表"""
        patterns = {}

        if self.stock_info is not None:
            for _, row in self.stock_info.iterrows():
                stock_id = str(row.get('stock_id', ''))
                name = str(row.get('name', ''))

                if stock_id and len(stock_id) == 4:
                    patterns[stock_id] = stock_id
                    if name:
                        # 移除常見後綴
                        clean_name = name.replace('-DR', '').replace('*', '').strip()
                        if len(clean_name) >= 2:
                            patterns[clean_name] = stock_id

        # 常見大型股簡稱對應
        common_names = {
            '台積電': '2330', '鴻海': '2317', '聯發科': '2454',
            '台達電': '2308', '中華電': '2412', '台塑': '1301',
            '南亞': '1303', '台化': '1326', '統一': '1216',
            '國泰金': '2882', '富邦金': '2881', '中信金': '2891',
            '兆豐金': '2886', '第一金': '2892', '玉山金': '2884',
            '大立光': '3008', '聯電': '2303', '日月光': '3711',
            '廣達': '2382', '華碩': '2357', '宏碁': '2353',
            '緯創': '3231', '仁寶': '2324', '和碩': '4938',
            '長榮': '2603', '陽明': '2609', '萬海': '2615',
            '友達': '2409', '群創': '3481', '瑞昱': '2379',
        }
        patterns.update(common_names)

        return patterns

    def fetch_feed(self, feed_key: str) -> List[NewsItem]:
        """
        抓取單一 RSS Feed 或 JSON API

        Parameters:
        -----------
        feed_key : str
            RSS Feed 鍵值

        Returns:
        --------
        List[NewsItem]
            新聞列表
        """
        if feed_key not in RSS_FEEDS:
            logger.warning(f'未知的 RSS Feed: {feed_key}')
            return []

        feed_config = RSS_FEEDS[feed_key]
        url = feed_config['url']
        source = feed_config['name']
        is_json = feed_config.get('is_json', False)

        try:
            logger.info(f'抓取新聞來源: {source}')
            # 使用 requests 抓取內容
            response = requests.get(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                },
                timeout=15
            )
            response.raise_for_status()

            news_items = []

            # 處理 JSON API (鉅亨網)
            if is_json:
                news_items = self._parse_json_feed(response.json(), source)
            else:
                # 處理 RSS Feed
                feed = feedparser.parse(response.text)

                if feed.bozo and feed.bozo_exception:
                    logger.warning(f'RSS 解析警告 ({source}): {feed.bozo_exception}')

                for entry in feed.entries[:30]:  # 最多取 30 則
                    # 解析發布時間
                    published = datetime.now()
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        try:
                            published = datetime(*entry.published_parsed[:6])
                        except Exception:
                            pass

                    # 取得摘要
                    summary = ''
                    if hasattr(entry, 'summary'):
                        # 移除 HTML 標籤
                        summary = re.sub(r'<[^>]+>', '', entry.summary)[:500]

                    news_item = NewsItem(
                        title=entry.get('title', ''),
                        link=entry.get('link', ''),
                        source=source,
                        published=published,
                        summary=summary,
                    )

                    # 分析股票和情緒
                    self._analyze_news(news_item)
                    news_items.append(news_item)

            logger.info(f'{source}: 取得 {len(news_items)} 則新聞')
            return news_items

        except Exception as e:
            logger.error(f'抓取新聞來源失敗 ({source}): {e}')
            return []

    def _parse_json_feed(self, data: dict, source: str) -> List[NewsItem]:
        """
        解析 JSON API 回應 (鉅亨網格式)

        Parameters:
        -----------
        data : dict
            JSON 回應資料
        source : str
            新聞來源名稱

        Returns:
        --------
        List[NewsItem]
            新聞列表
        """
        news_items = []

        try:
            # 鉅亨網 API 格式
            items = data.get('items', {}).get('data', [])

            for item in items[:30]:
                # 解析發布時間
                published = datetime.now()
                if item.get('publishAt'):
                    try:
                        # 鉅亨網時間戳記格式
                        published = datetime.fromtimestamp(item['publishAt'])
                    except Exception:
                        pass

                news_item = NewsItem(
                    title=item.get('title', ''),
                    link=f"https://news.cnyes.com/news/id/{item.get('newsId', '')}",
                    source=source,
                    published=published,
                    summary=item.get('summary', '')[:500] if item.get('summary') else '',
                )

                # 分析股票和情緒
                self._analyze_news(news_item)
                news_items.append(news_item)

        except Exception as e:
            logger.error(f'解析 JSON 新聞失敗 ({source}): {e}')

        return news_items

    def _analyze_news(self, news_item: NewsItem):
        """
        分析新聞內容

        Parameters:
        -----------
        news_item : NewsItem
            新聞項目
        """
        text = news_item.title + ' ' + news_item.summary

        # 識別股票
        stocks = set()
        for pattern, stock_id in self.stock_patterns.items():
            if pattern in text:
                stocks.add(stock_id)
        news_item.stocks = list(stocks)

        # 情緒分析
        positive_count = sum(1 for kw in POSITIVE_KEYWORDS if kw in text)
        negative_count = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text)

        if positive_count > negative_count + 1:
            news_item.sentiment = 'positive'
        elif negative_count > positive_count + 1:
            news_item.sentiment = 'negative'
        else:
            news_item.sentiment = 'neutral'

        # 提取關鍵字
        keywords = []
        for kw in POSITIVE_KEYWORDS + NEGATIVE_KEYWORDS:
            if kw in text:
                keywords.append(kw)
        news_item.keywords = keywords[:5]  # 最多 5 個

    def fetch_all_feeds(self, feed_keys: List[str] = None) -> List[NewsItem]:
        """
        抓取所有 RSS Feed

        Parameters:
        -----------
        feed_keys : List[str], optional
            指定的 Feed 鍵值列表，None 表示全部

        Returns:
        --------
        List[NewsItem]
            所有新聞列表
        """
        if feed_keys is None:
            feed_keys = list(RSS_FEEDS.keys())

        all_news = []
        for feed_key in feed_keys:
            news_items = self.fetch_feed(feed_key)
            all_news.extend(news_items)

        # 按時間排序
        all_news.sort(key=lambda x: x.published, reverse=True)
        self.news_cache = all_news

        # 儲存快取
        self._save_cache()

        return all_news

    def _save_cache(self):
        """儲存新聞快取"""
        try:
            cache_data = {
                'updated_at': datetime.now().isoformat(),
                'news': [n.to_dict() for n in self.news_cache]
            }
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            logger.info(f'新聞快取已儲存: {len(self.news_cache)} 則')
        except Exception as e:
            logger.error(f'儲存新聞快取失敗: {e}')

    def load_cache(self) -> List[NewsItem]:
        """載入新聞快取"""
        if not self.cache_file.exists():
            return []

        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            news_items = []
            for n in cache_data.get('news', []):
                news_items.append(NewsItem(
                    title=n['title'],
                    link=n['link'],
                    source=n['source'],
                    published=datetime.fromisoformat(n['published']),
                    summary=n.get('summary', ''),
                    stocks=n.get('stocks', []),
                    sentiment=n.get('sentiment', 'neutral'),
                    keywords=n.get('keywords', []),
                ))

            self.news_cache = news_items
            return news_items

        except Exception as e:
            logger.error(f'載入新聞快取失敗: {e}')
            return []

    def get_stock_news(self, stock_id: str, hours: int = 24) -> List[NewsItem]:
        """
        取得特定股票的相關新聞

        Parameters:
        -----------
        stock_id : str
            股票代碼
        hours : int
            最近幾小時內的新聞

        Returns:
        --------
        List[NewsItem]
            相關新聞列表
        """
        cutoff = datetime.now() - timedelta(hours=hours)

        return [
            n for n in self.news_cache
            if stock_id in n.stocks and n.published >= cutoff
        ]

    def get_positive_news(self, hours: int = 24) -> List[NewsItem]:
        """取得利多新聞"""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [
            n for n in self.news_cache
            if n.sentiment == 'positive' and n.published >= cutoff
        ]

    def get_negative_news(self, hours: int = 24) -> List[NewsItem]:
        """取得利空新聞"""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [
            n for n in self.news_cache
            if n.sentiment == 'negative' and n.published >= cutoff
        ]

    def get_hot_stocks(self, hours: int = 24) -> Dict[str, int]:
        """
        取得熱門股票 (被提及次數)

        Returns:
        --------
        Dict[str, int]
            {股票代碼: 提及次數}
        """
        cutoff = datetime.now() - timedelta(hours=hours)
        stock_counts = {}

        for news in self.news_cache:
            if news.published >= cutoff:
                for stock_id in news.stocks:
                    stock_counts[stock_id] = stock_counts.get(stock_id, 0) + 1

        # 排序
        return dict(sorted(stock_counts.items(), key=lambda x: x[1], reverse=True))

    def generate_morning_report(self, refresh: bool = False) -> Dict:
        """
        產生每日晨報

        Parameters:
        -----------
        refresh : bool
            是否重新抓取新聞，預設為 False

        Returns:
        --------
        Dict
            晨報內容
        """
        # 只有在指定 refresh 時才重新抓取
        if refresh or not self.news_cache:
            self.fetch_all_feeds()

        # 使用全部快取新聞 (不限時間)
        all_positive = [n for n in self.news_cache if n.sentiment == 'positive']
        all_negative = [n for n in self.news_cache if n.sentiment == 'negative']

        report = {
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'total_news': len(self.news_cache),
                'positive_count': len(all_positive),
                'negative_count': len(all_negative),
            },
            'hot_stocks': [],
            'positive_news': [],
            'negative_news': [],
            'market_news': [],
        }

        # 熱門股票 (前 10) - 使用全部新聞
        stock_counts: Dict[str, int] = {}
        for news in self.news_cache:
            for stock_id in news.stocks:
                stock_counts[stock_id] = stock_counts.get(stock_id, 0) + 1

        sorted_stocks = sorted(stock_counts.items(), key=lambda x: x[1], reverse=True)
        for stock_id, count in sorted_stocks[:10]:
            stock_news = [n for n in self.news_cache if stock_id in n.stocks]
            sentiments = [n.sentiment for n in stock_news]
            positive = sentiments.count('positive')
            negative = sentiments.count('negative')

            report['hot_stocks'].append({
                'stock_id': stock_id,
                'mention_count': count,
                'positive': positive,
                'negative': negative,
                'sentiment': 'positive' if positive > negative else ('negative' if negative > positive else 'neutral'),
            })

        # 利多新聞 (前 5) - 使用全部新聞
        for news in all_positive[:5]:
            report['positive_news'].append({
                'title': news.title,
                'summary': news.summary,
                'source': news.source,
                'stocks': news.stocks,
                'keywords': news.keywords,
                'link': news.link,
            })

        # 利空新聞 (前 5) - 使用全部新聞
        for news in all_negative[:5]:
            report['negative_news'].append({
                'title': news.title,
                'summary': news.summary,
                'source': news.source,
                'stocks': news.stocks,
                'keywords': news.keywords,
                'link': news.link,
            })

        # 市場要聞 (最新 10 則) - 使用全部新聞
        market_news = sorted(self.news_cache, key=lambda x: x.published, reverse=True)[:10]
        for news in market_news:
            report['market_news'].append({
                'title': news.title,
                'summary': news.summary,
                'source': news.source,
                'published': news.published.strftime('%H:%M'),
                'sentiment': news.sentiment,
                'link': news.link,
            })

        return report

    def get_watchlist_news(self, stock_ids: List[str], hours: int = 48) -> List[NewsItem]:
        """
        取得自選股的相關新聞

        Parameters:
        -----------
        stock_ids : List[str]
            股票代碼列表
        hours : int
            最近幾小時

        Returns:
        --------
        List[NewsItem]
            相關新聞列表
        """
        cutoff = datetime.now() - timedelta(hours=hours)
        result = []

        for news in self.news_cache:
            if news.published >= cutoff:
                if any(s in stock_ids for s in news.stocks):
                    result.append(news)

        return result


def get_news_scanner(stock_info_df=None) -> NewsScanner:
    """取得新聞掃描器實例"""
    return NewsScanner(stock_info_df)
