"""
定时任务 - 每天早上7点生成并推送早报
"""
import asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
import pytz
import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from app.core.database import async_session_maker, init_db
from app.models.models import User
from app.services.brief_service import BriefGenerator
from app.services.push_service import PushDispatcher
from sqlalchemy import select

# 北京时区
BEIJING_TZ = pytz.timezone("Asia/Shanghai")


async def generate_and_push_briefs():
    """生成并推送所有用户的早报"""
    logger.info("🚀 开始生成早报...")
    
    async with async_session_maker() as db:
        # 获取所有活跃用户
        result = await db.execute(select(User).where(User.is_active == True))
        users = list(result.scalars().all())
        
        logger.info(f"📋 共 {len(users)} 个活跃用户")
        
        generator = BriefGenerator(db)
        dispatcher = PushDispatcher()
        
        for user in users:
            try:
                # 生成早报
                brief = await generator.generate_brief_for_user(user)
                logger.info(f"✅ 用户 {user.username} 早报生成成功")
                
                # 推送早报
                success = await dispatcher.push_to_user(user, brief.content)
                
                if success:
                    # 标记已发送
                    from app.models.models import PushChannel
                    brief.sent = True
                    brief.sent_at = datetime.utcnow()
                    brief.sent_channel = user.preferred_push_channel
                    await db.commit()
                    logger.info(f"📤 用户 {user.username} 早报推送成功")
                else:
                    logger.warning(f"⚠️ 用户 {user.username} 早报推送失败")
                
            except Exception as e:
                logger.error(f"❌ 用户 {user.username} 早报处理失败: {e}")
    
    logger.info("✅ 早报任务完成")


def run_scheduler():
    """运行定时任务调度器"""
    scheduler = AsyncIOScheduler(timezone=BEIJING_TZ)
    
    # 每天早上7点执行
    scheduler.add_job(
        generate_and_push_briefs,
        CronTrigger(hour=7, minute=0, timezone=BEIJING_TZ),
        id="generate_briefs",
        name="生成并推送早报",
        replace_existing=True
    )
    
    logger.info("📅 定时任务调度器已启动")
    logger.info("⏰ 早报生成时间: 每天 07:00 (北京时间)")
    
    scheduler.start()
    
    try:
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("👋 调度器已停止")


if __name__ == "__main__":
    # 初始化数据库
    asyncio.run(init_db())
    
    # 启动调度器
    run_scheduler()
