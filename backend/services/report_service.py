"""报告生成服务 - 支持PDF/Excel/HTML格式的工单分析报告"""
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, String
from loguru import logger

from models.database import Ticket, Report, TicketStatus, TicketPriority

# 报告输出目录
REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data", "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


class ReportService:
    """报告生成引擎"""

    def __init__(self, db: Session):
        self.db = db

    def gather_data(self, period_start: Optional[datetime] = None,
                    period_end: Optional[datetime] = None) -> Dict[str, Any]:
        """收集报告所需数据"""
        query = self.db.query(Ticket)

        if period_start:
            query = query.filter(Ticket.created_at >= period_start)
        if period_end:
            query = query.filter(Ticket.created_at <= period_end)

        tickets = query.all()

        total = len(tickets)
        if total == 0:
            return {
                "total_tickets": 0,
                "by_category": {},
                "by_priority": {},
                "by_status": {},
                "by_source": {},
                "avg_resolution_hours": 0,
                "sla_compliance": 0,
                "top_categories": [],
                "generated_at": datetime.utcnow().isoformat()
            }

        # 按分类统计
        by_category = {}
        for t in tickets:
            cat = t.category or "未分类"
            by_category[cat] = by_category.get(cat, 0) + 1

        # 按优先级统计
        by_priority = {}
        for t in tickets:
            pri = t.priority or "未设置"
            by_priority[pri] = by_priority.get(pri, 0) + 1

        # 按状态统计
        by_status = {}
        for t in tickets:
            st = t.status or "未知"
            by_status[st] = by_status.get(st, 0) + 1

        # 按来源统计
        by_source = {}
        for t in tickets:
            src = t.source or "未知"
            by_source[src] = by_source.get(src, 0) + 1

        # 平均处理时间
        resolved = [t for t in tickets if t.resolved_at and t.created_at]
        avg_hours = 0
        if resolved:
            total_hours = sum(
                (t.resolved_at - t.created_at).total_seconds() / 3600
                for t in resolved
            )
            avg_hours = round(total_hours / len(resolved), 1)

        # SLA合规率
        sla_compliant = 0
        sla_total = 0
        for t in tickets:
            if t.sla_deadline and t.resolved_at:
                sla_total += 1
                if t.resolved_at <= t.sla_deadline:
                    sla_compliant += 1
        sla_rate = round(sla_compliant / sla_total * 100, 1) if sla_total > 0 else 0

        # 热门分类
        top_categories = sorted(by_category.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "total_tickets": total,
            "by_category": by_category,
            "by_priority": by_priority,
            "by_status": by_status,
            "by_source": by_source,
            "avg_resolution_hours": avg_hours,
            "sla_compliance_rate": f"{sla_rate}%",
            "sla_compliant_count": sla_compliant,
            "sla_total_count": sla_total,
            "top_categories": [{"name": name, "count": cnt} for name, cnt in top_categories],
            "resolved_count": len(resolved),
            "generated_at": datetime.utcnow().isoformat()
        }

    def generate_html_report(self, data: Dict[str, Any], title: str = "工单分析报告") -> str:
        """生成HTML格式报告"""
        # 生成饼图数据脚本 (用简单的CSS+HTML替代图表)
        category_rows = ""
        for cat, count in data.get("by_category", {}).items():
            pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
            category_rows += f"""
            <tr>
                <td>{cat}</td>
                <td>{count}</td>
                <td>{pct}%</td>
                <td><div class="bar"><div class="bar-fill" style="width:{pct}%"></div></div></td>
            </tr>"""

        priority_rows = ""
        priority_order = ["P1", "P2", "P3", "P4", "P5"]
        for p in priority_order:
            count = data.get("by_priority", {}).get(p, 0)
            pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
            color = {"P1": "#ef4444", "P2": "#f97316", "P3": "#eab308", "P4": "#3b82f6", "P5": "#6b7280"}.get(p, "#999")
            priority_rows += f"""
            <tr>
                <td><span class="badge" style="background:{color}">{p}</span></td>
                <td>{count}</td>
                <td>{pct}%</td>
            </tr>"""

        status_rows = ""
        for st, count in data.get("by_status", {}).items():
            pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
            status_rows += f"""<tr><td>{st}</td><td>{count}</td><td>{pct}%</td></tr>"""

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; background: #f8fafc; color: #1e293b; padding: 40px; }}
.header {{ text-align: center; padding: 30px; background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; border-radius: 16px; margin-bottom: 30px; }}
.header h1 {{ font-size: 28px; margin-bottom: 8px; }}
.header p {{ opacity: 0.9; }}
.grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 30px; }}
.card {{ background: white; border-radius: 12px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
.card .label {{ font-size: 14px; color: #64748b; margin-bottom: 8px; }}
.card .value {{ font-size: 32px; font-weight: 700; color: #1e293b; }}
.section {{ background: white; border-radius: 12px; padding: 24px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
.section h2 {{ font-size: 18px; margin-bottom: 16px; color: #334155; border-bottom: 2px solid #6366f1; padding-bottom: 8px; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
th {{ background: #f1f5f9; font-weight: 600; color: #475569; }}
.badge {{ padding: 3px 10px; border-radius: 12px; color: white; font-size: 12px; font-weight: 600; }}
.bar {{ height: 8px; background: #e2e8f0; border-radius: 4px; overflow: hidden; }}
.bar-fill {{ height: 100%; background: linear-gradient(90deg, #6366f1, #8b5cf6); border-radius: 4px; }}
.footer {{ text-align: center; padding: 20px; color: #94a3b8; font-size: 13px; }}
</style>
</head>
<body>
<div class="header">
    <h1>📋 {title}</h1>
    <p>报告生成时间: {data.get('generated_at', '')}</p>
</div>

<div class="grid">
    <div class="card">
        <div class="label">工单总数</div>
        <div class="value">{data['total_tickets']}</div>
    </div>
    <div class="card">
        <div class="label">已解决</div>
        <div class="value">{data.get('resolved_count', 0)}</div>
    </div>
    <div class="card">
        <div class="label">平均处理(小时)</div>
        <div class="value">{data.get('avg_resolution_hours', 0)}</div>
    </div>
    <div class="card">
        <div class="label">SLA合规率</div>
        <div class="value">{data.get('sla_compliance_rate', 'N/A')}</div>
    </div>
</div>

<div class="section">
    <h2>📊 分类分布</h2>
    <table>
        <thead><tr><th>分类</th><th>数量</th><th>占比</th><th>分布</th></tr></thead>
        <tbody>{category_rows}</tbody>
    </table>
</div>

<div class="section">
    <h2>🔥 优先级分布</h2>
    <table>
        <thead><tr><th>优先级</th><th>数量</th><th>占比</th></tr></thead>
        <tbody>{priority_rows}</tbody>
    </table>
</div>

<div class="section">
    <h2>📌 状态分布</h2>
    <table>
        <thead><tr><th>状态</th><th>数量</th><th>占比</th></tr></thead>
        <tbody>{status_rows}</tbody>
    </table>
</div>

<div class="section">
    <h2>🏆 热门分类 Top 5</h2>
    <table>
        <thead><tr><th>排名</th><th>分类</th><th>工单数</th></tr></thead>
        <tbody>
            {''.join(f'<tr><td>{i+1}</td><td>{item["name"]}</td><td>{item["count"]}</td></tr>' for i, item in enumerate(data.get('top_categories', [])))}
        </tbody>
    </table>
</div>

<div class="footer">
    <p>🤖 由 AI 工单分诊系统自动生成 | Ticket Triage Agent System</p>
</div>
</body>
</html>"""
        return html

    def generate_excel_report(self, data: Dict[str, Any], title: str = "工单分析报告") -> str:
        """生成Excel格式报告 (生成CSV备用)"""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.chart import PieChart, BarChart, Reference
            from openpyxl.utils import get_column_letter

            filepath = os.path.join(REPORT_DIR, f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx")
            wb = openpyxl.Workbook()

            # === Sheet1: 概览 ===
            ws = wb.active
            ws.title = "概览"

            # 样式
            header_font = Font(name="微软雅黑", size=14, bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
            sub_font = Font(name="微软雅黑", size=11, bold=True)
            thin_border = Border(
                left=Side(style="thin"), right=Side(style="thin"),
                top=Side(style="thin"), bottom=Side(style="thin")
            )

            ws.merge_cells("A1:D1")
            ws["A1"] = title
            ws["A1"].font = header_font
            ws["A1"].fill = header_fill
            ws["A1"].alignment = Alignment(horizontal="center")

            summary = [
                ("工单总数", data["total_tickets"]),
                ("已解决", data.get("resolved_count", 0)),
                ("平均处理时间(小时)", data.get("avg_resolution_hours", 0)),
                ("SLA合规率", data.get("sla_compliance_rate", "N/A")),
                ("生成时间", data.get("generated_at", "")),
            ]
            for i, (label, value) in enumerate(summary, 2):
                ws.cell(row=i, column=1, value=label).font = sub_font
                ws.cell(row=i, column=2, value=value)
                ws.cell(row=i, column=1).border = thin_border
                ws.cell(row=i, column=2).border = thin_border

            # === Sheet2: 分类统计 ===
            ws2 = wb.create_sheet("分类统计")
            ws2.append(["分类", "数量", "占比"])
            for cat, count in data.get("by_category", {}).items():
                pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
                ws2.append([cat, count, f"{pct}%"])

            # 添加饼图
            if data.get("by_category"):
                pie = PieChart()
                pie.title = "工单分类分布"
                labels = Reference(ws2, min_col=1, min_row=2, max_row=1 + len(data["by_category"]))
                values = Reference(ws2, min_col=2, min_row=1, max_row=1 + len(data["by_category"]))
                pie.add_data(values, titles_from_data=True)
                pie.set_categories(labels)
                ws2.add_chart(pie, "E2")

            # === Sheet3: 优先级统计 ===
            ws3 = wb.create_sheet("优先级统计")
            ws3.append(["优先级", "数量", "占比"])
            for p in ["P1", "P2", "P3", "P4", "P5"]:
                count = data.get("by_priority", {}).get(p, 0)
                pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
                ws3.append([p, count, f"{pct}%"])

            # 添加柱状图
            if data.get("by_priority"):
                bar = BarChart()
                bar.title = "优先级分布"
                bar.y_axis.title = "数量"
                bar.x_axis.title = "优先级"
                data_ref = Reference(ws3, min_col=2, min_row=1, max_row=6)
                cats_ref = Reference(ws3, min_col=1, min_row=2, max_row=6)
                bar.add_data(data_ref, titles_from_data=True)
                bar.set_categories(cats_ref)
                bar.shape = 4
                ws3.add_chart(bar, "E2")

            # === Sheet4: 热门分类 ===
            ws4 = wb.create_sheet("热门分类Top5")
            ws4.append(["排名", "分类", "工单数"])
            for i, item in enumerate(data.get("top_categories", []), 1):
                ws4.append([i, item["name"], item["count"]])

            # 调整列宽
            for ws_sheet in [ws, ws2, ws3, ws4]:
                for col in range(1, 6):
                    ws_sheet.column_dimensions[get_column_letter(col)].width = 18

            wb.save(filepath)
            logger.success(f"Excel报告已生成: {filepath}")
            return filepath
        except ImportError:
            logger.warning("openpyxl未安装，回退到CSV")
            return self._generate_csv(data, title)

    def _generate_csv(self, data: Dict[str, Any], title: str) -> str:
        """生成CSV格式报告"""
        filepath = os.path.join(REPORT_DIR, f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv")
        with open(filepath, "w", encoding="utf-8-sig") as f:
            f.write(f"报告: {title}\n")
            f.write(f"生成时间: {data.get('generated_at', '')}\n\n")
            f.write("分类,数量,占比\n")
            for cat, count in data.get("by_category", {}).items():
                pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
                f.write(f"{cat},{count},{pct}%\n")
            f.write("\n优先级,数量,占比\n")
            for p in ["P1", "P2", "P3", "P4", "P5"]:
                count = data.get("by_priority", {}).get(p, 0)
                pct = round(count / data["total_tickets"] * 100, 1) if data["total_tickets"] > 0 else 0
                f.write(f"{p},{count},{pct}%\n")
        return filepath

    def generate_report(self, report_type: str, format: str = "html",
                        period_start: Optional[datetime] = None,
                        period_end: Optional[datetime] = None) -> Dict[str, Any]:
        """生成报告主入口"""
        # 自动计算时间范围
        now = datetime.utcnow()
        if not period_start and not period_end:
            if report_type == "daily":
                period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                period_end = now
            elif report_type == "weekly":
                period_start = now - timedelta(days=7)
                period_end = now
            elif report_type == "monthly":
                period_start = now - timedelta(days=30)
                period_end = now

        title_map = {
            "daily": f"日报 - {now.strftime('%Y年%m月%d日')}",
            "weekly": f"周报 - {now.strftime('%Y年%m月%d日')}",
            "monthly": f"月报 - {now.strftime('%Y年%m月')}",
            "custom": f"自定义报告 - {now.strftime('%Y年%m月%d日')}"
        }
        title = title_map.get(report_type, "工单分析报告")

        # 收集数据
        data = self.gather_data(period_start, period_end)

        # 生成文件
        filepath = ""
        if format == "html":
            html_content = self.generate_html_report(data, title)
            filepath = os.path.join(REPORT_DIR, f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html_content)
        elif format == "excel":
            filepath = self.generate_excel_report(data, title)
        elif format == "pdf":
            filepath = self._generate_html_as_pdf(data, title)

        # 保存报告记录到数据库
        report_record = Report(
            report_type=report_type,
            title=title,
            file_path=filepath,
            file_format=format,
            period_start=period_start,
            period_end=period_end,
            summary_data=json.dumps(data, ensure_ascii=False, default=str)
        )
        self.db.add(report_record)
        self.db.flush()

        return {
            "id": report_record.id,
            "report_type": report_type,
            "title": title,
            "file_format": format,
            "file_path": filepath,
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "summary": data,
            "created_at": report_record.created_at.isoformat()
        }

    def _generate_html_as_pdf(self, data: Dict[str, Any], title: str) -> str:
        """尝试生成PDF，失败则回退到HTML"""
        try:
            from weasyprint import HTML
            html_content = self.generate_html_report(data, title)
            filepath = os.path.join(REPORT_DIR, f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf")
            HTML(string=html_content).write_pdf(filepath)
            return filepath
        except Exception as e:
            logger.warning(f"PDF生成失败，回退到HTML: {e}")
            filepath = os.path.join(REPORT_DIR, f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(self.generate_html_report(data, title))
            return filepath
