from datetime import datetime, date
from sqlalchemy import case
from app.models import Task

def fmt_dt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%b %d, %Y • %I:%M %p")


def fmt_date(d: date | None) -> str:
    if not d:
        return ""
    return d.strftime("%b %d, %Y")


def parse_date(s: str | None):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def priority_rank_expr():
    return case(
        (Task.priority == "High", 3),
        (Task.priority == "Medium", 2),
        (Task.priority == "Low", 1),
        else_=0,
    )