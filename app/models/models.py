"""
数据库模型定义
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()


class PushChannel(enum.Enum):
    """推送渠道枚举"""
    FEISHU = "feishu"
    DINGTALK = "dingtalk"
    WECHAT = "wechat"
    EMAIL = "email"


class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # 用户信息
    nickname = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    
    # 订阅配置
    preferred_push_channel = Column(SQLEnum(PushChannel), default=PushChannel.FEISHU)
    push_webhook = Column(String(500), nullable=True)  # 自定义webhook
    push_time = Column(String(10), default="07:00")  # 推送时间
    
    # 隐私设置
    data_retention_days = Column(Integer, default=30)  # 数据保留天数
    allow_analytics = Column(Boolean, default=False)  # 是否允许匿名数据分析
    
    # 状态
    is_active = Column(Boolean, default=True)
    is_premium = Column(Boolean, default=False)  # 付费用户
    premium_expire_at = Column(DateTime, nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_login_at = Column(DateTime, nullable=True)
    
    # 关系
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    briefs = relationship("Brief", back_populates="user", cascade="all, delete-orphan")


class Subscription(Base):
    """订阅配置表"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 订阅类型
    sub_type = Column(String(20), nullable=False)  # "sector" 或 "stock"
    sub_code = Column(String(50), nullable=False)  # 板块代码 或 股票代码
    sub_name = Column(String(100), nullable=False)  # 显示名称
    
    # 监控配置
    alert_threshold = Column(Integer, default=3)  # 新闻数量阈值
    keywords = Column(JSON, nullable=True)  # 额外关键词过滤
    
    # 状态
    is_active = Column(Boolean, default=True)
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # 关系
    user = relationship("User", back_populates="subscriptions")


class NewsItem(Base):
    """新闻条目表"""
    __tablename__ = "news_items"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 新闻内容
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)  # AI生成的摘要
    source = Column(String(50), nullable=False)  # 数据源
    source_url = Column(String(1000), nullable=False, unique=True)
    
    # 分类
    related_stocks = Column(JSON, nullable=True)  # 关联股票代码列表
    related_sectors = Column(JSON, nullable=True)  # 关联板块列表
    
    # 元数据
    publish_time = Column(DateTime, nullable=True)
    crawl_time = Column(DateTime, server_default=func.now())
    
    # 验证状态
    verified = Column(Boolean, default=False)
    verify_score = Column(Integer, default=0)  # 可信度评分 0-100
    cross_sources = Column(JSON, nullable=True)  # 交叉验证的其他来源
    
    # AI分析
    sentiment = Column(String(20), nullable=True)  # positive/negative/neutral
    importance = Column(Integer, default=5)  # 重要性评分 1-10
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now())


class Brief(Base):
    """早报表"""
    __tablename__ = "briefs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 早报内容
    brief_date = Column(DateTime, nullable=False)  # 早报日期
    content = Column(Text, nullable=False)  # 早报内容 (Markdown格式)
    html_content = Column(Text, nullable=True)  # HTML格式内容
    
    # 元数据
    news_count = Column(Integer, default=0)
    stocks_covered = Column(JSON, nullable=True)  # 覆盖的股票
    sectors_covered = Column(JSON, nullable=True)  # 覆盖的板块
    
    # 状态
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    sent_channel = Column(SQLEnum(PushChannel), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now())
    
    # 关系
    user = relationship("User", back_populates="briefs")


class APILog(Base):
    """API调用日志表"""
    __tablename__ = "api_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    endpoint = Column(String(200), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer, nullable=False)
    
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    request_time = Column(DateTime, server_default=func.now())
    response_time_ms = Column(Integer, nullable=True)
    
    # 错误信息
    error_message = Column(Text, nullable=True)
