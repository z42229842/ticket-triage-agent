# AI 工单分诊与报告生成 Agent - Docker 镜像
FROM python:3.11-slim

LABEL maintainer="AI Triage Agent Team"
LABEL description="AI工单分诊与报告生成Agent - 参赛作品 v2.0"
LABEL version="2.0"

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制Python依赖文件
COPY backend/requirements.txt /app/

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制后端代码
COPY backend/ /app/backend/

# 复制前端代码
COPY frontend/ /app/frontend/

# 创建数据目录
RUN mkdir -p /app/data/reports /app/data/logs

# 设置工作目录
WORKDIR /app/backend

# 暴露端口
EXPOSE 8000

# 启动脚本
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
