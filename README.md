<p align="center">
  <img src="https://img.shields.io/badge/version-2.0-blue?style=for-the-badge" alt="Version 2.0">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
</p>

<h1 align="center">🤖 AI 工单分诊与报告生成 Agent</h1>

<p align="center">
  <strong>🏆 智能运维 AI Agent — 参赛作品 v2.0</strong><br/>
  基于规则引擎 + 多维度评分的智能工单分诊系统，支持自动分类、优先级评估、SLA管理及多格式报告生成
</p>

<hr>

## 📋 项目简介

**AI 工单分诊与报告生成 Agent** 是一套面向 IT 运维场景的智能工单管理系统。它通过内置的 AI Agent 分诊引擎，对每一条提交的工单自动完成：

| 能力 | 说明 |
|------|------|
| 🏷️ **自动分类** | 7大类别识别：网络、服务器、数据库、应用、安全、存储、桌面支持 |
| 🔴 **优先级评估** | P1-P5 五级评分，综合紧急度×影响范围×关键词权重 |
| 👤 **智能路由** | 根据分类自动建议最适合的运维团队/工程师 |
| ⏱️ **SLA管理** | 按优先级自动设置截止时间，实时监控违规情况 |
| 📊 **报告生成** | 日报/周报/月报，支持 HTML / Excel / PDF 三种格式 |
| 🖥️ **可视化仪表盘** | 实时统计卡片、趋势图、分布图、工单列表 |

---

## 🏗️ 技术架构

```
┌──────────────────────────────────────────────┐
│                  前端 SPA                     │
│   Chart.js · 原生JS · 响应式Dashboard        │
└──────────────────┬───────────────────────────┘
                   │ REST API (JSON)
┌──────────────────┴───────────────────────────┐
│              FastAPI 后端                      │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │ 工单路由 │  │ 报告路由 │  │ 健康检查   │  │
│  └─────┬────┘  └─────┬────┘  └────────────┘  │
│  ┌─────┴─────────────┴─────────────────────┐  │
│  │         AI Agent 分诊引擎               │  │
│  │  · 关键词匹配  · 规则推理               │  │
│  │  · 多维度评分  · 置信度计算             │  │
│  └───────────────────┬─────────────────────┘  │
│  ┌───────────────────┴─────────────────────┐  │
│  │        报告生成服务                      │  │
│  │  · Jinja2模板   · Matplotlib图表        │  │
│  │  · WeasyPrint   · openpyxl              │  │
│  └───────────────────┬─────────────────────┘  │
│              ┌───────┴────────┐               │
│              │  SQLAlchemy    │               │
│              │  SQLite/MySQL  │               │
│              └────────────────┘               │
└──────────────────────────────────────────────┘
```

### 核心模块

```
ticket-triage-agent/
├── backend/                    # 后端服务
│   ├── main.py                # FastAPI 主入口
│   ├── requirements.txt       # Python 依赖
│   ├── seed_data.py           # 种子数据初始化
│   ├── models/
│   │   ├── database.py        # SQLAlchemy ORM 模型
│   │   └── schemas.py         # Pydantic 数据校验
│   ├── routers/
│   │   ├── tickets.py         # 工单 API (CRUD + 分诊)
│   │   └── reports.py         # 报告 API (生成 + 下载)
│   └── services/
│       ├── triage_agent.py    # 🤖 AI 分诊引擎
│       └── report_service.py  # 📊 报告生成服务
├── frontend/
│   └── index.html             # 前端 Dashboard SPA
├── data/                      # 运行时数据 (SQLite / 报告)
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── Makefile
└── README.md
```

---

## 🚀 快速开始

### 前置要求
- Python 3.11+
- pip

### 方式一：本地运行

```bash
# 1. 克隆项目
git clone https://github.com/YOUR_USERNAME/ticket-triage-agent.git
cd ticket-triage-agent

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate     # Windows
# source venv/bin/activate  # Linux/Mac

# 3. 安装依赖
pip install -r backend/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 4. 初始化种子数据
cd backend
python seed_data.py

# 5. 启动服务
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

> 🎉 访问 http://localhost:8000 进入控制台！

### 方式二：Docker 部署

```bash
# 一键启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

---

