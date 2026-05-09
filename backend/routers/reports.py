"""报告生成 API 路由"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session
from loguru import logger
import os

from models.database import get_sync_engine, Report
from models.schemas import ReportRequest, ReportResponse
from services.report_service import ReportService, REPORT_DIR

router = APIRouter(prefix="/api/reports", tags=["报告管理"])


def get_db():
    engine = get_sync_engine()
    from sqlalchemy.orm import Session as SyncSession
    session = SyncSession(engine)
    try:
        yield session
    finally:
        session.close()


@router.post("/generate")
def generate_report(report_req: ReportRequest, db: Session = Depends(get_db)):
    """生成报告"""
    from datetime import datetime

    period_start = None
    period_end = None
    if report_req.period_start:
        period_start = datetime.fromisoformat(report_req.period_start)
    if report_req.period_end:
        period_end = datetime.fromisoformat(report_req.period_end)

    service = ReportService(db)
    result = service.generate_report(
        report_type=report_req.report_type,
        format=report_req.format,
        period_start=period_start,
        period_end=period_end
    )
    db.commit()

    return {
        "message": "报告生成成功",
        **result
    }


@router.get("/", response_model=List[ReportResponse])
def list_reports(
    report_type: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取报告列表"""
    query = db.query(Report)
    if report_type:
        query = query.filter(Report.report_type == report_type)
    reports = query.order_by(Report.created_at.desc()).limit(limit).all()
    return reports


@router.get("/{report_id}")
def get_report(report_id: int, db: Session = Depends(get_db)):
    """获取报告详情/下载"""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    if report.file_path and os.path.exists(report.file_path):
        media_type_map = {
            "html": "text/html",
            "pdf": "application/pdf",
            "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        }
        media_type = media_type_map.get(report.file_format, "application/octet-stream")
        return FileResponse(report.file_path, media_type=media_type, filename=os.path.basename(report.file_path))

    raise HTTPException(status_code=404, detail="报告文件不存在")


@router.get("/{report_id}/view")
def view_report(report_id: int, db: Session = Depends(get_db)):
    """在线查看HTML报告"""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    if report.file_path and os.path.exists(report.file_path) and report.file_path.endswith(".html"):
        with open(report.file_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)

    raise HTTPException(status_code=404, detail="HTML报告文件不存在")


@router.delete("/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    """删除报告"""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    # 删除文件
    if report.file_path and os.path.exists(report.file_path):
        os.remove(report.file_path)

    db.delete(report)
    db.commit()
    return {"message": "报告已删除"}
