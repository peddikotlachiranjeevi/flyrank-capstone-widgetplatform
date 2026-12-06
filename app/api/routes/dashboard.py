from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_tenant
from app.db.session import get_db
from app.models.submission import Submission
from app.models.widget import Widget
from app.models.tenant import Tenant

router = APIRouter(prefix="/api/v1/dashboard", tags=["owner dashboard"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    widget_count = db.scalar(
        select(func.count()).select_from(Widget).where(Widget.tenant_id == tenant.id)
    ) or 0
    submission_count = db.scalar(
        select(func.count()).select_from(Submission).where(Submission.tenant_id == tenant.id)
    ) or 0
    spam_count = db.scalar(
        select(func.count()).select_from(Submission).where(
            Submission.tenant_id == tenant.id,
            Submission.spam_status != "accepted",
        )
    ) or 0

    locations = db.execute(
        select(Submission.country, Submission.city, func.count())
        .where(Submission.tenant_id == tenant.id)
        .group_by(Submission.country, Submission.city)
        .order_by(func.count().desc())
    ).all()

    return {
        "widgets": widget_count,
        "submissions": submission_count,
        "spam_submissions": spam_count,
        "geo_breakdown": [
            {"country": country, "city": city, "count": count}
            for country, city, count in locations
        ],
    }


@router.get("/submissions")
def dashboard_submissions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    widget_id: UUID | None = None,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    query = select(Submission).where(Submission.tenant_id == tenant.id)
    if widget_id:
        query = query.where(Submission.widget_id == widget_id)

    rows = db.scalars(
        query.order_by(Submission.created_at.desc()).offset(offset).limit(limit)
    ).all()

    return {
        "items": [
            {
                "id": str(row.id),
                "widget_id": str(row.widget_id),
                "data": row.data,
                "country": row.country,
                "city": row.city,
                "spam_status": row.spam_status,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
        "limit": limit,
        "offset": offset,
    }
