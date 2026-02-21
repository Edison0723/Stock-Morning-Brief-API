"""
新闻数据抓取服务 - 使用 Brave Search API
"""
import asyncio
from typing import List, Dict, Optional
from datetime import datetime
import httpx
from loguru import logger

from app.core.config import get_settings

settings = get_settings()


class BraveSearchNews:
    """Brave Search 新闻搜索"""
    
    def __init__(self):
        self.api_key = getattr(settings, 'BRAVE_API_KEY', None) or "BSAnHrLdM5H3q5Cz9YVFqCLxTnXLFXz"
        self.base_url = "https://api.search.brave.com/res/v1/news/search"
    
    async def search_news(self, query: str, count: int = 20) -> List[Dict]:
        """搜索新闻"""
        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }
        params = {
            "q": query,
            "count": count,
            "search_lang": "zh-hans",
            "country": "cn",
            "freshness": "pd",  # 过去24小时
        }
        
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(self.base_url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                news_list = []
                for item in data.get("results", [])[:count]:
                    news_list.append({
                        "title": item.get("title", ""),
                        "content": item.get("description", ""),
                        "source": item.get("source", "brave"),
                        "source_url": item.get("url", ""),
                        "publish_time": datetime.now().isoformat(),
                    })
                
                return news_list
        except Exception as e:
            logger.error(f"Brave Search 失败: {e}")
            return []


class WebSearchNews:
    """网页搜索新闻（备用）"""
    
    def __init__(self):
        self.api_key = getattr(settings, 'BRAVE_API_KEY', None) or "BSAnHrLdM5H3q5Cz9YVFqCLxTnXLFXz"
        self.base_url = "https://api.search.brave.com/res/v1/web/search"
    
    async def search_news(self, query: str, count: int = 20) -> List[Dict]:
        """网页搜索"""
        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }
        params = {
            "q": query,
            "count": count,
            "search_lang": "zh-hans",
            "country": "cn",
            "freshness": "pd",
        }
        
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(self.base_url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                news_list = []
                for item in data.get("web", {}).get("results", [])[:count]:
                    news_list.append({
                        "title": item.get("title", ""),
                        "content": item.get("description", ""),
                        "source": item.get("source", "brave_web"),
                        "source_url": item.get("url", ""),
                        "publish_time": datetime.now().isoformat(),
                    })
                
                return news_list
        except Exception as e:
            logger.error(f"网页搜索失败: {e}")
            return []


class NewsAggregator:
    """新闻聚合器"""
    
    def __init__(self):
        self.brave_news = BraveSearchNews()
        self.web_search = WebSearchNews()
    
    async def collect_all_news(self, stocks: List[str] = None, sectors: List[str] = None) -> List[Dict]:
        """聚合所有新闻"""
        
        # 构建搜索查询
        queries = [
            "中国股市 今日新闻 财经",
            "A股市场 股票 行情",
            "财经新闻 股市动态",
        ]
        
        # 添加板块相关查询
        if sectors:
            for sector in sectors[:3]:
                queries.append(f"{sector}板块 股票 新闻")
        
        # 添加股票相关查询
        if stocks:
            for stock in stocks[:3]:
                queries.append(f"{stock}股票 新闻")
        
        # 并发搜索
        tasks = []
        for query in queries:
            tasks.append(self.web_search.search_news(query, 15))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 合并结果
        all_news = []
        for result in results:
            if isinstance(result, list):
                all_news.extend(result)
        
        # 去重
        unique_news = self._deduplicate(all_news)
        
        return unique_news
    
    def _deduplicate(self, news_list: List[Dict]) -> List[Dict]:
        """去重"""
        seen_titles = set()
        unique = []
        
        for news in news_list:
            title = news.get("title", "").strip()
            if not title or len(title) < 5:
                continue
            
            if title in seen_titles:
                continue
            
            seen_titles.add(title)
            unique.append(news)
        
        return unique
