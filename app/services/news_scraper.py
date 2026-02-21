"""
新闻数据抓取服务
"""
import asyncio
import re
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from urllib.parse import quote
import httpx
from bs4 import BeautifulSoup
from loguru import logger

from app.models.models import NewsItem
from app.core.config import get_settings, NEWS_SOURCE_URLS

settings = get_settings()


class NewsScraper:
    """新闻抓取器"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        self.timeout = httpx.Timeout(30.0, connect=10.0)
    
    async def fetch_url(self, url: str, params: dict = None) -> Optional[str]:
        """获取页面内容"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, headers=self.headers, params=params, follow_redirects=True)
                response.raise_for_status()
                return response.text
        except Exception as e:
            logger.error(f"请求失败 {url}: {e}")
            return None
    
    async def fetch_json(self, url: str, params: dict = None) -> Optional[dict]:
        """获取JSON数据"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, headers=self.headers, params=params, follow_redirects=True)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"请求JSON失败 {url}: {e}")
            return None


class EastMoneyScraper(NewsScraper):
    """东方财富新闻抓取"""
    
    # 东方财富新闻API
    NEWS_API = "http://newsapi.eastmoney.com/kb/{}_news_list.json"
    STOCK_NEWS_API = "http://newsapi.eastmoney.com/kb/{}_{}_news_list.json"
    
    async def get_sector_news(self, sector_code: str, limit: int = 20) -> List[Dict]:
        """获取板块新闻"""
        url = self.NEWS_API.format(sector_code)
        data = await self.fetch_json(url)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("data", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("digest", ""),
                "source": "eastmoney",
                "source_url": item.get("url", ""),
                "publish_time": item.get("showtime", ""),
            })
        
        return news_list
    
    async def get_stock_news(self, stock_code: str, limit: int = 20) -> List[Dict]:
        """获取个股新闻"""
        # 股票代码转换 (如: 000001 -> sz000001)
        if stock_code.startswith("6"):
            full_code = f"sh{stock_code}"
        else:
            full_code = f"sz{stock_code}"
        
        url = self.STOCK_NEWS_API.format(full_code, "gongsitoutiao")
        data = await self.fetch_json(url)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("data", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("digest", ""),
                "source": "eastmoney",
                "source_url": item.get("url", ""),
                "publish_time": item.get("showtime", ""),
                "related_stocks": [stock_code],
            })
        
        return news_list
    
    async def get_market_news(self, limit: int = 50) -> List[Dict]:
        """获取市场要闻"""
        url = "http://newsapi.eastmoney.com/kb/web_right_list.json"
        data = await self.fetch_json(url)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("data", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("digest", ""),
                "source": "eastmoney",
                "source_url": item.get("url", ""),
                "publish_time": item.get("showtime", ""),
            })
        
        return news_list


class TencentNewsScraper(NewsScraper):
    """腾讯新闻抓取"""
    
    FINANCE_NEWS_API = "https://i.news.qq.com/gw/pc_finance_list"
    
    async def get_finance_news(self, limit: int = 30) -> List[Dict]:
        """获取财经新闻"""
        params = {
            "page": 1,
            "page_size": limit,
        }
        data = await self.fetch_json(self.FINANCE_NEWS_API, params)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("list", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("abstract", ""),
                "source": "tencent",
                "source_url": item.get("url", ""),
                "publish_time": item.get("timestamp", ""),
            })
        
        return news_list


class CLSScraper(NewsScraper):
    """财联社电报抓取"""
    
    TELEGRAPH_URL = "https://www.cls.cn/nodeapi/telegraphs"
    
    async def get_telegraph(self, limit: int = 50) -> List[Dict]:
        """获取财联社电报"""
        params = {
            "app": "CailianpressWeb",
            "os": "web",
            "sv": "8.4.6",
            "rn": limit,
        }
        data = await self.fetch_json(self.TELEGRAPH_URL, params)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("data", {}).get("roll_data", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "source": "cls",
                "source_url": f"https://www.cls.cn/detail/{item.get('id', '')}",
                "publish_time": datetime.fromtimestamp(item.get("ctime", 0)).isoformat(),
            })
        
        return news_list


class SinaFinanceScraper(NewsScraper):
    """新浪财经抓取"""
    
    HOT_NEWS_API = "https://tousu.sina.com.cn/api/company/getHotNewsList"
    
    async def get_hot_news(self, limit: int = 30) -> List[Dict]:
        """获取热门财经新闻"""
        params = {
            "page": 1,
            "page_size": limit,
        }
        data = await self.fetch_json(self.HOT_NEWS_API, params)
        
        if not data:
            return []
        
        news_list = []
        for item in data.get("result", {}).get("data", [])[:limit]:
            news_list.append({
                "title": item.get("title", ""),
                "content": item.get("intro", ""),
                "source": "sina",
                "source_url": item.get("url", ""),
                "publish_time": item.get("ctime", ""),
            })
        
        return news_list


class NewsAggregator:
    """新闻聚合器"""
    
    def __init__(self):
        self.eastmoney = EastMoneyScraper()
        self.tencent = TencentNewsScraper()
        self.cls = CLSScraper()
        self.sina = SinaFinanceScraper()
    
    async def collect_all_news(self, stocks: List[str] = None, sectors: List[str] = None) -> List[Dict]:
        """聚合所有新闻"""
        tasks = []
        
        # 市场要闻
        tasks.append(self.eastmoney.get_market_news(30))
        tasks.append(self.tencent.get_finance_news(30))
        tasks.append(self.cls.get_telegraph(30))
        tasks.append(self.sina.get_hot_news(20))
        
        # 个股新闻
        if stocks:
            for stock in stocks[:5]:  # 限制并发数量
                tasks.append(self.eastmoney.get_stock_news(stock, 10))
        
        # 并发获取
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 合并结果
        all_news = []
        for result in results:
            if isinstance(result, list):
                all_news.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"抓取新闻失败: {result}")
        
        # 去重 (基于标题相似度)
        unique_news = self._deduplicate(all_news)
        
        return unique_news
    
    def _deduplicate(self, news_list: List[Dict]) -> List[Dict]:
        """去重"""
        seen_titles = set()
        unique = []
        
        for news in news_list:
            title = news.get("title", "").strip()
            if not title:
                continue
            
            # 简单去重：标题完全相同
            if title in seen_titles:
                continue
            
            seen_titles.add(title)
            unique.append(news)
        
        return unique
