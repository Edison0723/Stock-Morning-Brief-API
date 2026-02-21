"""
初始化脚本 - 创建管理员账号和示例数据
"""
import asyncio
import sys
import os

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from app.core.database import async_session_maker, init_db
from app.core.auth import get_password_hash
from app.models.models import User, Subscription, PushChannel

# 默认管理员账号
ADMIN_EMAIL = "admin@example.com"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123456"


async def init_admin():
    """创建管理员账号"""
    async with async_session_maker() as db:
        # 检查是否已存在
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.email == ADMIN_EMAIL))
        existing = result.scalar_one_or_none()
        
        if existing:
            print(f"✅ 管理员账号已存在: {ADMIN_EMAIL}")
            return existing
        
        # 创建管理员
        admin = User(
            email=ADMIN_EMAIL,
            username=ADMIN_USERNAME,
            hashed_password=get_password_hash(ADMIN_PASSWORD),
            nickname="管理员",
            is_active=True,
            is_premium=True,
            preferred_push_channel=PushChannel.FEISHU,
        )
        
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        
        print(f"✅ 管理员账号创建成功!")
        print(f"   邮箱: {ADMIN_EMAIL}")
        print(f"   密码: {ADMIN_PASSWORD}")
        print(f"   ⚠️  请登录后立即修改密码!")
        
        return admin


async def add_demo_subscriptions(user_id: int):
    """添加示例订阅"""
    async with async_session_maker() as db:
        # 示例板块订阅
        demo_sectors = [
            ("sector", "新能源", "新能源板块"),
            ("sector", "半导体", "半导体板块"),
            ("sector", "医药", "医药板块"),
        ]
        
        # 示例股票订阅
        demo_stocks = [
            ("stock", "600519", "贵州茅台"),
            ("stock", "000858", "五粮液"),
            ("stock", "300750", "宁德时代"),
        ]
        
        for sub_type, code, name in demo_sectors + demo_stocks:
            sub = Subscription(
                user_id=user_id,
                sub_type=sub_type,
                sub_code=code,
                sub_name=name,
                is_active=True,
            )
            db.add(sub)
        
        await db.commit()
        print(f"✅ 已添加 {len(demo_sectors) + len(demo_stocks)} 个示例订阅")


async def main():
    """主函数"""
    print("🚀 初始化 Stock Morning Brief API...")
    
    # 初始化数据库
    await init_db()
    print("✅ 数据库初始化完成")
    
    # 创建管理员
    admin = await init_admin()
    
    # 添加示例订阅
    if admin:
        await add_demo_subscriptions(admin.id)
    
    print("\n🎉 初始化完成!")
    print("\n📋 后续步骤:")
    print("   1. 启动API服务: uvicorn app.main:app --host 0.0.0.0 --port 8000")
    print("   2. 启动定时任务: python -m app.scheduler")
    print("   3. 访问API文档: http://localhost:8000/docs")
    print("   4. 使用管理员账号登录并修改密码")


if __name__ == "__main__":
    asyncio.run(main())
