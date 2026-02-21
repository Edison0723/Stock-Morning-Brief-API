"""
AI分析与新闻处理服务 - 支持多种AI后端
"""
import asyncio
from typing import List, Dict, Optional
from datetime import datetime
from loguru import logger
import re
import json

from app.core.config import get_settings

settings = get_settings()


class AIAnalyzer:
    """AI分析服务 - 支持多种后端"""
    
    def __init__(self):
        self.backend = settings.AI_BACKEND.lower()
        self.api_key = self._get_api_key()
        self.model = self._get_model()
        self.base_url = self._get_base_url()
        self._client = None
    
    def _get_api_key(self) -> Optional[str]:
        """获取对应后端的API Key"""
        if settings.AI_API_KEY:
            return settings.AI_API_KEY
        
        backend_keys = {
            "openai": settings.OPENAI_API_KEY if hasattr(settings, 'OPENAI_API_KEY') else None,
            "deepseek": settings.DEEPSEEK_API_KEY,
            "zhipu": settings.ZHIPU_API_KEY,
            "qwen": settings.QWEN_API_KEY,
            "ollama": None,  # 本地不需要key
        }
        return backend_keys.get(self.backend)
    
    def _get_model(self) -> str:
        """获取对应后端的模型名称"""
        if settings.AI_MODEL and settings.AI_MODEL != "deepseek-chat":
            return settings.AI_MODEL
        
        default_models = {
            "openai": "gpt-4-turbo-preview",
            "deepseek": "deepseek-chat",
            "zhipu": "glm-4",
            "qwen": "qwen-turbo",
            "ollama": "llama3",
        }
        return default_models.get(self.backend, "deepseek-chat")
    
    def _get_base_url(self) -> str:
        """获取对应后端的API地址"""
        if settings.AI_BASE_URL:
            return settings.AI_BASE_URL
        
        backend_urls = {
            "openai": "https://api.openai.com/v1",
            "deepseek": "https://api.deepseek.com/v1",
            "zhipu": "https://open.bigmodel.cn/api/paas/v4",
            "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "ollama": settings.OLLAMA_BASE_URL,
        }
        return backend_urls.get(self.backend, "https://api.deepseek.com/v1")
    
    @property
    def client(self):
        """延迟初始化客户端（OpenAI兼容接口）"""
        if self._client is None:
            from openai import AsyncOpenAI
            
            if self.backend == "ollama":
                # Ollama 本地部署
                self._client = AsyncOpenAI(
                    base_url=f"{self.base_url}/v1",
                    api_key="ollama",  # Ollama 不需要真实key
                )
            else:
                # 其他兼容 OpenAI 接口的服务
                self._client = AsyncOpenAI(
                    base_url=self.base_url,
                    api_key=self.api_key,
                )
        return self._client
    
    async def summarize_news(self, news_items: List[Dict], max_items: int = 20) -> str:
        """生成新闻摘要"""
        if not self.api_key and self.backend != "ollama":
            logger.warning(f"AI后端 {self.backend} 未配置API Key，使用备选方案")
            return self._fallback_summary(news_items)
        
        # 构建新闻文本
        news_text = "\n\n".join([
            f"【{i+1}】{item.get('title', '')}\n{item.get('content', '')[:500]}"
            for i, item in enumerate(news_items[:max_items])
        ])
        
        prompt = f"""请对以下财经新闻进行摘要分析，按重要性排序，输出格式：

## 📊 市场要点
(列出3-5个最重要的市场动态，每条1-2句话)

## 📈 板块动态
(按板块分类，列出主要变化)

## ⚠️ 风险提示
(潜在风险点，如有)

## 📰 今日要闻
(按重要性列出5-10条新闻标题)

---
新闻内容：
{news_text}"""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一位专业的财经分析师，擅长从海量新闻中提炼关键信息。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"AI摘要生成失败 ({self.backend}): {e}")
            return self._fallback_summary(news_items)
    
    def _fallback_summary(self, news_items: List[Dict]) -> str:
        """备选摘要方案（无AI时）"""
        summary = "## 📰 今日要闻\n\n"
        for i, item in enumerate(news_items[:10], 1):
            title = item.get('title', '未知标题')
            source = item.get('source', '未知来源')
            url = item.get('source_url', '')
            summary += f"{i}. [{title}]({url}) _({source})_\n"
        return summary
    
    async def analyze_sentiment(self, text: str) -> str:
        """分析情感倾向"""
        if not self.api_key and self.backend != "ollama":
            return "neutral"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "分析以下财经文本的情感倾向，只返回: positive, negative, 或 neutral"},
                    {"role": "user", "content": text[:500]}
                ],
                temperature=0.3,
                max_tokens=10,
            )
            result = response.choices[0].message.content.strip().lower()
            if result in ["positive", "negative", "neutral"]:
                return result
            return "neutral"
        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            return "neutral"
    
    async def extract_entities(self, text: str) -> Dict:
        """提取实体（股票代码、板块、公司名）"""
        if not self.api_key and self.backend != "ollama":
            return {"stocks": [], "sectors": [], "companies": []}
        
        prompt = f"""从以下文本中提取：
1. 股票代码（如：000001、600036）
2. 行业板块（如：新能源、半导体、医药）
3. 公司名称

以JSON格式返回：
{{"stocks": [], "sectors": [], "companies": []}}

文本：
{text[:1000]}"""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个精确的实体提取工具，只返回JSON。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=200,
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"实体提取失败: {e}")
            return {"stocks": [], "sectors": [], "companies": []}


