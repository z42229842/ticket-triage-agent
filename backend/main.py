"""AI 工单分诊与报告生成 Agent - 主应用入口"""
import os
import sys
from pathlib import Path

# 确保项目根目录在路径中
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from loguru import logger

from models.database import init_database
from routers import tickets, reports

# 日志配置
LOG_DIR = Path(__file__).parent.parent / "data" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logger.add(
    LOG_DIR / "agent_{time:YYYY-MM-DD}.log",
    rotation="1 day",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# 数据目录
DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    logger.info("=" * 50)
    logger.info("🤖 AI工单分诊与报告生成Agent 启动中...")
    logger.info(f"📁 数据目录: {DATA_DIR.absolute()}")

    # 初始化数据库
    db_path = DATA_DIR / "ticket_agent.db"
    init_database(str(db_path))
    logger.info(f"🗄️  数据库已初始化: {db_path}")

    # 确保报告目录存在
    (DATA_DIR / "reports").mkdir(parents=True, exist_ok=True)

    logger.info("✅ 系统就绪！")
    logger.info("=" * 50)
    yield
    logger.info("👋 系统关闭")


# 创建FastAPI应用
app = FastAPI(
    title="AI工单分诊与报告生成Agent",
    description="""
## 🚀 智能IT运维工单管理系统

### 核心功能
- **AI自动分诊**: 基于关键词匹配+规则引擎，自动对工单分类、定级、路由
- **智能优先级**: 多维度计算紧急度评分(P1-P5)
- **SLA管理**: 自动设置SLA截止时间，实时监控违规
- **审计日志**: 完整记录所有变更，可追溯
- **报告生成**: 支持日报/周报/月报，HTML/Excel/PDF多格式
- **可视化仪表盘**: 实时统计、趋势图、分布分析

### API文档
- Swagger UI: `/docs`
- ReDoc: `/redoc`
    """,
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {"name": "工单管理", "description": "工单CRUD、分诊、查询"},
        {"name": "报告管理", "description": "报告生成、查看、下载"},
    ]
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由
app.include_router(tickets.router)
app.include_router(reports.router)

# 挂载前端静态文件
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
    logger.info(f"🌐 前端已挂载: {frontend_dir}")


@app.get("/api/health")
def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "service": "AI工单分诊与报告生成Agent",
        "version": "2.0.0",
        "timestamp": __import__("datetime").datetime.utcnow().isoformat()
    }


# 直接运行
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