## 📡 API 接口一览

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/health` | 🔍 健康检查 |
| `GET` | `/api/tickets` | 📋 工单列表（支持筛选/搜索/分页） |
| `POST` | `/api/tickets` | ➕ 创建工单（自动AI分诊） |
| `GET` | `/api/tickets/{id}` | 🔎 工单详情 |
| `PATCH` | `/api/tickets/{id}` | ✏️ 更新工单 |
| `POST` | `/api/tickets/{id}/retriage` | 🔄 重新分诊 |
| `POST` | `/api/tickets/batch-triage` | 🤖 批量分诊 |
| `GET` | `/api/tickets/stats/dashboard` | 📊 仪表盘数据 |
| `POST` | `/api/reports/generate` | 🚀 生成报告 |
| `GET` | `/api/reports` | 📋 报告列表 |
| `GET` | `/api/reports/{id}` | 📥 下载报告 |
| `GET` | `/api/reports/{id}/view` | 👁️ 在线查看HTML报告 |

> **完整交互式文档**: 启动服务后访问 **http://localhost:8000/docs**

---

## 🧠 AI 分诊引擎详解

### 分类规则

| 类别 | 关键词 |
|------|--------|
| 🌐 网络 | 网络不通、丢包、DNS、路由、交换机、防火墙 |
| 🖥️ 服务器 | 宕机、CPU、内存、重启、系统崩溃 |
| 🗄️ 数据库 | 慢查询、死锁、连接池、SQL、Oracle |
| 📱 应用 | 报错、崩溃、白屏、超时、Bug |
| 🔐 安全 | 入侵、漏洞、权限、攻击、SQL注入 |
| 💾 存储 | 磁盘、备份、RAID、NAS、空间不足 |
| 🖥️ 桌面 | 电脑、打印机、Office、蓝屏 |

### 优先级算法

```
紧急度评分 = Σ(关键词权重 × 出现次数) × 影响范围系数
优先级 = P1(≥80) > P2(≥60) > P3(≥40) > P4(≥20) > P5(<20)
```

### SLA 自动设置

| 优先级 | 响应时限 | 解决时限 |
|--------|----------|----------|
| P1 | 15分钟 | 2小时 |
| P2 | 30分钟 | 4小时 |
| P3 | 1小时 | 8小时 |
| P4 | 2小时 | 24小时 |
| P5 | 4小时 | 72小时 |

---

## 📊 报告功能

### 支持的报告类型

| 类型 | 说明 |
|------|------|
| 📅 日报 | 当日工单统计、分类分布、解决率 |
| 📆 周报 | 本周趋势、部门分布、SLA达成率 |
| 🗓️ 月报 | 月度汇总、同比分析、团队绩效 |

### 输出格式

| 格式 | 说明 |
|------|------|
| 📄 HTML | 可视化报告，图表嵌入，可在线查看 |
| 📊 Excel | `.xlsx` 格式，适合数据分析 |
| 📑 PDF | 排版精美，适合正式汇报 |

---

## 🔧 开发指南

```bash
# 使用 Makefile 快捷命令
make help          # 查看所有命令
make run           # 启动开发服务器
make seed          # 重新初始化种子数据
make test          # 运行测试
make clean         # 清理缓存
make docker-build  # 构建 Docker 镜像
```

---

## 📄 项目特色

- ✅ **零外部API依赖** - 分诊引擎完全本地化，无需调用外部LLM，零成本运行
- ✅ **开箱即用** - 内置50条仿真种子数据，启动即可体验完整功能
- ✅ **完整审计日志** - 所有操作记录在案，满足合规要求
- ✅ **响应式设计** - 前端支持桌面/平板/手机三种设备自适应
- ✅ **RESTful规范** - API设计遵循最佳实践，完整的Swagger文档
- ✅ **Docker化部署** - 一条命令即可完成部署
- ✅ **性能优化** - 异步IO、数据库索引、前端懒加载

---

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI 0.104+ |
| ORM | SQLAlchemy 2.0 |
| 数据库 | SQLite (可扩展MySQL/PostgreSQL) |
| 数据校验 | Pydantic v2 |
| 图表 | Matplotlib + Chart.js |
| PDF生成 | WeasyPrint |
| Excel | openpyxl |
| 前端 | 原生JS + Chart.js (无框架依赖) |
| 容器化 | Docker + Docker Compose |
| 日志 | Loguru |

---

## 📈 仪表盘预览

启动后访问首页即可看到：
- 🎫 工单总数 / 待处理 / 今日解决 / SLA违规 四大统计卡片
- 📈 近7天工单趋势图（新建 vs 解决）
- 🥧 优先级分布饼图
- 📊 分类分布表 + 最近工单列表

---

## 📝 License

MIT License - 自由使用、修改、分发

---

<p align="center">
  <sub>Made with ❤️ by AI Triage Agent Team · 2024</sub>
</p>
