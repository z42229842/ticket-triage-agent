"""Pydantic请求/响应数据模型"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator


# ====== 工单相关 ======
class TicketCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=256, description="工单标题")
    description: str = Field(..., min_length=5, description="工单描述")
    source: str = Field(default="web", description="来源：email/web/phone/api/chat/monitoring")
    reporter: Optional[str] = Field(None, max_length=128)
    reporter_email: Optional[str] = Field(None, max_length=128)
    department: Optional[str] = Field(None, max_length=128)
    tags: Optional[List[str]] = None

    @validator("source")
    def validate_source(cls, v):
        allowed = {"email", "web", "phone", "api", "chat", "monitoring", "other"}
        if v not in allowed:
            raise ValueError(f"来源必须是以下之一: {allowed}")
        return v


class TicketUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=256)
    description: Optional[str] = None
    status: Optional[str] = None
    assignee: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    remark: Optional[str] = Field(None, description="操作备注")


class TicketResponse(BaseModel):
    id: int
    ticket_no: str
    title: str
    description: str
    source: str
    category: Optional[str]
    priority: Optional[str]
    status: str
    assignee: Optional[str]
    reporter: Optional[str]
    reporter_email: Optional[str]
    department: Optional[str]
    tags: Optional[str]
    sla_deadline: Optional[str]
    triage_confidence: Optional[float]
    triage_reason: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]
    resolved_at: Optional[str]

    class Config:
        from_attributes = True


class TicketTriageResult(BaseModel):
    ticket_no: str
    category: str
    priority: str
    confidence: float
    reason: str
    suggested_assignee: Optional[str] = None
    sla_deadline: Optional[str] = None


class BatchTriageRequest(BaseModel):
    ticket_ids: List[int] = Field(..., min_length=1, max_length=100)


# ====== 报告相关 ======
class ReportRequest(BaseModel):
    report_type: str = Field(..., description="daily/weekly/monthly/custom")
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    format: str = Field(default="pdf", description="pdf/excel/html")

    @validator("report_type")
    def validate_type(cls, v):
        allowed = {"daily", "weekly", "monthly", "custom"}
        if v not in allowed:
            raise ValueError(f"报告类型必须是以下之一: {allowed}")
        return v

    @validator("format")
    def validate_format(cls, v):
        allowed = {"pdf", "excel", "html"}
        if v not in allowed:
            raise ValueError(f"格式必须是以下之一: {allowed}")
        return v


class ReportResponse(BaseModel):
    id: int
    report_type: str
    title: str
    file_format: Optional[str]
    period_start: Optional[str]
    period_end: Optional[str]
    summary_data: Optional[str]
    created_at: Optional[str]

    class Config:
        from_attributes = True


# ====== 统计仪表盘 ======
class DashboardStats(BaseModel):
    total_tickets: int
    open_tickets: int
    resolved_today: int
    avg_resolution_hours: Optional[float]
    p1_critical_count: int
    sla_breach_count: int
    by_category: dict
    by_priority: dict
    by_status: dict
    trend_daily: List[dict]


class AuditLogResponse(BaseModel):
    id: int
    ticket_id: int
    action: str
    old_value: Optional[str]
    new_value: Optional[str]
    operator: str
    remark: Optional[str]
    created_at: Optional[str]

    class Config:
        from_attributes = True


# ====== 知识库/技能 ======
class SkillCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    description: Optional[str] = None
    category: str
    keywords: List[str]
    escalation_rules: Optional[dict] = None
    sla_template: Optional[str] = None


class SkillResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: str
    keywords: str
    escalation_rules: Optional[str]
    sla_template: Optional[str]
    is_active: int
    created_at: Optional[str]

    class Config:
        from_attributes = True
