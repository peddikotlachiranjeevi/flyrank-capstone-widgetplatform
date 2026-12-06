import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_tenant
from app.core.config import settings
from app.db.session import get_db
from app.models.tenant import Tenant
from app.models.widget import Widget
from app.schemas.widget import WidgetCreate, WidgetRead, WidgetUpdate

router = APIRouter(prefix="/api/v1/widgets", tags=["widgets"])


def _serialize(widget: Widget) -> WidgetRead:
    base_url = settings.api_public_base_url.rstrip("/")
    return WidgetRead(
        id=widget.id,
        public_id=widget.public_id,
        title=widget.title,
        description=widget.description,
        widget_type=widget.widget_type,
        button_text=widget.button_text,
        fields=widget.fields,
        allowed_origins=widget.allowed_origins,
        is_active=widget.is_active,
        version=widget.version,
        embed_snippet=f'<script src="{base_url}/widget.js?id={widget.public_id}" defer></script>',
        created_at=widget.created_at,
        updated_at=widget.updated_at,
    )


def _owned_widget(widget_id: uuid.UUID, tenant_id: uuid.UUID, db: Session) -> Widget:
    widget = db.scalar(select(Widget).where(Widget.id == widget_id, Widget.tenant_id == tenant_id))
    if widget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Widget not found")
    return widget


@router.post("", response_model=WidgetRead, status_code=status.HTTP_201_CREATED)
def create_widget(
    payload: WidgetCreate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> WidgetRead:
    widget = Widget(
        tenant_id=tenant.id,
        public_id=secrets.token_urlsafe(18),
        title=payload.title.strip(),
        description=payload.description,
        widget_type=payload.widget_type,
        button_text=payload.button_text.strip(),
        fields=[item.model_dump() for item in payload.fields],
        allowed_origins=payload.allowed_origins,
    )
    db.add(widget)
    db.commit()
    db.refresh(widget)
    return _serialize(widget)


@router.get("", response_model=list[WidgetRead])
def list_widgets(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> list[WidgetRead]:
    widgets = db.scalars(select(Widget).where(Widget.tenant_id == tenant.id).order_by(Widget.created_at.desc())).all()
    return [_serialize(widget) for widget in widgets]


@router.get("/{widget_id}", response_model=WidgetRead)
def get_widget(
    widget_id: uuid.UUID,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> WidgetRead:
    return _serialize(_owned_widget(widget_id, tenant.id, db))


@router.patch("/{widget_id}", response_model=WidgetRead)
def update_widget(
    widget_id: uuid.UUID,
    payload: WidgetUpdate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> WidgetRead:
    widget = _owned_widget(widget_id, tenant.id, db)
    changes = payload.model_dump(exclude_unset=True)
    non_nullable = {"title", "widget_type", "button_text", "fields", "allowed_origins", "is_active"}
    if any(key in changes and changes[key] is None for key in non_nullable):
        raise HTTPException(status_code=422, detail="Required widget properties cannot be null")
    if "fields" in changes and changes["fields"] is not None:
        changes["fields"] = [item.model_dump() for item in payload.fields or []]
    for key, value in changes.items():
        setattr(widget, key, value.strip() if key in {"title", "button_text"} and isinstance(value, str) else value)
    if changes:
        widget.version += 1
    db.commit()
    db.refresh(widget)
    return _serialize(widget)


@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(
    widget_id: uuid.UUID,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> Response:
    widget = _owned_widget(widget_id, tenant.id, db)
    db.delete(widget)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)