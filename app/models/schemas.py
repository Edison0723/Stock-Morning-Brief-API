"""
Pydantic 数据模型（API 请求/响应）
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


# ==================== 用户相关 ====================

class PushChannelEnum(str, Enum):
    FEISHU = "feishu"
    DINGTALK = "dingtalk"
    WECHAT = "wechat"
    EMAIL = "email"


class UserCreate(BaseModel):
    """用户注册请求"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    nickname: Optional[str] = None
    
    @validator('username')
    def username_alphanumeric(cls, v):
        if not v.replace('_', '').isalnum():
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v


class UserLogin(BaseModel):
    """用户登录请求"""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    email: str
    username: str
    nickname: Optional[str]
    is_active: bool
    is_premium: bool
    preferred_push_channel: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """用户信息更新"""
    nickname: Optional[str] = None
    phone: Optional[str] = None
    preferred_push_channel: Optional[PushChannelEnum] = None
    push_webhook: Optional[str] = None
    push_time: Optional[str] = None
    data_retention_days: Optional[int] = Field(None, ge=7, le=365)
    allow_analytics: Optional[bool] = None


class Token(BaseModel):
    """JWT Token响应"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ==================== 订阅相关 ====================

class SubscriptionType(str, Enum):
    SECTOR = "sector"
    STOCK = "stock"


class SubscriptionCreate(BaseModel):
    """创建订阅请求"""
    sub_type: SubscriptionType
    sub_code: str = Field(..., min_length=1, max_length=50)
    sub_name: str = Field(..., min_length=1, max_length=100)
    alert_threshold: Optional[int] = Field(3, ge=1, le=20)
    keywords: Optional[List[str]] = None


class SubscriptionResponse(BaseModel):
    """订阅信息响应"""
    id: int
    sub_type: str
    sub_code: str
    sub_name: str
    alert_threshold: int
    keywords: Optional[List[str]]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class SubscriptionUpdate(BaseModel):
    """更新订阅请求"""
    alert_threshold: Optional[int] = Field(None, ge=1, le=20)
    keywords: Optional[List[str]] = None
    is_active: Optional[bool] = None


# ==================== 早报相关 ====================

class BriefResponse(BaseModel):
    """早报响应"""
    id: int
    brief_date: datetime
    content: str
    html_content: Optional[str]
    news_count: int
    stocks_covered: Optional[List[str]]
    sectors_covered: Optional[List[str]]
    sent: bool
    sent_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


class BriefGenerateRequest(BaseModel):
    """手动生成早报请求"""
    date: Optional[str] = None  # YYYY-MM-DD 格式，默认昨天
    force_refresh: bool = False  # 是否强制刷新数据


# ==================== 新闻相关 ====================

class NewsItemResponse(BaseModel):
    """新闻条目响应"""
    id: int
    title: str
    content: Optional[str]
    summary: Optional[str]
    source: str
    source_url: str
    related_stocks: Optional[List[str]]
    related_sectors: Optional[List[str]]
    publish_time: Optional[datetime]
    verified: bool
    verify_score: int
    sentiment: Optional[str]
    importance: int
    
    class Config:
        from_attributes = True


class NewsQueryRequest(BaseModel):
    """新闻查询请求"""
    keywords: Optional[List[str]] = None
    stocks: Optional[List[str]] = None
    sectors: Optional[List[str]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    limit: int = Field(20, ge=1, le=100)


# ==================== 通用响应 ====================

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
    detail: Optional[str] = None


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


class PaginatedResponse(BaseModel):
    """分页响应"""
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
