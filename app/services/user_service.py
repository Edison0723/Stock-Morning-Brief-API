"""
用户管理服务
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime

from app.models.models import User, Subscription, PushChannel
from app.models.schemas import UserCreate, UserUpdate, SubscriptionCreate, SubscriptionUpdate
from app.core.auth import get_password_hash, verify_password
from app.core.config import get_settings

settings = get_settings()


class UserService:
    """用户服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, user_data: UserCreate) -> User:
        """创建新用户"""
        # 检查用户数量限制
        result = await self.db.execute(select(User))
        user_count = len(result.scalars().all())
        if user_count >= settings.MAX_USERS:
            raise ValueError(f"已达到最大用户数限制 ({settings.MAX_USERS})")
        
        # 检查邮箱是否已存在
        result = await self.db.execute(select(User).where(User.email == user_data.email))
        if result.scalar_one_or_none():
            raise ValueError("邮箱已被注册")
        
        # 检查用户名是否已存在
        result = await self.db.execute(select(User).where(User.username == user_data.username))
        if result.scalar_one_or_none():
            raise ValueError("用户名已被使用")
        
        # 创建用户
        user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=get_password_hash(user_data.password),
            nickname=user_data.nickname or user_data.username,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """验证用户登录"""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        
        # 更新最后登录时间
        user.last_login_at = datetime.utcnow()
        await self.db.flush()
        
        return user
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    async def update_user(self, user_id: int, user_data: UserUpdate) -> User:
        """更新用户信息"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            raise ValueError("用户不存在")
        
        update_data = user_data.dict(exclude_unset=True)
        
        # 转换PushChannel枚举
        if 'preferred_push_channel' in update_data:
            update_data['preferred_push_channel'] = PushChannel(update_data['preferred_push_channel'].value)
        
        for key, value in update_data.items():
            setattr(user, key, value)
        
        await self.db.flush()
        await self.db.refresh(user)
        return user
    
    async def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """修改密码"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            raise ValueError("用户不存在")
        
        if not verify_password(old_password, user.hashed_password):
            raise ValueError("原密码错误")
        
        user.hashed_password = get_password_hash(new_password)
        await self.db.flush()
        return True


class SubscriptionService:
    """订阅服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_subscription(self, user_id: int, sub_data: SubscriptionCreate) -> Subscription:
        """创建订阅"""
        # 检查订阅数量限制
        result = await self.db.execute(
            select(Subscription).where(Subscription.user_id == user_id)
        )
        sub_count = len(result.scalars().all())
        
        if sub_data.sub_type.value == "stock" and sub_count >= settings.MAX_STOCKS_PER_USER:
            raise ValueError(f"已达到股票订阅数量上限 ({settings.MAX_STOCKS_PER_USER})")
        if sub_data.sub_type.value == "sector" and sub_count >= settings.MAX_SECTORS_PER_USER:
            raise ValueError(f"已达到板块订阅数量上限 ({settings.MAX_SECTORS_PER_USER})")
        
        # 检查是否已订阅
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.user_id == user_id,
                    Subscription.sub_code == sub_data.sub_code
                )
            )
        )
        if result.scalar_one_or_none():
            raise ValueError("已订阅该股票/板块")
        
        subscription = Subscription(
            user_id=user_id,
            sub_type=sub_data.sub_type.value,
            sub_code=sub_data.sub_code,
            sub_name=sub_data.sub_name,
            alert_threshold=sub_data.alert_threshold or 3,
            keywords=sub_data.keywords,
        )
        self.db.add(subscription)
        await self.db.flush()
        await self.db.refresh(subscription)
        return subscription
    
    async def get_user_subscriptions(self, user_id: int, sub_type: Optional[str] = None) -> List[Subscription]:
        """获取用户订阅列表"""
        query = select(Subscription).where(Subscription.user_id == user_id)
        if sub_type:
            query = query.where(Subscription.sub_type == sub_type)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_subscription(self, sub_id: int, user_id: int, sub_data: SubscriptionUpdate) -> Subscription:
        """更新订阅配置"""
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.id == sub_id,
                    Subscription.user_id == user_id
                )
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("订阅不存在")
        
        update_data = sub_data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(subscription, key, value)
        
        await self.db.flush()
        await self.db.refresh(subscription)
        return subscription
    
    async def delete_subscription(self, sub_id: int, user_id: int) -> bool:
        """删除订阅"""
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.id == sub_id,
                    Subscription.user_id == user_id
                )
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            raise ValueError("订阅不存在")
        
        await self.db.delete(subscription)
        await self.db.flush()
        return True
    
    async def get_active_subscriptions_by_code(self, sub_code: str) -> List[Subscription]:
        """获取订阅了某股票/板块的所有活跃订阅"""
        result = await self.db.execute(
            select(Subscription).where(
                and_(
                    Subscription.sub_code == sub_code,
                    Subscription.is_active == True
                )
            )
        )
        return list(result.scalars().all())