class NewsVerifier:
    """新闻验证服务"""
    
    def __init__(self):
        self.min_sources = 2  # 最少需要2个来源确认
    
    def verify_news(self, news_items: List[Dict]) -> List[Dict]:
        """交叉验证新闻真实性"""
        verified_news = []
        
        # 按标题聚类
        title_clusters = self._cluster_by_title(news_items)
        
        for cluster in title_clusters.values():
            # 如果多个来源报道同一事件，可信度更高
            sources = set(item.get('source', '') for item in cluster)
            
            main_news = cluster[0]
            verify_score = min(100, len(sources) * 30 + 40)
            
            main_news['verified'] = len(sources) >= self.min_sources
            main_news['verify_score'] = verify_score
            main_news['cross_sources'] = list(sources)
            
            verified_news.append(main_news)
        
        # 按可信度排序
        verified_news.sort(key=lambda x: x.get('verify_score', 0), reverse=True)
        
        return verified_news
    
    def _cluster_by_title(self, news_items: List[Dict]) -> Dict[str, List[Dict]]:
        """按标题相似度聚类"""
        clusters = {}
        
        for item in news_items:
            title = item.get('title', '').strip()
            if not title:
                continue
            
            # 提取标题关键词
            keywords = self._extract_keywords(title)
            cluster_key = ' '.join(sorted(keywords)[:5])
            
            if cluster_key not in clusters:
                clusters[cluster_key] = []
            clusters[cluster_key].append(item)
        
        return clusters
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取（去除停用词）
        stopwords = {'的', '了', '是', '在', '和', '与', '或', '等', '对', '中', '将', '为', '以', '及'}
        
        # 分词（简单按标点和空格分割）
        words = re.findall(r'[\w]+', text)
        
        keywords = [w for w in words if w not in stopwords and len(w) > 1]
        return keywords


class NewsFilter:
    """新闻过滤器"""
    
    def filter_by_keywords(self, news_items: List[Dict], keywords: List[str]) -> List[Dict]:
        """按关键词过滤"""
        if not keywords:
            return news_items
        
        filtered = []
        for item in news_items:
            text = f"{item.get('title', '')} {item.get('content', '')}"
            if any(kw.lower() in text.lower() for kw in keywords):
                filtered.append(item)
        
        return filtered
    
    def filter_by_stocks(self, news_items: List[Dict], stock_codes: List[str]) -> List[Dict]:
        """按股票代码过滤"""
        if not stock_codes:
            return news_items
        
        filtered = []
        for item in news_items:
            related = item.get('related_stocks', [])
            if any(code in related for code in stock_codes):
                filtered.append(item)
        
        return filtered
    
    def filter_by_sectors(self, news_items: List[Dict], sectors: List[str], sector_map: Dict) -> List[Dict]:
        """按板块过滤"""
        if not sectors:
            return news_items
        
        # 扩展板块关键词
        all_keywords = []
        for sector in sectors:
            all_keywords.append(sector)
            all_keywords.extend(sector_map.get(sector, []))
        
        filtered = []
        for item in news_items:
            text = f"{item.get('title', '')} {item.get('content', '')}"
            related = item.get('related_sectors', [])
            
            # 检查是否匹配
            if any(kw in text or kw in related for kw in all_keywords):
                filtered.append(item)
        
        return filtered
