"""
AI 对话服务 - 实时交互
"""
from typing import List, Dict, Optional
from openai import AsyncOpenAI
from loguru import logger

from app.core.config import get_settings

settings = get_settings()


class AIChatService:
    """AI 对话服务"""
    
    def __init__(self):
        self.api_key = self._get_api_key()
        self.model = self._get_model()
        self.base_url = self._get_base_url()
        self._client = None
    
    def _get_api_key(self) -> Optional[str]:
        """获取 API Key"""
        if settings.AI_API_KEY:
            return settings.AI_API_KEY
        
        backend_keys = {
            "deepseek": settings.DEEPSEEK_API_KEY,
            "zhipu": settings.ZHIPU_API_KEY,
            "qwen": settings.QWEN_API_KEY,
            "ollama": None,
        }
        return backend_keys.get(settings.AI_BACKEND)
    
    def _get_model(self) -> str:
        """获取模型名称"""
        if settings.AI_MODEL:
            return settings.AI_MODEL
        
        default_models = {
            "deepseek": "deepseek-chat",
            "zhipu": "glm-4",
            "qwen": "qwen-turbo",
        }
        return default_models.get(settings.AI_BACKEND, "deepseek-chat")
    
    def _get_base_url(self) -> str:
        """获取 API 地址"""
        if settings.AI_BASE_URL:
            return settings.AI_BASE_URL
        
        backend_urls = {
            "deepseek": "https://api.deepseek.com/v1",
            "zhipu": "https://open.bigmodel.cn/api/paas/v4",
            "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        }
        return backend_urls.get(settings.AI_BACKEND, "https://api.deepseek.com/v1")
    
    @property
    def client(self) -> AsyncOpenAI:
        """延迟初始化客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                base_url=self.base_url,
                api_key=self.api_key,
            )
        return self._client
    
    async def chat(
        self,
        message: str,
        history: List[Dict] = None,
        context: str = None
    ) -> str:
        """
        AI 对话
        
        Args:
            message: 用户消息
            history: 对话历史 [{"role": "user/assistant", "content": "..."}]
            context: 上下文信息（如用户订阅的股票/板块）
        
        Returns:
            AI 回复
        """
        try:
            # 构建系统提示
            system_prompt = """你是一位专业的财经分析师和投资顾问。你的职责是：

1. 分析股票、板块、市场动态
2. 提供专业的投资建议（但不构成投资建议，仅供参考）
3. 解读财经新闻和政策
4. 回答用户的投资相关问题

请用专业但易懂的语言回复，保持客观中立。"""

            if context:
                system_prompt += f"\n\n用户当前关注的股票/板块：\n{context}"
            
            # 构建消息列表
            messages = [{"role": "system", "content": system_prompt}]
            
            if history:
                messages.extend(history)
            
            messages.append({"role": "user", "content": message})
            
            # 调用 AI
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=2000,
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"AI 对话失败: {e}")
            return f"抱歉，AI 服务暂时不可用。错误信息：{str(e)}"
    
    async def analyze_stock(self, stock_code: str, stock_name: str = None) -> str:
        """分析股票"""
        prompt = f"请分析股票 {stock_name or stock_code} 的投资价值，包括基本面、技术面、风险点等。"
        return await self.chat(prompt)
    
    async def analyze_sector(self, sector_name: str) -> str:
        """分析板块"""
        prompt = f"请分析 {sector_name} 板块的当前形势、龙头股、投资机会和风险。"
        return await self.chat(prompt)
    
    async def answer_question(self, question: str, context: str = None) -> str:
        """回答问题"""
        return await self.chat(question, context=context)


# 全局实例
_chat_service = None

def get_chat_service() -> AIChatService:
    """获取 AI 对话服务实例"""
    global _chat_service
    if _chat_service is None:
        _chat_service = AIChatService()
    return _chat_service
