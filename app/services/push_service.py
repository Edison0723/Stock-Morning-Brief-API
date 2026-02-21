"""
推送服务 - 支持飞书、钉钉、微信
"""
import hashlib
import hmac
import base64
import time
import urllib.parse
from typing import Optional
import httpx
from loguru import logger

from app.models.models import User, PushChannel
from app.core.config import get_settings

settings = get_settings()


class PushService:
    """推送服务基类"""
    
    async def send(self, content: str, **kwargs) -> bool:
        raise NotImplementedError


class FeishuPusher(PushService):
    """飞书推送"""
    
    def __init__(self, app_id: str = None, app_secret: str = None, webhook: str = None):
        self.app_id = app_id or getattr(settings, 'FEISHU_APP_ID', None)
        self.app_secret = app_secret or getattr(settings, 'FEISHU_APP_SECRET', None)
        self.webhook = webhook or getattr(settings, 'FEISHU_WEBHOOK', None)
        self.base_url = "https://open.feishu.cn/open-apis"
        self._tenant_access_token = None
    
    async def get_tenant_access_token(self) -> str:
        """获取 tenant_access_token"""
        if self._tenant_access_token:
            return self._tenant_access_token
        
        url = f"{self.base_url}/auth/v3/tenant_access_token/internal"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json={
                "app_id": self.app_id,
                "app_secret": self.app_secret,
            })
            data = response.json()
        
        if data.get("code") == 0:
            self._tenant_access_token = data.get("tenant_access_token")
            return self._tenant_access_token
        
        raise Exception(f"获取飞书token失败: {data}")
    
    async def send_webhook(self, webhook_url: str, content: str) -> bool:
        """通过Webhook发送消息"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(webhook_url, json={
                    "msg_type": "interactive",
                    "card": {
                        "header": {
                            "title": {
                                "tag": "plain_text",
                                "content": "📊 股市早报"
                            },
                            "template": "blue"
                        },
                        "elements": [
                            {
                                "tag": "markdown",
                                "content": content[:3000]  # 飞书消息长度限制
                            }
                        ]
                    }
                })
                result = response.json()
                return result.get("code") == 0
        except Exception as e:
            logger.error(f"飞书推送失败: {e}")
            return False
    
    async def send(self, content: str, webhook_url: str = None, **kwargs) -> bool:
        """发送消息"""
        # 优先使用传入的 webhook_url，其次使用配置的 webhook
        url = webhook_url or self.webhook
        if url:
            return await self.send_webhook(url, content)
        return False


class DingTalkPusher(PushService):
    """钉钉推送"""
    
    def __init__(self, webhook: str = None, secret: str = None):
        self.webhook = webhook or settings.DINGTALK_WEBHOOK
        self.secret = secret or settings.DINGTALK_SECRET
    
    def _sign(self) -> str:
        """生成签名"""
        timestamp = str(round(time.time() * 1000))
        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            self.secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        return timestamp, sign
    
    async def send(self, content: str, **kwargs) -> bool:
        """发送消息"""
        if not self.webhook:
            logger.warning("钉钉Webhook未配置")
            return False
        
        try:
            url = self.webhook
            if self.secret:
                timestamp, sign = self._sign()
                url = f"{url}&timestamp={timestamp}&sign={sign}"
            
            # 钉钉消息格式
            # 截取前2000字符（Markdown限制）
            content_text = content[:2000]
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json={
                    "msgtype": "markdown",
                    "markdown": {
                        "title": "📊 股市早报",
                        "text": content_text
                    }
                })
                result = response.json()
                return result.get("errcode") == 0
        except Exception as e:
            logger.error(f"钉钉推送失败: {e}")
            return False


class WeChatPusher(PushService):
    """微信企业号推送"""
    
    def __init__(self, app_id: str = None, app_secret: str = None):
        self.app_id = app_id or settings.WECHAT_APP_ID
        self.app_secret = app_secret or settings.WECHAT_APP_SECRET
        self.base_url = "https://qyapi.weixin.qq.com/cgi-bin"
        self._access_token = None
    
    async def get_access_token(self) -> str:
        """获取 access_token"""
        if self._access_token:
            return self._access_token
        
        url = f"{self.base_url}/gettoken"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params={
                "corpid": self.app_id,
                "corpsecret": self.app_secret,
            })
            data = response.json()
        
        if data.get("errcode") == 0:
            self._access_token = data.get("access_token")
            return self._access_token
        
        raise Exception(f"获取微信token失败: {data}")
    
    async def send(self, content: str, user_id: str = None, **kwargs) -> bool:
        """发送消息"""
        if not self.app_id or not self.app_secret:
            logger.warning("微信企业号未配置")
            return False
        
        try:
            token = await self.get_access_token()
            url = f"{self.base_url}/message/send?access_token={token}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json={
                    "touser": user_id or "@all",
                    "msgtype": "markdown",
                    "agentid": 1000001,  # 需要配置
                    "markdown": {
                        "content": content[:2048]
                    }
                })
                result = response.json()
                return result.get("errcode") == 0
        except Exception as e:
            logger.error(f"微信推送失败: {e}")
            return False


class PushDispatcher:
    """推送调度器"""
    
    def __init__(self):
        self.feishu = FeishuPusher()
        self.dingtalk = DingTalkPusher()
        self.wechat = WeChatPusher()
    
    async def push_to_user(self, user: User, content: str) -> bool:
        """根据用户配置推送"""
        channel = user.preferred_push_channel
        webhook = user.push_webhook
        
        if channel == PushChannel.FEISHU:
            return await self.feishu.send(content, webhook_url=webhook)
        elif channel == PushChannel.DINGTALK:
            return await self.dingtalk.send(content)
        elif channel == PushChannel.WECHAT:
            return await self.wechat.send(content)
        elif channel == PushChannel.EMAIL:
            # TODO: 邮件推送
            logger.warning("邮件推送暂未实现")
            return False
        else:
            # 默认尝试飞书（使用配置的全局 webhook）
            return await self.feishu.send(content, webhook_url=webhook)
