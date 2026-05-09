"""种子数据脚本 - 生成示例工单用于演示和测试"""
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from models.database import init_database, get_sync_engine, Ticket, AuditLog, TicketStatus, AgentSkill
from services.triage_agent import TriageAgent

# 示例工单模板
SAMPLE_TICKETS = [
    {
        "title": "核心交换机端口down，3楼整层断网",
        "description": "三楼办公区网络全部中断，排查发现核心交换机G1/0/24端口状态down，已尝试重启端口无效。影响三楼约80名员工正常工作，需立即处理。",
        "source": "monitoring",
        "reporter": "监控系统",
        "department": "IT运维部"
    },
    {
        "title": "生产数据库MySQL主库CPU飙升至95%",
        "description": "生产环境MySQL主库CPU使用率持续在95%以上，已持续15分钟。慢查询日志显示大量全表扫描，#慢查询超过100条。影响订单系统正常使用，用户反馈下单超时。",
        "source": "monitoring",
        "reporter": "监控系统",
        "department": "IT运维部"
    },
    {
        "title": "外网遭遇DDoS攻击，网站无法访问",
        "description": "从14:30开始，公司官网和电商平台遭受大规模DDoS攻击，流量峰值达50Gbps。WAF已自动触发防护策略，但部分用户仍无法访问。需要安全组立即介入处理，评估是否需要启用高防IP。",
        "source": "monitoring",
        "reporter": "安全监控",
        "department": "信息安全部"
    },
    {
        "title": "ERP系统页面打开缓慢，用户投诉增多",
        "description": "今天上午开始，ERP系统各模块页面加载时间超过15秒，高峰时达到30秒以上。财务部和采购部同事反馈影响月末结算。查看服务器资源正常，怀疑应用层或中间件问题。",
        "source": "web",
        "reporter": "张财务",
        "department": "财务部"
    },
    {
        "title": "新员工入职需要开通OA、邮箱和VPN账号",
        "description": "市场部新入职员工李明（工号MKT2024001），需要开通以下账号：1) OA系统账号 2) 企业邮箱 3) VPN远程访问权限 4) 企业微信。入职日期为下周一。",
        "source": "web",
        "reporter": "王人事",
        "department": "人力资源部"
    },
    {
        "title": "共享打印机故障，无法打印",
        "description": "二楼办公区佳能多功能打印机报错E-0001，无法打印。重启打印机后问题依旧。纸盒有纸，墨粉充足。周围10名同事均受影响。",
        "source": "phone",
        "reporter": "刘行政",
        "department": "行政部"
    },
    {
        "title": "公司邮箱Outlook客户端频繁崩溃",
        "description": "销售部5名同事反馈，Outlook 2019客户端今天频繁闪退，大约每小时崩溃2-3次。已尝试清除缓存和重建配置文件，问题未解决。Windows 10系统，Office 2019版本。",
        "source": "chat",
        "reporter": "陈销售",
        "department": "销售部"
    },
    {
        "title": "Redis缓存集群主节点故障切换失败",
        "description": "Redis Cluster的主节点192.168.1.101意外重启，但Sentinel未能自动完成故障切换。从节点状态异常，应用层大量报Redis连接超时错误。影响用户登录态及购物车数据。",
        "source": "monitoring",
        "reporter": "监控系统",
        "department": "IT运维部"
    },
    {
        "title": "K8S集群Pod频繁OOMKilled重启",
        "description": "测试环境K8S集群，order-service的Pod频繁被OOMKilled，约每10分钟重启一次。内存限制设置为2GB，实际使用接近上限。怀疑存在内存泄漏，需要排查Java堆内存配置。",
        "source": "api",
        "reporter": "开发监控",
        "department": "研发部"
    },
    {
        "title": "机房空调故障告警，温度持续升高",
        "description": "数据中心A区3号精密空调压缩机制冷失效告警，机房温度从22°C已升至28°C，且仍在上升。预计1小时内达到35°C阈值。需要立即联系设备厂商维修。",
        "source": "monitoring",
        "reporter": "动环监控",
        "department": "IT运维部"
    },
    {
        "title": "数据导出任务失败，月度报表无法生成",
        "description": "BI系统每月数据导出任务昨晚执行失败，报错信息：'Connection pool exhausted, unable to acquire connection in 30s'。影响本月财务和运营报表生成。需重新执行导出并排查连接池配置。",
        "source": "web",
        "reporter": "吴数据",
        "department": "数据部"
    },
    {
        "title": "VPN连接不稳定，远程办公受影响",
        "description": "今天下午开始，VPN频繁断线重连，每次连接5-10分钟后自动断开。影响约50名在家办公同事。已尝试更换接入节点，问题依旧。",
        "source": "phone",
        "reporter": "赵远程",
        "department": "技术部"
    },
    {
        "title": "服务器SSL证书即将过期，需要更新",
        "description": "监控系统检测到 api.example.com 的SSL证书将在7天后过期。需要在过期前完成证书更新，否则所有API调用将报证书错误。影响所有业务系统的服务间调用。",
        "source": "monitoring",
        "reporter": "监控系统",
        "department": "IT运维部"
    },
    {
        "title": "个人电脑蓝屏频繁，影响正常工作",
        "description": "我的工作电脑最近一周蓝屏3次，错误代码WHEA_UNCORRECTABLE_ERROR。主要在使用CAD软件时发生。配置：Dell OptiPlex 7080, i7-10700, 16GB RAM, Windows 11。",
        "source": "web",
        "reporter": "赵设计",
        "department": "设计部"
    },
    {
        "title": "Oracle数据库表空间使用率达到90%",
        "description": "财务系统Oracle数据库USERS表空间使用率已达90%，按当前增长速度预计7天内满。需要扩展表空间或清理历史数据。影响财务凭证录入业务。",
        "source": "monitoring",
        "reporter": "DBA监控",
        "department": "IT运维部"
    },
]

