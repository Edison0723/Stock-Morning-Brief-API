#!/bin/bash
# ============================================
# 修复服务脚本
# ============================================

set -e

PROJECT_DIR="/opt/stock-brief"

echo "🔧 修复 Stock Morning Brief 服务..."

# 检查项目目录
if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ 项目目录不存在，正在克隆..."
    apt update && apt install -y python3 python3-pip python3-venv git
    git clone https://github.com/Edison0723/Stock-Morning-Brief-API.git $PROJECT_DIR
fi

cd $PROJECT_DIR

# 拉取最新代码
echo "📥 拉取最新代码..."
git pull

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "🐍 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "📦 安装依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 创建配置文件（如果不存在）
if [ ! -f ".env" ]; then
    echo "⚙️ 创建配置文件..."
    cat > .env << 'EOF'
DEBUG=false
HOST=0.0.0.0
PORT=8000
SECRET_KEY=stock-brief-secret-key-2024-production

DATABASE_URL=sqlite+aiosqlite:///./stock_brief.db

AI_BACKEND=deepseek
DEEPSEEK_API_KEY=sk-b8006bf6d719477c97517facbd986f0f
AI_MODEL=deepseek-chat

FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/0f43d132-7a66-49bc-8a56-14f9d41dd4f3
EOF
fi

# 初始化数据库（如果需要）
if [ ! -f "stock_brief.db" ]; then
    echo "🗄️ 初始化数据库..."
    python scripts/init_db.py
fi

# 创建 systemd 服务
echo "🔧 创建 systemd 服务..."

# API 服务
cat > /etc/systemd/system/stock-brief-api.service << 'EOF'
[Unit]
Description=Stock Morning Brief API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/stock-brief
Environment="PATH=/opt/stock-brief/venv/bin"
ExecStart=/opt/stock-brief/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# 定时任务服务
cat > /etc/systemd/system/stock-brief-scheduler.service << 'EOF'
[Unit]
Description=Stock Morning Brief Scheduler
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/stock-brief
Environment="PATH=/opt/stock-brief/venv/bin"
ExecStart=/opt/stock-brief/venv/bin/python -m app.scheduler
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# 重载 systemd
systemctl daemon-reload

# 启动服务
echo "🚀 启动服务..."
systemctl enable stock-brief-api
systemctl enable stock-brief-scheduler
systemctl restart stock-brief-api
systemctl restart stock-brief-scheduler

# 等待服务启动
sleep 3

# 检查状态
echo ""
echo "===================================="
echo "📊 服务状态"
echo "===================================="
systemctl status stock-brief-api --no-pager | head -n 15

echo ""
echo "===================================="
echo "✅ 修复完成！"
echo "===================================="
echo ""
echo "🌐 API 文档: http://$(curl -s ifconfig.me):8000/docs"
echo ""
echo "📝 常用命令："
echo "   查看日志: journalctl -u stock-brief-api -f"
echo "   重启服务: systemctl restart stock-brief-api"
echo ""
