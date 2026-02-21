"""
Stock Morning Brief API - 核心配置
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""
    
    # 基础配置
    APP_NAME: str = "Stock Morning Brief API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "sqlite+aiosqlite:///./stock_brief.db"
    # PostgreSQL: "postgresql+asyncpg://user:pass@localhost/dbname"
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # AI 配置 (支持多种后端)
    AI_BACKEND: str = "deepseek"  # openai / deepseek / zhipu / qwen / ollama
    AI_API_KEY: Optional[str] = None
    AI_BASE_URL: Optional[str] = None  # 自定义 API 地址
    AI_MODEL: str = "deepseek-chat"  # 模型名称

    # 各后端默认配置
    DEEPSEEK_API_KEY: Optional[str] = None
    ZHIPU_API_KEY: Optional[str] = None  # 智谱AI
    QWEN_API_KEY: Optional[str] = None  # 通义千问
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # 钉钉推送配置
    DINGTALK_WEBHOOK: Optional[str] = None
    DINGTALK_SECRET: Optional[str] = None
    
    # 飞书推送配置
    FEISHU_APP_ID: Optional[str] = None
    FEISHU_APP_SECRET: Optional[str] = None
    FEISHU_WEBHOOK: Optional[str] = None  # 飞书群机器人 Webhook
    
    # 微信推送配置
    WECHAT_APP_ID: Optional[str] = None
    WECHAT_APP_SECRET: Optional[str] = None
    
    # Redis 配置 (可选，用于任务队列)
    REDIS_URL: Optional[str] = None
    
    # 数据源配置
    NEWS_SOURCES: List[str] = [
        "eastmoney",  # 东方财富
        "tencent",    # 腾讯新闻
        "sina",       # 新浪财经
        "cls",        # 财联社
    ]
    
    # 早报生成时间 (UTC)
    BRIEF_HOUR: int = 23  # UTC 23:00 = 北京时间 07:00
    
    # 用户配额 (MVP阶段)
    MAX_USERS: int = 10
    MAX_STOCKS_PER_USER: int = 20
    MAX_SECTORS_PER_USER: int = 10
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 行业板块映射
SECTOR_MAP = {
    "新能源": ["光伏", "风电", "储能", "锂电池", "新能源车"],
    "半导体": ["芯片", "半导体设备", "封测", "材料"],
    "医药": ["创新药", "医疗器械", "中药", "生物制品"],
    "消费": ["白酒", "食品饮料", "家电", "美妆"],
    "科技": ["人工智能", "云计算", "大数据", "5G"],
    "金融": ["银行", "保险", "证券"],
    "地产": ["房地产开发", "物业", "建材"],
    "军工": ["国防军工", "航空航天"],
    "周期": ["煤炭", "钢铁", "有色金属", "化工"],
}

# 新闻源URL模板
NEWS_SOURCE_URLS = {
    "eastmoney": {
        "sector_news": "http://newsapi.eastmoney.com/kb/{}.html",
        "stock_news": "http://newsapi.eastmoney.com/kb/{}.html",
    },
    "tencent": {
        "sector_news": "https://new.qq.com/ch/finance/{}",
        "stock_news": "https://new.qq.com/search?query={}",
    },
    "sina": {
        "sector_news": "https://finance.sina.com.cn/realstock/company/{}/news.shtml",
        "stock_news": "https://finance.sina.com.cn/realstock/company/{}/news.shtml",
    },
    "cls": {
        "telegraph": "https://www.cls.cn/telegraph",
        "subject": "https://www.cls.cn/subject/{}",
    }
}