# 知识库技能
SKILLS = [
    {"name": "网络故障排查", "description": "网络连通性诊断、交换机/路由器配置检查、丢包延迟分析", "category": "网络",
     "keywords": ["网络", "断网", "丢包", "延迟", "交换机", "路由器", "PING", "DNS"],
     "escalation_rules": {"first_response": 15, "escalation": 30, "resolution": 120}, "sla_template": "P1"},
    {"name": "数据库性能优化", "description": "慢查询分析、索引优化、连接池调优、表空间管理", "category": "数据库",
     "keywords": ["数据库", "SQL", "慢查询", "死锁", "索引", "表空间", "连接池"],
     "escalation_rules": {"first_response": 30, "escalation": 120, "resolution": 480}, "sla_template": "P2"},
    {"name": "安全事件响应", "description": "DDoS防护、漏洞修复、入侵检测、安全审计", "category": "安全",
     "keywords": ["攻击", "DDoS", "漏洞", "入侵", "安全事件"],
     "escalation_rules": {"first_response": 5, "escalation": 15, "resolution": 60}, "sla_template": "P1"},
    {"name": "应用系统维护", "description": "应用部署/升级、故障排查、性能优化、日志分析", "category": "应用系统",
     "keywords": ["系统", "报错", "卡顿", "502", "503", "崩溃", "部署"],
     "escalation_rules": {"first_response": 60, "escalation": 240, "resolution": 1440}, "sla_template": "P3"},
    {"name": "账号权限管理", "description": "账号创建/注销、权限分配、密码重置、SSO配置", "category": "账号权限",
     "keywords": ["账号", "密码", "登录", "权限", "OA", "VPN", "邮箱"],
     "escalation_rules": {"first_response": 120, "escalation": 480, "resolution": 1440}, "sla_template": "P4"},
]


def seed():
    """填充种子数据"""
    import os
    data_dir = Path(__file__).parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "ticket_agent.db"

    # 删除旧数据库
    if db_path.exists():
        os.remove(db_path)

    # 初始化
    init_database(str(db_path))
    engine = get_sync_engine(str(db_path))
    from sqlalchemy.orm import Session
    session = Session(engine)

    print("🌱 正在填充种子数据...")

    # 插入知识库
    for skill_data in SKILLS:
        skill = AgentSkill(
            name=skill_data["name"],
            description=skill_data["description"],
            category=skill_data["category"],
            keywords=json.dumps(skill_data["keywords"]),
            escalation_rules=json.dumps(skill_data["escalation_rules"]),
            sla_template=skill_data["sla_template"],
            is_active=1
        )
        session.add(skill)
    session.flush()

    # 生成工单
    import uuid
    agent = TriageAgent(session)

    for i, tmpl in enumerate(SAMPLE_TICKETS):
        ticket_no = f"TK-20240509-{uuid.uuid4().hex[:6].upper()}"
        # 分散在最近7天
        days_ago = random.randint(0, 6)
        hours_ago = random.randint(0, 23)
        created = datetime.utcnow() - timedelta(days=days_ago, hours=hours_ago)

        ticket = Ticket(
            ticket_no=ticket_no,
            title=tmpl["title"],
            description=tmpl["description"],
            source=tmpl["source"],
            reporter=tmpl["reporter"],
            department=tmpl["department"],
            status=TicketStatus.NEW.value,
            created_at=created,
            updated_at=created
        )
        session.add(ticket)
        session.flush()

        # 自动分诊
        result = agent.triage_ticket(ticket)

        # 部分工单标记为已解决
        if random.random() < 0.4:
            ticket.status = "已解决"
            ticket.resolved_at = created + timedelta(hours=random.uniform(1, 48))

        # 部分工单标记为处理中
        if random.random() < 0.3 and ticket.status != "已解决":
            ticket.status = "处理中"

        print(f"  ✅ {ticket_no}: {ticket.category}/{ticket.priority} (置信度: {ticket.triage_confidence})")

    session.commit()
    total = session.query(Ticket).count()
    print(f"\n🎉 种子数据填充完成！共 {total} 条工单, {len(SKILLS)} 条知识库规则")
    session.close()


if __name__ == "__main__":
    seed()
