"""数据库模型 - 基于SQLAlchemy ORM"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, Enum as SQLEnum, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
import enum

Base = declarative_base()

# ---- 枚举定义 ----
class TicketSource(str, enum.Enum):
    EMAIL = "email"
    WEB = "web"
    PHONE = "phone"
    API = "api"
    CHAT = "chat"
    MONITORING = "monitoring"
    OTHER = "other"

class TicketPriority(str, enum.Enum):
    P1_CRITICAL = "P1"       # 紧急 - 1小时内
    P2_HIGH = "P2"           # 高 - 4小时内
    P3_MEDIUM = "P3"         # 中 - 24小时内
    P4_LOW = "P4"            # 低 - 72小时内
    P5_PLANNED = "P5"        # 计划 - 按排期

class TicketCategory(str, enum.Enum):
    INFRA = "基础设施"
    NETWORK = "网络"
    SECURITY = "安全"
    DATABASE = "数据库"
    APPLICATION = "应用系统"
    ACCOUNT = "账号权限"
    HARDWARE = "硬件设备"
    SOFTWARE = "软件服务"
    DATA = "数据服务"
    OTHER = "其他"

class TicketStatus(str, enum.Enum):
    NEW = "新建"
    TRIAGE = "分诊中"
    ASSIGNED = "已分配"
    IN_PROGRESS = "处理中"
    PENDING = "挂起"
    RESOLVED = "已解决"
    CLOSED = "已关闭"
    REOPENED = "重新打开"

# ---- 数据表模型 ----
class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_no = Column(String(32), unique=True, nullable=False, index=True)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=False)
    source = Column(String(32), default=TicketSource.WEB.value)
    category = Column(String(64), nullable=True)
    priority = Column(String(8), nullable=True)
    status = Column(String(32), default=TicketStatus.NEW.value)
    assignee = Column(String(128), nullable=True)
    reporter = Column(String(128), nullable=True)
    reporter_email = Column(String(128), nullable=True)
    department = Column(String(128), nullable=True)
    tags = Column(Text, nullable=True)                      # JSON数组字符串
    sla_deadline = Column(DateTime, nullable=True)
    triage_confidence = Column(Float, default=0.0)
    triage_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    # 关联审计日志
    audit_logs = relationship("AuditLog", back_populates="ticket", cascade="all, delete-orphan")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(64), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    operator = Column(String(128), default="system")
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="audit_logs")


class AgentSkill(Base):
    """Agent技能/知识库"""
    __tablename__ = "agent_skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(64), nullable=False)
    keywords = Column(Text, nullable=False)                 # 关键词JSON数组
    escalation_rules = Column(Text, nullable=True)           # 升级规则JSON
    sla_template = Column(String(32), nullable=True)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class Report(Base):
    """生成的报告记录"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_type = Column(String(32), nullable=False)        # daily/weekly/monthly/custom
    title = Column(String(256), nullable=False)
    file_path = Column(String(512), nullable=True)
    file_format = Column(String(16), nullable=True)         # pdf/excel/html
    period_start = Column(DateTime, nullable=True)
    period_end = Column(DateTime, nullable=True)
    summary_data = Column(Text, nullable=True)               # JSON摘要
    created_at = Column(DateTime, default=datetime.utcnow)


# ---- 数据库初始化 ----
DATABASE_URL = "sqlite+aiosqlite:///./data/ticket_agent.db"

import os

def get_sync_engine(path=None):
    if path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        path = os.path.join(base_dir, "data", "ticket_agent.db")
    return create_engine(f"sqlite:///{path}", echo=False)

def init_database(path=None):
    """同步初始化数据库表"""
    if path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        path = os.path.join(base_dir, "data", "ticket_agent.db")
    engine = create_engine(f"sqlite:///{path}", echo=False)
    Base.metadata.create_all(engine)
    return engine
