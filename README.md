# 📊 Stock Morning Brief API

智能股市早报服务 - 每天早上7点自动生成个性化股市早报

## ✨ 功能特点

- 🔔 **自动抓取多源财经新闻** - 东方财富、腾讯财经、财联社、新浪财经
- ✅ **交叉验证新闻真实性** - 多源比对确保信息可靠
- 🤖 **AI智能分析与摘要** - 自动生成结构化早报
- 💬 **AI实时对话交互** - 智能问答、股票分析、板块解读
- 📱 **多渠道推送** - 飞书、钉钉、微信企业号
- 👤 **个性化订阅配置** - 自定义关注的股票和板块

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/Edison0723/Stock-Morning-Brief-API.git
cd Stock-Morning-Brief-API
```

### 2. 安装依赖

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的配置
```

### 4. 初始化数据库

```bash
python scripts/init_db.py
```

### 5. 启动服务

**启动 API 服务：**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**启动定时任务：**
```bash
python -m app.scheduler
```

### 6. 访问 API 文档

打开浏览器访问：http://localhost:8000/docs

---

## 🤖 AI 交互功能

### 对话接口

#### 1. 通用对话
```http
POST /api/v1/chat
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "今天新能源板块怎么样？",
  "history": []
}
```

**响应示例：**
```json
{
  "reply": "今天新能源板块整体表现活跃...",
  "timestamp": "2024-01-15T10:30:00"
}
```

#### 2. 股票分析
```http
POST /api/v1/chat/analyze-stock
Authorization: Bearer <token>
Content-Type: application/json

{
  "stock_code": "300750",
  "stock_name": "宁德时代"
}
```

**响应示例：**
```json
{
  "stock_code": "300750",
  "stock_name": "宁德时代",
  "analysis": "宁德时代作为全球动力电池龙头...",
  "timestamp": "2024-01-15T10:30:00"
}
```

#### 3. 板块分析
```http
POST /api/v1/chat/analyze-sector
Authorization: Bearer <token>
Content-Type: application/json

{
  "sector_name": "半导体"
}
```

**响应示例：**
```json
{
  "sector_name": "半导体",
  "analysis": "半导体板块近期受到AI芯片需求拉动...",
  "timestamp": "2024-01-15T10:30:00"
}
```

### AI 后端配置

支持多种 AI 后端，通过环境变量配置：

```bash
# 选择 AI 后端：openai, deepseek, zhipu, qwen, ollama
AI_BACKEND=deepseek

# DeepSeek（推荐，性价比高）
DEEPSEEK_API_KEY=your_deepseek_api_key
AI_MODEL=deepseek-chat

# OpenAI
OPENAI_API_KEY=your_openai_api_key
AI_MODEL=gpt-4-turbo-preview

# 智谱 AI
ZHIPU_API_KEY=your_zhipu_api_key
AI_MODEL=glm-4

# 通义千问
QWEN_API_KEY=your_qwen_api_key
AI_MODEL=qwen-turbo

# Ollama 本地部署
OLLAMA_BASE_URL=http://localhost:11434
AI_MODEL=llama3
```

---

## 📋 API 端点

### 认证
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录

### 用户
- `GET /api/v1/users/me` - 获取当前用户信息
- `PATCH /api/v1/users/me` - 更新用户信息

### 订阅
- `GET /api/v1/subscriptions` - 获取订阅列表
- `POST /api/v1/subscriptions` - 创建订阅
- `PATCH /api/v1/subscriptions/{id}` - 更新订阅
- `DELETE /api/v1/subscriptions/{id}` - 删除订阅

### 早报
- `GET /api/v1/briefs` - 获取历史早报
- `GET /api/v1/briefs/{id}` - 获取指定早报
- `POST /api/v1/briefs/generate` - 手动生成早报
- `POST /api/v1/briefs/{id}/send` - 发送早报

### 新闻
- `GET /api/v1/news/latest` - 获取最新新闻

### AI 对话
- `POST /api/v1/chat` - 与 AI 对话
- `POST /api/v1/chat/analyze-stock` - AI 分析股票
- `POST /api/v1/chat/analyze-sector` - AI 分析板块

### 系统
- `GET /api/v1/health` - 健康检查
- `GET /api/v1/sectors` - 获取支持的板块列表

---

## ⚙️ 配置说明

### 环境变量

| 变量名 | 说明 | 必填 |
|--------|------|------|
| SECRET_KEY | JWT 密钥 | ✅ |
| AI_BACKEND | AI 后端 (openai/deepseek/zhipu/qwen/ollama) | ✅ |
| AI_API_KEY | AI API 密钥（根据后端选择对应 Key） | ✅ |
| DATABASE_URL | 数据库连接地址 | ✅ |
| FEISHU_WEBHOOK | 飞书机器人 Webhook | 飞书推送必填 |
| DINGTALK_WEBHOOK | 钉钉机器人 Webhook | 钉钉推送必填 |

### 支持的板块

```
新能源、半导体、医药、消费、科技、金融、地产、军工、周期
```

---

## 🏗️ 项目结构

```
stock-morning-brief/
├── app/
│   ├── api/
│   │   └── routes.py          # API 路由
│   ├── core/
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # 数据库连接
│   │   └── auth.py            # 认证模块
│   ├── models/
│   │   ├── models.py          # 数据库模型
│   │   └── schemas.py         # Pydantic 模型
│   ├── services/
│   │   ├── user_service.py    # 用户服务
│   │   ├── news_scraper.py    # 新闻抓取
│   │   ├── ai_analyzer.py     # AI 分析
│   │   ├── chat_service.py    # AI 对话服务
│   │   ├── brief_service.py   # 早报生成
│   │   └── push_service.py    # 推送服务
│   ├── main.py                # 应用入口
│   └── scheduler.py           # 定时任务
├── scripts/
│   └── init_db.py             # 数据库初始化
├── tests/                     # 测试目录
├── requirements.txt           # 依赖列表
├── .env.example               # 环境变量示例
└── README.md                  # 项目说明
```

---

## 📱 推送配置

### 飞书

1. 创建飞书群机器人
2. 获取 Webhook URL
3. 配置到环境变量 `FEISHU_WEBHOOK`

### 钉钉

1. 创建钉钉群机器人
2. 获取 Webhook URL
3. （可选）配置加签密钥

---

## 🔒 安全建议

1. **生产环境务必修改 SECRET_KEY**
2. 使用 HTTPS
3. 配置数据库访问控制
4. 定期备份数据库
5. 监控 API 调用日志

---

## 📄 License

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 🔗 GitHub

https://github.com/Edison0723/Stock-Morning-Brief-API
