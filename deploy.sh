#!/bin/bash
# ============================================
# Stock Morning Brief API 一键部署脚本
# 适用于 Ubuntu 24.04
# ============================================

set -e  # 遇到错误立即退出

echo "🚀 Stock Morning Brief API 部署脚本"
echo "===================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 配置变量
PROJECT_DIR="/opt/stock-brief"
REPO_URL="https://github.com/Edison0723/Stock-Morning-Brief-API.git"

# 检查是否为 root 用户
if [ "$EUID" -ne 0 ]; then
    echo -e "${YELLOW}建议使用 sudo 运行此脚本${NC}"
fi

# 1. 更新系统
echo -e "${GREEN}[1/8] 更新系统...${NC}"
apt update && apt upgrade -y

# 2. 安装依赖
echo -e "${GREEN}[2/8] 安装 Python 和相关工具...${NC}"
apt install -y python3 python3-pip python3-venv git curl

# 3. 克隆代码
echo -e "${GREEN}[3/8] 克隆代码...${NC}"
if [ -d "$PROJECT_DIR" ]; then
    echo -e "${YELLOW}目录已存在，更新代码...${NC}"
    cd $PROJECT_DIR
    git pull
else
    git clone $REPO_URL $PROJECT_DIR
    cd $PROJECT_DIR
fi

# 4. 创建虚拟环境
echo -e "${GREEN}[4/8] 创建 Python 虚拟环境...${NC}"
python3 -m venv venv
source venv/bin/activate

# 5. 安装 Python 依赖
echo -e "${GREEN}[5/8] 安装 Python 依赖...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# 6. 创建配置文件
echo -e "${GREEN}[6/8] 创建配置文件...${NC}"
cat > .env << 'EOF'
# ============================================
# Stock Morning Brief API 配置
# ============================================

# 基础配置
DEBUG=false
HOST=0.0.0.0
PORT=8000

# 安全配置（生产环境请修改）
SECRET_KEY=stock-brief-secret-key-2024-production-please-change

# 数据库
DATABASE_URL=sqlite+aiosqlite:///./stock_brief.db

# AI 配置 - DeepSeek
AI_BACKEND=deepseek
DEEPSEEK_API_KEY=sk-b8006bf6d719477c97517facbd986f0f
AI_MODEL=deepseek-chat

# 飞书推送
FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/0f43d132-7a66-49bc-8a56-14f9d41dd4f3
EOF

# 7. 初始化数据库
echo -e "${GREEN}[7/8] 初始化数据库...${NC}"
python scripts/init_db.py

# 8. 创建 systemd 服务
echo -e "${GREEN}[8/8] 创建系统服务...${NC}"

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
echo -e "${GREEN}启动服务...${NC}"
systemctl enable stock-brief-api
systemctl enable stock-brief-scheduler
systemctl start stock-brief-api
systemctl start stock-brief-scheduler

# 等待服务启动
sleep 3

# 检查服务状态
echo ""
echo "===================================="
echo -e "${GREEN}✅ 部署完成！${NC}"
echo "===================================="
echo ""
echo "📋 服务状态："
systemctl status stock-brief-api --no-pager | head -n 10
echo ""
echo "🌐 API 地址："
echo "   http://$(curl -s ifconfig.me):8000"
echo "   http://$(curl -s ifconfig.me):8000/docs (API 文档)"
echo ""
echo "📝 常用命令："
echo "   查看日志: journalctl -u stock-brief-api -f"
echo "   重启服务: systemctl restart stock-brief-api"
echo "   停止服务: systemctl stop stock-brief-api"
echo ""
echo "⏰ 定时任务："
echo "   每天 07:00 (北京时间) 自动生成并推送早报到飞书群"
echo ""
