"""AI工单分诊Agent - 核心智能分诊引擎

实现功能：
1. 关键词匹配 + 规则引擎分类
2. 优先级智能计算
3. SLA时钟自动设定
4. 建议分配人员路由
5. 批量分诊
"""
import json
import re
import math
from datetime import datetime, timedelta
from typing import Optional, Tuple, List, Dict, Any
from loguru import logger
from sqlalchemy.orm import Session

from models.database import Ticket, TicketPriority, TicketCategory, TicketStatus, AgentSkill, AuditLog

# ============ 分类知识库 ============
CATEGORY_KEYWORDS: Dict[str, Dict[str, Any]] = {
    "基础设施": {
        "keywords": ["服务器", "宕机", "重启", "CPU", "内存", "磁盘", "存储", "虚拟机",
                    "容器", "k8s", "docker", "集群", "负载均衡", "机房", "电力", "UPS", "空调",
                    "server", "down", "crash", "host", "instance"],
        "priority_hint": "P2",
        "assignee_pool": ["王工", "李工", "运维一组"],
        "sla_hours": 4
    },
    "网络": {
        "keywords": ["网络", "断网", "丢包", "延迟", "DNS", "IP", "VPN", "防火墙",
                    "交换机", "路由器", "带宽", "网关", "代理", "CDN", "专线",
                    "ping", "traceroute", "network", "firewall", "switch"],
        "priority_hint": "P1",
        "assignee_pool": ["张工", "网络组", "赵工"],
        "sla_hours": 2
    },
    "安全": {
        "keywords": ["漏洞", "攻击", "入侵", "病毒", "木马", "勒索", "加密", "认证",
                    "权限", "审计", "日志", "WAF", "IDS", "IPS", "DDoS", "脱库",
                    "security", "hack", "breach", "malware", "phishing"],
        "priority_hint": "P1",
        "assignee_pool": ["安全组", "刘工", "周工"],
        "sla_hours": 1
    },
    "数据库": {
        "keywords": ["数据库", "SQL", "慢查询", "死锁", "备份", "恢复", "迁移",
                    "主从", "分库", "分表", "索引", "Oracle", "MySQL", "MongoDB",
                    "Redis", "连接池", "表空间", "database", "db"],
        "priority_hint": "P2",
        "assignee_pool": ["DBA组", "陈工", "林工"],
        "sla_hours": 4
    },
    "应用系统": {
        "keywords": ["系统", "报错", "异常", "闪退", "卡顿", "白屏", "502", "503",
                    "404", "500", "超时", "崩溃", "页面", "接口", "API", "应用",
                    "服务", "部署", "发布", "上线", "回滚", "bug", "error"],
        "priority_hint": "P3",
        "assignee_pool": ["研发一组", "研发二组", "孙工", "黄工"],
        "sla_hours": 8
    },
    "账号权限": {
        "keywords": ["账号", "密码", "登录", "注册", "激活", "冻结", "解锁",
                    "权限", "角色", "OA", "SSO", "LDAP", "AD域", "工号",
                    "user", "account", "password", "login", "auth"],
        "priority_hint": "P4",
        "assignee_pool": ["IT支持组", "何工"],
        "sla_hours": 24
    },
    "硬件设备": {
        "keywords": ["电脑", "笔记本", "打印机", "扫描仪", "显示器", "键盘", "鼠标",
                    "硬盘", "内存条", "主板", "电源", "设备", "硬件", "配件",
                    "hardware", "device", "printer", "monitor"],
        "priority_hint": "P4",
        "assignee_pool": ["IT资产组", "郑工"],
        "sla_hours": 48
    },
    "软件服务": {
        "keywords": ["软件", "安装", "升级", "卸载", "Office", "邮箱", "浏览器",
                    "插件", "客户端", "license", "授权", "版本", "补丁",
                    "software", "install", "update", "patch"],
        "priority_hint": "P5",
        "assignee_pool": ["IT支持组", "曹工"],
        "sla_hours": 72
    },
    "数据服务": {
        "keywords": ["数据", "报表", "导出", "导入", "同步", "清洗", "ETL",
                    "数据仓库", "大数据", "Hadoop", "Spark", "看板", "BI",
                    "data", "report", "export", "analytics"],
        "priority_hint": "P3",
        "assignee_pool": ["数据组", "吴工", "钱工"],
        "sla_hours": 24
    }
}

