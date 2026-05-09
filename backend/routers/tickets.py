"""工单管理 API 路由"""
import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from loguru import logger

from models.database import Ticket, AuditLog, TicketStatus, get_sync_engine
from models.schemas import (
    TicketCreate, TicketUpdate, TicketResponse, TicketTriageResult,
    BatchTriageRequest, AuditLogResponse
)
from services.triage_agent import TriageAgent

router = APIRouter(prefix="/api/tickets", tags=["工单管理"])


# 依赖注入 - 简单同步Session管理
def get_db():
    engine = get_sync_engine()
    from sqlalchemy.orm import Session as SyncSession
    session = SyncSession(engine)
    try:
        yield session
    finally:
        session.close()


@router.get("/", response_model=List[TicketResponse])
def list_tickets(
    status: Optional[str] = Query(None, description="按状态筛选"),
    priority: Optional[str] = Query(None, description="按优先级筛选"),
    category: Optional[str] = Query(None, description="按分类筛选"),
    search: Optional[str] = Query(None, description="搜索标题/描述"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """获取工单列表，支持筛选和搜索"""
    query = db.query(Ticket)

    if status:
        query = query.filter(Ticket.status == status)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.category == category)
    if search:
        query = query.filter(
            Ticket.title.contains(search) | Ticket.description.contains(search)
        )

    tickets = query.order_by(Ticket.created_at.desc()).offset(offset).limit(limit).all()
    return tickets


@router.get("/stats/dashboard")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """获取仪表盘统计数据"""
    total = db.query(Ticket).count()
    open_count = db.query(Ticket).filter(
        Ticket.status.in_(["新建", "分诊中", "已分配", "处理中", "挂起"])
    ).count()

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    resolved_today = db.query(Ticket).filter(
        Ticket.status == "已解决",
        Ticket.resolved_at >= today_start
    ).count()

    p1_count = db.query(Ticket).filter(Ticket.priority == "P1").count()

    # SLA违规计数
    now = datetime.utcnow()
    sla_breach = db.query(Ticket).filter(
        Ticket.sla_deadline.isnot(None),
        Ticket.sla_deadline < now,
        Ticket.status.notin_(["已解决", "已关闭"])
    ).count()

    # 按分类
    by_category = {}
    tickets = db.query(Ticket).all()
    for t in tickets:
        cat = t.category or "未分类"
        by_category[cat] = by_category.get(cat, 0) + 1

    # 按优先级
    by_priority = {}
    for p in ["P1", "P2", "P3", "P4", "P5"]:
        count = db.query(Ticket).filter(Ticket.priority == p).count()
        if count > 0:
            by_priority[p] = count

    # 按状态
    by_status = {}
    for t in tickets:
        st = t.status or "未知"
        by_status[st] = by_status.get(st, 0) + 1

    # 趋势 (最近7天)
    trend = []
    for i in range(6, -1, -1):
        day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        from datetime import timedelta
        day = day_start - timedelta(days=i)
        next_day = day + timedelta(days=1)
        created = db.query(Ticket).filter(
            Ticket.created_at >= day, Ticket.created_at < next_day
        ).count()
        resolved = db.query(Ticket).filter(
            Ticket.resolved_at >= day, Ticket.resolved_at < next_day
        ).count()
        trend.append({
            "date": day.strftime("%m-%d"),
            "created": created,
            "resolved": resolved
        })

    # 平均解决时间
    resolved_tickets = db.query(Ticket).filter(
        Ticket.resolved_at.isnot(None),
        Ticket.created_at.isnot(None)
    ).all()
    avg_hours = None
    if resolved_tickets:
        total_hours = sum(
            (t.resolved_at - t.created_at).total_seconds() / 3600
            for t in resolved_tickets
        )
        avg_hours = round(total_hours / len(resolved_tickets), 1)

    return {
        "total_tickets": total,
        "open_tickets": open_count,
        "resolved_today": resolved_today,
        "avg_resolution_hours": avg_hours,
        "p1_critical_count": p1_count,
        "sla_breach_count": sla_breach,
        "by_category": by_category,
        "by_priority": by_priority,
        "by_status": by_status,
        "trend_daily": trend
    }


@router.post("/", response_model=TicketTriageResult)
def create_ticket(ticket_data: TicketCreate, db: Session = Depends(get_db)):
    """创建新工单并自动分诊"""
    import uuid

    ticket_no = f"TK-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    tags_json = json.dumps(ticket_data.tags) if ticket_data.tags else None

    ticket = Ticket(
        ticket_no=ticket_no,
        title=ticket_data.title,
        description=ticket_data.description,
        source=ticket_data.source,
        reporter=ticket_data.reporter,
        reporter_email=ticket_data.reporter_email,
        department=ticket_data.department,
        tags=tags_json,
        status=TicketStatus.NEW.value
    )
    db.add(ticket)
    db.flush()

    # 自动分诊
    agent = TriageAgent(db)
    result = agent.triage_ticket(ticket)
    db.commit()

    logger.success(f"工单 {ticket_no} 创建并分诊成功")
    return result


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """获取工单详情"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket(ticket_id: int, update: TicketUpdate, db: Session = Depends(get_db)):
    """更新工单"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")

    changes = {}
    if update.title is not None:
        changes["title"] = (ticket.title, update.title)
        ticket.title = update.title
    if update.description is not None:
        changes["description"] = ("[已更新]", update.description[:100] + "...")
        ticket.description = update.description
    if update.status is not None:
        changes["status"] = (ticket.status, update.status)
        ticket.status = update.status
        if update.status in ["已解决", "已关闭"]:
            ticket.resolved_at = datetime.utcnow()
    if update.assignee is not None:
        changes["assignee"] = (ticket.assignee, update.assignee)
        ticket.assignee = update.assignee
    if update.priority is not None:
        changes["priority"] = (ticket.priority, update.priority)
        ticket.priority = update.priority
    if update.category is not None:
        changes["category"] = (ticket.category, update.category)
        ticket.category = update.category
    if update.tags is not None:
        old_tags = ticket.tags
        ticket.tags = json.dumps(update.tags)
        changes["tags"] = (old_tags, ticket.tags)

    ticket.updated_at = datetime.utcnow()

    # 审计日志
    for field, (old_val, new_val) in changes.items():
        audit = AuditLog(
            ticket_id=ticket.id,
            action=f"更新{field}",
            old_value=str(old_val),
            new_value=str(new_val),
            operator=update.remark or "user"
        )
        db.add(audit)

    db.commit()
    db.refresh(ticket)
    return ticket


@router.post("/{ticket_id}/retriage", response_model=TicketTriageResult)
def retriage_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """重新分诊工单"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")

    agent = TriageAgent(db)
    result = agent.triage_ticket(ticket)
    db.commit()
    return result


@router.post("/batch-triage")
def batch_triage(request: BatchTriageRequest, db: Session = Depends(get_db)):
    """批量分诊"""
    agent = TriageAgent(db)
    results = agent.batch_triage(request.ticket_ids)
    db.commit()
    return {"message": f"批量分诊完成，共{len(results)}条", "results": results}


@router.delete("/{ticket_id}")
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """删除工单"""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    db.delete(ticket)
    db.commit()
    return {"message": f"工单 {ticket.ticket_no} 已删除"}


@router.get("/{ticket_id}/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(ticket_id: int, db: Session = Depends(get_db)):
    """获取工单审计日志"""
    logs = db.query(AuditLog).filter(
        AuditLog.ticket_id == ticket_id
    ).order_by(AuditLog.created_at.desc()).limit(100).all()
    return logs
