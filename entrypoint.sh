#!/bin/bash
# AI工单分诊与报告生成Agent - Docker启动脚本
set -e

echo "==================================="
echo "🤖 AI工单分诊与报告生成Agent v2.0"
echo "==================================="

# 初始化种子数据（如果数据库不存在）
if [ ! -f /app/data/ticket_agent.db ]; then
    echo "🌱 首次运行，正在初始化种子数据..."
    cd /app/backend
    python seed_data.py
    echo "✅ 种子数据初始化完成"
else
    echo "🗄️ 检测到已有数据库，跳过种子数据初始化"
fi

# 启动服务
echo "🚀 启动服务..."
cd /app/backend
exec python -m uvicorn main:app --host 0.0.0.0 --port 8000 --log-level info
