"""
API路由定义
"""
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.auth import create_access_token, get_current_active_user
from app.models.models import User
from app.models.schemas import (
    UserCreate, UserLogin, UserResponse, UserUpdate, Token,
    SubscriptionCreate, SubscriptionResponse, SubscriptionUpdate,
    BriefResponse, BriefGenerateRequest,
    NewsItemResponse, NewsQueryRequest,
    MessageResponse, PaginatedResponse
)
from app.services.user_service import UserService, SubscriptionService
from app.services.brief_service import BriefService, BriefGenerator
from app.services.news_scraper import NewsAggregator
from app.services.ai_analyzer import NewsVerifier
from app.services.push_service import PushDispatcher
from app.services.chat_service import get_chat_service

# 创建路由
router = APIRouter()
push_dispatcher = PushDispatcher()


# ==================== 用户相关 ====================

@router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """用户注册"""
    user_service = UserService(db)
    try:
        user = await user_service.create_user(user_data)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/auth/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """用户登录"""
    user_service = UserService(db)
    user = await user_service.authenticate_user(credentials.email, credentials.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误"
        )
    
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token)


@router.get("/users/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """获取当前用户信息"""
    return current_user


@router.patch("/users/me", response_model=UserResponse)
async def update_current_user(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """更新当前用户信息"""
    user_service = UserService(db)
    try:
        user = await user_service.update_user(current_user.id, user_data)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 订阅相关 ====================

@router.get("/subscriptions", response_model=List[SubscriptionResponse])
async def list_subscriptions(
    sub_type: Optional[str] = Query(None, description="sector 或 stock"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """获取订阅列表"""
    sub_service = SubscriptionService(db)
    subscriptions = await sub_service.get_user_subscriptions(current_user.id, sub_type)
    return subscriptions


@router.post("/subscriptions", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
async def create_subscription(
    sub_data: SubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """创建订阅"""
    sub_service = SubscriptionService(db)
    try:
        subscription = await sub_service.create_subscription(current_user.id, sub_data)
        return subscription
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/subscriptions/{sub_id}", response_model=SubscriptionResponse)
async def update_subscription(
    sub_id: int,
    sub_data: SubscriptionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """更新订阅配置"""
    sub_service = SubscriptionService(db)
    try:
        subscription = await sub_service.update_subscription(sub_id, current_user.id, sub_data)
        return subscription
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/subscriptions/{sub_id}", response_model=MessageResponse)
async def delete_subscription(
    sub_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """删除订阅"""
    sub_service = SubscriptionService(db)
    try:
        await sub_service.delete_subscription(sub_id, current_user.id)
        return MessageResponse(message="订阅已删除")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ==================== 早报相关 ====================

@router.get("/briefs", response_model=List[BriefResponse])
async def list_briefs(
    limit: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """获取历史早报"""
    brief_service = BriefService(db)
    briefs = await brief_service.get_user_briefs(current_user.id, limit)
    return briefs


@router.get("/briefs/{brief_id}", response_model=BriefResponse)
async def get_brief(
    brief_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """获取指定早报"""
    brief_service = BriefService(db)
    brief = await brief_service.get_brief_by_id(brief_id, current_user.id)
    
    if not brief:
        raise HTTPException(status_code=404, detail="早报不存在")
    
    return brief


@router.post("/briefs/generate", response_model=BriefResponse)
async def generate_brief(
    request: BriefGenerateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """手动生成早报"""
    brief_service = BriefGenerator(db)
    
    # 解析日期
    brief_date = None
    if request.date:
        try:
            brief_date = datetime.strptime(request.date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")
    
    try:
        brief = await brief_service.generate_brief_for_user(current_user, brief_date)
        return brief
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成早报失败: {str(e)}")


@router.post("/briefs/{brief_id}/send", response_model=MessageResponse)
async def send_brief(
    brief_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """发送早报到用户配置的渠道"""
    brief_service = BriefService(db)
    brief = await brief_service.get_brief_by_id(brief_id, current_user.id)
    
    if not brief:
        raise HTTPException(status_code=404, detail="早报不存在")
    
    # 发送
    success = await push_dispatcher.push_to_user(current_user, brief.content)
    
    if success:
        await brief_service.mark_brief_sent(brief_id, current_user.preferred_push_channel)
        return MessageResponse(message="早报已发送")
    else:
        raise HTTPException(status_code=500, detail="发送失败，请检查推送配置")


# ==================== 新闻相关 ====================

@router.get("/news/latest", response_model=List[dict])
async def get_latest_news(
    limit: int = Query(20, ge=1, le=100),
    source: Optional[str] = Query(None, description="数据源: eastmoney, tencent, cls, sina"),
    current_user: User = Depends(get_current_active_user),
):
    """获取最新新闻（实时抓取）"""
    aggregator = NewsAggregator()
    verifier = NewsVerifier()
    
    try:
        # 抓取新闻
        raw_news = await aggregator.collect_all_news()
        
        # 验证
        verified_news = verifier.verify_news(raw_news)
        
        # 过滤来源
        if source:
            verified_news = [n for n in verified_news if n.get('source') == source]
        
        return verified_news[:limit]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取新闻失败: {str(e)}")


# ==================== AI 对话 ====================

@router.post("/chat", response_model=dict)
async def chat_with_ai(
    message: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """与 AI 对话"""
    user_message = message.get("message", "")
    history = message.get("history", [])
    
    if not user_message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    
    # 获取用户订阅作为上下文
    sub_service = SubscriptionService(db)
    subscriptions = await sub_service.get_user_subscriptions(current_user.id)
    
    context = ""
    if subscriptions:
        stocks = [s.sub_name for s in subscriptions if s.sub_type == "stock"]
        sectors = [s.sub_name for s in subscriptions if s.sub_type == "sector"]
        if stocks:
            context += f"关注股票：{', '.join(stocks)}\n"
        if sectors:
            context += f"关注板块：{', '.join(sectors)}"
    
    # AI 对话
    chat_service = get_chat_service()
    reply = await chat_service.answer_question(user_message, context=context)
    
    return {
        "reply": reply,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/chat/analyze-stock", response_model=dict)
async def analyze_stock(
    request: dict,
    current_user: User = Depends(get_current_active_user)
):
    """AI 分析股票"""
    stock_code = request.get("stock_code", "")
    stock_name = request.get("stock_name", "")
    
    if not stock_code:
        raise HTTPException(status_code=400, detail="股票代码不能为空")
    
    chat_service = get_chat_service()
    analysis = await chat_service.analyze_stock(stock_code, stock_name)
    
    return {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "analysis": analysis,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/chat/analyze-sector", response_model=dict)
async def analyze_sector(
    request: dict,
    current_user: User = Depends(get_current_active_user)
):
    """AI 分析板块"""
    sector_name = request.get("sector_name", "")
    
    if not sector_name:
        raise HTTPException(status_code=400, detail="板块名称不能为空")
    
    chat_service = get_chat_service()
    analysis = await chat_service.analyze_sector(sector_name)
    
    return {
        "sector_name": sector_name,
        "analysis": analysis,
        "timestamp": datetime.utcnow().isoformat()
    }


# ==================== 系统相关 ====================

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@router.get("/sectors")
async def list_sectors():
    """获取支持的板块列表"""
    from app.core.config import SECTOR_MAP
    return SECTOR_MAP
