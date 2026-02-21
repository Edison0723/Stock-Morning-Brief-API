# 📊 Stock Morning Brief API

智能股市早报服务 - 每天早上7点自动生成个性化股市早报

## ✨ 功能特点

- 🔔 **自动抓取多源财经新闻** - 东方财富、腾讯财经、财联社、新浪财经
- ✅ **交叉验证新闻真实性** - 多源比对确保信息可靠
- 🤖 **AI智能分析与摘要** - 自动生成结构化早报
- 📱 **多渠道推送** - 飞书、钉钉、微信企业号
- 👤 **个性化订阅配置** - 自定义关注的股票和板块

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-username/stock-morning-brief.git
cd stock-morning-brief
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

## ⚙️ 配置说明

### 环境变量

| 变量名 | 说明 | 必填 |
|--------|------|------|
| SECRET_KEY | JWT 密钥 | ✅ |
| OPENAI_API_KEY | OpenAI API 密钥 | ✅ |
| DATABASE_URL | 数据库连接地址 | ✅ |
| FEISHU_APP_ID | 飞书应用 ID | 飞书推送必填 |
| FEISHU_APP_SECRET | 飞书应用密钥 | 飞书推送必填 |
| DINGTALK_WEBHOOK | 钉钉机器人 Webhook | 钉钉推送必填 |
| WECHAT_APP_ID | 微信企业号 ID | 微信推送必填 |
| WECHAT_APP_SECRET | 微信企业号密钥 | 微信推送必填 |

### 支持的板块

```
新能源、半导体、医药、消费、科技、金融、地产、军工、周期
```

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

## 📱 推送配置

### 飞书

1. 创建飞书机器人应用
2. 获取 App ID 和 App Secret
3. 用户配置 Webhook URL 或通过 API 发送

### 钉钉

1. 创建钉钉群机器人
2. 获取 Webhook URL
3. （可选）配置加签密钥

### 微信企业号

1. 创建企业微信应用
2. 获取 CorpID 和 Secret
3. 配置应用 AgentID

## 🔒 安全建议

1. **生产环境务必修改 SECRET_KEY**
2. 使用 HTTPS
3. 配置数据库访问控制
4. 定期备份数据库
5. 监控 API 调用日志

## 📄 License

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
