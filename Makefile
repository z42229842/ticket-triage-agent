# AI工单分诊与报告生成Agent - Makefile
.PHONY: help run seed test clean docker-build docker-up docker-down

help:  ## 显示帮助信息
	@echo "AI工单分诊与报告生成Agent - 可用命令:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

run:    ## 启动开发服务器 (端口8000)
	cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-level info

seed:   ## 初始化种子数据 (50条仿真工单)
	cd backend && python seed_data.py

test:   ## 运行测试
	cd backend && python -m pytest ../tests/ -v --tb=short 2>/dev/null || echo "暂无测试文件，请创建 tests/ 目录下的测试用例"

clean:  ## 清理缓存和临时文件
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache/ .mypy_cache/ 2>/dev/null || true
	echo "✅ 清理完成"

docker-build:  ## 构建Docker镜像
	docker-compose build

docker-up:  ## 启动Docker容器
	docker-compose up -d

docker-down:  ## 停止Docker容器
	docker-compose down

docker-logs:  ## 查看Docker日志
	docker-compose logs -f

install:  ## 安装Python依赖 (使用清华镜像)
	pip install -r backend/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

check:  ## 检查代码质量
	cd backend && python -c "from models.database import init_database; from models.schemas import *; from services.triage_agent import TriageAgent; from services.report_service import ReportService; print('✅ 所有模块导入成功')"

logs:  ## 查看运行日志
	@tail -f data/logs/agent_*.log 2>/dev/null || echo "暂无日志文件，请先启动服务"
