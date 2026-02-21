"""
早报生成服务
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from app.models.models import Brief, User, Subscription, NewsItem, PushChannel
from app.services.news_scraper import NewsAggregator
from app.services.ai_analyzer import AIAnalyzer, NewsVerifier, NewsFilter
from app.core.config import get_settings, SECTOR_MAP

settings = get_settings()


class BriefGenerator:
    """早报生成器"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.aggregator = NewsAggregator()
        self.analyzer = AIAnalyzer()
        self.verifier = NewsVerifier()
        self.filter = NewsFilter()
    
    async def generate_brief_for_user(self, user: User, date: Optional[datetime] = None) -> Brief:
        """为用户生成早报"""
        if date is None:
            date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 获取用户订阅
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.user_id == user.id,
                    Subscription.is_active == True
                )
            )
        )
        subscriptions = list(result.scalars().all())
        
        # 提取订阅的股票和板块
        stock_codes = [s.sub_code for s in subscriptions if s.sub_type == "stock"]
        sectors = [s.sub_code for s in subscriptions if s.sub_type == "sector"]
        keywords = []
        for s in subscriptions:
            if s.keywords:
                keywords.extend(s.keywords)
        
        logger.info(f"为用户 {user.username} 生成早报: {len(stock_codes)}只股票, {len(sectors)}个板块")
        
        # 1. 抓取新闻
        raw_news = await self.aggregator.collect_all_news(
            stocks=stock_codes,
            sectors=sectors
        )
        
        # 2. 验证新闻
        verified_news = self.verifier.verify_news(raw_news)
        
        # 3. 过滤新闻
        filtered_news = verified_news
        if stock_codes:
            filtered_news = self.filter.filter_by_stocks(filtered_news, stock_codes)
        if sectors:
            filtered_news = self.filter.filter_by_sectors(filtered_news, sectors, SECTOR_MAP)
        if keywords:
            filtered_news = self.filter.filter_by_keywords(filtered_news, keywords)
        
        # 如果过滤后太少，使用验证后的原始新闻
        if len(filtered_news) < 5:
            filtered_news = verified_news[:30]
        
        # 4. AI分析
        ai_summary = await self.analyzer.summarize_news(filtered_news[:30])
        
        # 5. 生成早报内容
        brief_content = self._format_brief(
            user=user,
            news_items=filtered_news[:30],
            ai_summary=ai_summary,
            date=date
        )
        
        # 6. 保存早报
        brief = Brief(
            user_id=user.id,
            brief_date=date,
            content=brief_content,
            news_count=len(filtered_news),
            stocks_covered=stock_codes,
            sectors_covered=sectors,
            sent=False,
        )
        self.db.add(brief)
        await self.db.flush()
        await self.db.refresh(brief)
        
        return brief
    
    def _format_brief(self, user: User, news_items: List[Dict], ai_summary: str, date: datetime) -> str:
        """格式化早报内容"""
        beijing_date = date + timedelta(hours=8)
        date_str = beijing_date.strftime("%Y年%m月%d日")
        
        content = f"""# 📊 股市早报 - {date_str}

> 为您定制的股市早报，祝您投资顺利！

---

{ai_summary}

---

## 📋 详细新闻

"""
        
        # 添加新闻列表
        for i, news in enumerate(news_items[:15], 1):
            title = news.get('title', '')
            source = news.get('source', '')
            url = news.get('source_url', '')
            verified = news.get('verified', False)
            verify_score = news.get('verify_score', 0)
            sentiment = news.get('sentiment', 'neutral')
            
            # 验证标记
            verify_mark = ""
            if verified:
                verify_mark = f" ✅"
            elif verify_score >= 60:
                verify_mark = f" 🔍"
            
            # 情感标记
            sentiment_map = {
                "positive": "📈",
                "negative": "📉",
                "neutral": "➖"
            }
            sentiment_mark = sentiment_map.get(sentiment, "")
            
            content += f"{i}. [{title}]({url}) _({source})_{verify_mark} {sentiment_mark}\n"
        
        content += f"""
---

## 📝 说明

- ✅ 已验证：多个来源确认
- 🔍 待确认：单一来源
- 📈 利好消息
- 📉 利空消息
- ➖ 中性

---
*由 Stock Morning Brief API 自动生成*
*数据来源：东方财富、腾讯财经、财联社、新浪财经*
"""
        
        return content
    
    async def generate_all_briefs(self) -> List[Brief]:
        """为所有活跃用户生成早报"""
        # 获取所有活跃用户
        result = await self.db.execute(
            select(User).where(User.is_active == True)
        )
        users = list(result.scalars().all())
        
        briefs = []
        for user in users:
            try:
                brief = await self.generate_brief_for_user(user)
                briefs.append(brief)
                logger.info(f"用户 {user.username} 早报生成成功")
            except Exception as e:
                logger.error(f"用户 {user.username} 早报生成失败: {e}")
        
        return briefs


class BriefService:
    """早报服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.generator = BriefGenerator(db)
    
    async def get_user_briefs(self, user_id: int, limit: int = 7) -> List[Brief]:
        """获取用户历史早报"""
        result = await self.db.execute(
            select(Brief)
            .where(Brief.user_id == user_id)
            .order_by(Brief.brief_date.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_brief_by_id(self, brief_id: int, user_id: int) -> Optional[Brief]:
        """获取指定早报"""
        result = await self.db.execute(
            select(Brief).where(
                and_(
                    Brief.id == brief_id,
                    Brief.user_id == user_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def mark_brief_sent(self, brief_id: int, channel: PushChannel) -> bool:
        """标记早报已发送"""
        result = await self.db.execute(
            select(Brief).where(Brief.id == brief_id)
        )
        brief = result.scalar_one_or_none()
        
        if not brief:
            return False
        
        brief.sent = True
        brief.sent_at = datetime.utcnow()
        brief.sent_channel = channel
        
        await self.db.flush()
        return True
