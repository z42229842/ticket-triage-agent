@echo off
chcp 65001 >nul
:: AI工单分诊与报告生成Agent - Windows快速启动脚本

echo ===================================
echo 🤖 AI工单分诊与报告生成Agent v2.0
echo ===================================
echo.

:: 检查Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] 未检测到Python，请先安装Python 3.11+
    pause
    exit /b 1
)

:: 检查依赖
echo [1/3] 检查依赖...
pip show fastapi >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] 正在安装Python依赖...
    pip install -r backend\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
) else (
    echo [OK] 依赖已安装
)

:: 初始化种子数据
echo.
echo [2/3] 初始化数据...
if not exist "data\ticket_agent.db" (
    cd backend
    python seed_data.py
    cd ..
    echo [OK] 种子数据初始化完成
) else (
    echo [OK] 数据库已存在，跳过初始化
)

:: 启动服务
echo.
echo [3/3] 启动服务...
echo.
echo ===================================
echo 🌐 访问地址:
echo    控制台:   http://localhost:8000
echo    API文档:  http://localhost:8000/docs
echo    健康检查: http://localhost:8000/api/health
echo ===================================
echo.

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-level info
cd ..

pause