# 紧急关键词 - 自动提升优先级
URGENCY_KEYWORDS = [
    "宕机", "崩溃", "无法访问", "全部", "紧急", "urgent", "critical",
    "down", "outage", "所有用户", "生产环境", "线上", "P0", "致命",
    "数据丢失", "安全事件", "被攻击", "勒索"
]

# 升级规则
ESCALATION_RULES = {
    "P1": {"first_response": 15, "resolution": 60, "escalation": 30},
    "P2": {"first_response": 30, "resolution": 240, "escalation": 120},
    "P3": {"first_response": 60, "resolution": 1440, "escalation": 480},
    "P4": {"first_response": 120, "resolution": 4320, "escalation": 1440},
    "P5": {"first_response": 240, "resolution": 10080, "escalation": 4320},
}


class TriageAgent:
    """AI工单分诊引擎"""

    def __init__(self, db: Session):
        self.db = db

    def classify(self, title: str, description: str) -> Tuple[str, float, str]:
        """对工单进行分类，返回 (分类, 置信度, 原因)"""
        text = f"{title} {description}".lower()
        category_scores: Dict[str, float] = {}

        for category, config in CATEGORY_KEYWORDS.items():
            score = 0
            matched = []
            for kw in config["keywords"]:
                kw_lower = kw.lower()
                if kw_lower in text:
                    # 关键词越长，权重越高
                    weight = min(len(kw_lower) / 2.0, 3.0)
                    score += weight
                    matched.append(kw)
            if matched:
                category_scores[category] = score

        if not category_scores:
            return TicketCategory.OTHER.value, 0.3, "未匹配到明确分类关键词，归入其他类别"

        # 选择得分最高的分类
        best_category = max(category_scores, key=category_scores.get)
        max_score = category_scores[best_category]
        total_score = sum(category_scores.values())
        confidence = round(max_score / total_score, 2) if total_score > 0 else 0.5

        # 构建原因说明
        matched_config = CATEGORY_KEYWORDS[best_category]
        reason = f"匹配关键词分类: {best_category} (置信度 {confidence:.0%})"

        return best_category, confidence, reason

    def calculate_priority(self, title: str, description: str, category: str,
                           source: str = "web") -> Tuple[str, float, str]:
        """计算工单优先级，返回 (优先级, 紧急度得分, 原因)"""
        text = f"{title} {description}".lower()

        # 基础分数
        urgency_score = 0.0

        # 1. 紧急关键词检查
        urgent_matches = []
        for kw in URGENCY_KEYWORDS:
            if kw.lower() in text:
                urgency_score += 5.0
                urgent_matches.append(kw)

        # 2. 来源加权
        source_weights = {
            "phone": 3.0, "monitoring": 4.0, "email": 1.0,
            "web": 0.5, "chat": 1.0, "api": 2.0
        }
        urgency_score += source_weights.get(source, 1.0)

        # 3. 文本长度和复杂度
        text_len = len(text)
        if text_len > 500:
            urgency_score += 1.5  # 详细描述通常更严重
        if "影响" in text and ("大" in text or "严重" in text or "广" in text):
            urgency_score += 3.0

        # 4. 时间敏感性
        time_patterns = [
            r"(\d+)\s*(分钟|小时|天)内",
            r"已经.*(\d+)\s*(分钟|小时|天)",
        ]
        for pattern in time_patterns:
            if re.search(pattern, text):
                urgency_score += 2.0
                break

        # 5. 分类默认优先级
        category_priority_map = {
            "网络": 8.0, "安全": 9.0, "基础设施": 7.0,
            "数据库": 6.0, "应用系统": 4.0, "数据服务": 4.0,
            "账号权限": 2.0, "硬件设备": 2.0, "软件服务": 1.0
        }
        urgency_score += category_priority_map.get(category, 3.0)

        # 映射到优先级
        if urgency_score >= 12:
            priority = TicketPriority.P1_CRITICAL.value
            reason = f"紧急度{urgency_score:.1f}分: {';'.join(urgent_matches) if urgent_matches else '综合评估为紧急'} → P1"
        elif urgency_score >= 8:
            priority = TicketPriority.P2_HIGH.value
            reason = f"紧急度{urgency_score:.1f}分 → P2"
        elif urgency_score >= 5:
            priority = TicketPriority.P3_MEDIUM.value
            reason = f"紧急度{urgency_score:.1f}分 → P3"
        elif urgency_score >= 3:
            priority = TicketPriority.P4_LOW.value
            reason = f"紧急度{urgency_score:.1f}分 → P4"
        else:
            priority = TicketPriority.P5_PLANNED.value
            reason = f"紧急度{urgency_score:.1f}分 → P5"

        return priority, round(urgency_score, 1), reason

    def suggest_assignee(self, category: str, priority: str, title: str = "",
                         description: str = "") -> str:
        """建议分配人员，基于分类和负载均衡"""
        config = CATEGORY_KEYWORDS.get(category, {})
        pool = config.get("assignee_pool", ["IT支持组"])

        # 简单轮询：查看该人员的当前工单数
        best_assignee = pool[0]
        min_load = float("inf")

        for assignee in pool:
            count = self.db.query(Ticket).filter(
                Ticket.assignee == assignee,
                Ticket.status.in_(["新建", "分诊中", "已分配", "处理中"])
            ).count()
            if count < min_load:
                min_load = count
                best_assignee = assignee

        return best_assignee

    def calculate_sla(self, priority: str) -> datetime:
        """根据优先级计算SLA截止时间"""
        hours_map = {
            "P1": 1, "P2": 4, "P3": 24, "P4": 72, "P5": 168
        }
        hours = hours_map.get(priority, 72)
        return datetime.utcnow() + timedelta(hours=hours)

    def triage_ticket(self, ticket: Ticket) -> Dict[str, Any]:
        """对单个工单执行完整分诊流程"""
        logger.info(f"开始分诊工单: {ticket.ticket_no}")

        # 1. 分类
        category, conf, cat_reason = self.classify(ticket.title, ticket.description)

        # 2. 优先级
        priority, urgency, pri_reason = self.calculate_priority(
            ticket.title, ticket.description, category, ticket.source
        )

        # 3. 建议分配人
        assignee = self.suggest_assignee(category, priority, ticket.title, ticket.description)

        # 4. SLA
        sla = self.calculate_sla(priority)

        # 5. 更新工单
        old_category = ticket.category
        old_priority = ticket.priority
        old_status = ticket.status

        ticket.category = category
        ticket.priority = priority
        ticket.status = TicketStatus.TRIAGE.value
        ticket.assignee = assignee
        ticket.sla_deadline = sla
        ticket.triage_confidence = conf
        ticket.triage_reason = f"{cat_reason} | {pri_reason} | 建议分派: {assignee}"
        ticket.updated_at = datetime.utcnow()

        # 6. 记录审计日志
        audit = AuditLog(
            ticket_id=ticket.id,
            action="AI分诊",
            old_value=json.dumps({"category": old_category, "priority": old_priority, "status": old_status}),
            new_value=json.dumps({"category": category, "priority": priority, "status": TicketStatus.TRIAGE.value,
                                  "assignee": assignee, "confidence": conf}),
            operator="TriageAgent",
            remark=f"AI自动分诊: {ticket.triage_reason}"
        )
        self.db.add(audit)

        result = {
            "ticket_no": ticket.ticket_no,
            "category": category,
            "priority": priority,
            "confidence": conf,
            "reason": ticket.triage_reason,
            "suggested_assignee": assignee,
            "sla_deadline": sla.isoformat()
        }

        logger.success(f"工单 {ticket.ticket_no} 分诊完成: {category}/{priority} (置信度: {conf})")
        return result

    def batch_triage(self, ticket_ids: List[int]) -> List[Dict[str, Any]]:
        """批量分诊"""
        results = []
        tickets = self.db.query(Ticket).filter(Ticket.id.in_(ticket_ids)).all()
        for ticket in tickets:
            try:
                result = self.triage_ticket(ticket)
                results.append({"id": ticket.id, "ticket_no": ticket.ticket_no, "success": True, **result})
            except Exception as e:
                logger.error(f"分诊工单 {ticket.ticket_no} 失败: {e}")
                results.append({"id": ticket.id, "ticket_no": ticket.ticket_no, "success": False, "error": str(e)})
        self.db.flush()
        return results
