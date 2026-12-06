from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal, get_db
from app.models.background_job import BackgroundJob
from app.models.submission import Submission
from app.models.widget import Widget

logger = logging.getLogger(__name__)
router = APIRouter(tags=["public widgets"])

MAX_BODY_BYTES = 16 * 1024
SUBMISSION_LIMIT = 8
RATE_WINDOW_SECONDS = 60
_RATE_BUCKETS: dict[str, tuple[float, int]] = {}
_RATE_LOCK = threading.Lock()
_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
_PHONE_RE = re.compile(r"^[+0-9().\-\s]{6,32}$")


class PublicSubmissionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: dict[str, str] = Field(default_factory=dict, max_length=20)
    # Bots often fill this off-screen field. Real visitors leave it empty.
    website: str = Field(default="", max_length=200)


def _find_widget(public_id: str, db: Session) -> Widget:
    widget = db.scalar(select(Widget).where(Widget.public_id == public_id, Widget.is_active.is_(True)))
    if widget is None:
        raise HTTPException(status_code=404, detail="Widget not found")
    return widget


def _cors_headers(widget: Widget, origin: str | None) -> dict[str, str]:
    if origin and origin in (widget.allowed_origins or []):
        return {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
    return {}


def _origin_is_allowed(widget: Widget, origin: str | None) -> bool:
    # No Origin is useful for curl/server-to-server acceptance probes.
    # Browsers always send Origin for cross-origin fetches.
    return origin is None or origin in (widget.allowed_origins or [])


def _rate_limited(widget_id: str, client_ip: str) -> bool:
    now = time.monotonic()
    key = f"{widget_id}:{client_ip}"
    with _RATE_LOCK:
        # Opportunistic pruning prevents unbounded growth in a long-running demo process.
        if len(_RATE_BUCKETS) > 10_000:
            expired = [bucket for bucket, (started, _) in _RATE_BUCKETS.items()
                       if now - started >= RATE_WINDOW_SECONDS]
            for bucket in expired:
                _RATE_BUCKETS.pop(bucket, None)
        started, count = _RATE_BUCKETS.get(key, (now, 0))
        if now - started >= RATE_WINDOW_SECONDS:
            started, count = now, 0
        if count >= SUBMISSION_LIMIT:
            _RATE_BUCKETS[key] = (started, count)
            return True
        _RATE_BUCKETS[key] = (started, count + 1)
        return False


def _validate_submission_fields(widget: Widget, payload: PublicSubmissionPayload) -> dict[str, str]:
    configured = {item["key"]: item for item in (widget.fields or [])}
    submitted = payload.data
    unknown = sorted(set(submitted) - set(configured))
    if unknown:
        raise ValueError("Submission contains fields that are not configured for this widget")

    cleaned: dict[str, str] = {}
    for key, definition in configured.items():
        value = submitted.get(key)
        if value is None:
            if definition.get("required", True):
                raise ValueError(f"The {definition.get('label', key)} field is required")
            continue
        value = value.strip()
        if definition.get("required", True) and not value:
            raise ValueError(f"The {definition.get('label', key)} field is required")
        if len(value) > 2_000:
            raise ValueError(f"The {definition.get('label', key)} field is too long")
        field_type = definition.get("type", "text")
        if value and field_type == "email" and not _EMAIL_RE.fullmatch(value):
            raise ValueError(f"The {definition.get('label', key)} field must be a valid email")
        if value and field_type == "tel" and not _PHONE_RE.fullmatch(value):
            raise ValueError(f"The {definition.get('label', key)} field must be a valid phone number")
        cleaned[key] = value

    total_chars = sum(len(key) + len(value) for key, value in cleaned.items())
    if total_chars > 12_000:
        raise ValueError("Submission data is too large")
    return cleaned


async def _lookup_provider_a(ip: str) -> tuple[str | None, str | None] | None:
    # ip-api.com's free endpoint is HTTP-only and intended for non-commercial use.
    async with httpx.AsyncClient(timeout=2.5) as client:
        response = await client.get(
            f"http://ip-api.com/json/{ip}",
            params={"fields": "status,country,city"},
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "success":
            return None
        return payload.get("country"), payload.get("city")


async def _lookup_provider_b(ip: str) -> tuple[str | None, str | None] | None:
    async with httpx.AsyncClient(timeout=2.5) as client:
        response = await client.get(f"https://ipapi.co/{ip}/json/")
        response.raise_for_status()
        payload = response.json()
        if payload.get("error"):
            return None
        return payload.get("country_name"), payload.get("city")


async def lookup_geo(ip: str) -> tuple[str | None, str | None]:
    try:
        parsed = ipaddress.ip_address(ip)
        if not parsed.is_global:
            return None, None
    except ValueError:
        return None, None

    try:
        result = await _lookup_provider_a(ip)
        if result and any(result):
            return result
    except Exception as exc:
        logger.info("Geo provider A unavailable (%s)", type(exc).__name__)

    try:
        result = await _lookup_provider_b(ip)
        if result and any(result):
            return result
    except Exception as exc:
        logger.info("Geo provider B unavailable (%s)", type(exc).__name__)

    return None, None


def _hash_ip(ip: str) -> str:
    return hmac.new(settings.jwt_secret.encode("utf-8"), ip.encode("utf-8"), hashlib.sha256).hexdigest()


def send_confirmation_notification(payload: dict[str, Any]) -> None:
    # The capstone permits a console notification. Do not log visitor PII.
    logger.info("Lead notification processed for submission %s", payload["submission_id"])


def _safe_notification(payload: dict[str, Any]) -> None:
    try:
        send_confirmation_notification(payload)
    except Exception as exc:
        # A secondary notification failure must never change the stored submission response.
        logger.warning("Lead notification failed (%s)", type(exc).__name__)


@router.get("/widget.js")
def widget_bootstrap(id: str, db: Session = Depends(get_db)) -> Response:
    widget = _find_widget(id, db)
    base_url = settings.api_public_base_url.rstrip("/")
    script = f'''(function(){{
  "use strict";
  var current = document.currentScript;
  if (!current) return;
  var source = new URL(current.src);
  var widgetId = source.searchParams.get("id");
  if (!widgetId) return;
  var loader = document.createElement("script");
  loader.src = source.origin + "/assets/widget.v1.js";
  loader.async = true;
  loader.dataset.widgetId = widgetId;
  loader.dataset.apiBase = source.origin;
  current.parentNode.insertBefore(loader, current.nextSibling);
}})();'''
    return Response(
        content=script,
        media_type="application/javascript",
        headers={"Cache-Control": "public, max-age=60", "X-Widget-Version": str(widget.version)},
    )


@router.get("/assets/widget.v1.js")
def versioned_widget_asset() -> FileResponse:
    asset_path = Path(__file__).resolve().parents[2] / "static" / "widget.v1.js"
    return FileResponse(
        asset_path,
        media_type="application/javascript",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.get("/api/v1/public/widgets/{public_id}/config")
def public_widget_config(
    public_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    widget = _find_widget(public_id, db)
    origin = request.headers.get("origin")
    if not _origin_is_allowed(widget, origin):
        return JSONResponse({"detail": "Origin not allowed"}, status_code=403)

    etag = f'W/"{widget.public_id}-{widget.version}"'
    headers = {
        **_cors_headers(widget, origin),
        "Cache-Control": "public, max-age=60, stale-while-revalidate=300",
        "ETag": etag,
    }
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)

    return JSONResponse(
        {
            "public_id": widget.public_id,
            "title": widget.title,
            "description": widget.description,
            "widget_type": widget.widget_type,
            "button_text": widget.button_text,
            "fields": widget.fields,
            "version": widget.version,
            "submission_url": f"{settings.api_public_base_url.rstrip('/')}/api/v1/public/widgets/{widget.public_id}/submissions",
        },
        headers=headers,
    )


@router.options("/api/v1/public/widgets/{public_id}/submissions")
def public_submission_preflight(
    public_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    widget = _find_widget(public_id, db)
    origin = request.headers.get("origin")
    requested_method = request.headers.get("access-control-request-method", "POST").upper()
    if not origin or not _origin_is_allowed(widget, origin) or requested_method != "POST":
        return JSONResponse({"detail": "Origin or method not allowed"}, status_code=403)
    return Response(
        status_code=204,
        headers={
            **_cors_headers(widget, origin),
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Max-Age": "600",
        },
    )


@router.post("/api/v1/public/widgets/{public_id}/submissions", status_code=status.HTTP_201_CREATED)
async def create_public_submission(
    public_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> Response:
    widget = _find_widget(public_id, db)
    origin = request.headers.get("origin")
    if not _origin_is_allowed(widget, origin):
        return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
    cors = _cors_headers(widget, origin)

    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_BODY_BYTES:
                return JSONResponse({"detail": "Payload too large"}, status_code=413, headers=cors)
        except ValueError:
            return JSONResponse({"detail": "Invalid Content-Length"}, status_code=400, headers=cors)

    client_ip = request.client.host if request.client else "unknown"
    if _rate_limited(widget.public_id, client_ip):
        return JSONResponse(
            {"detail": "Too many submissions. Please try again later."},
            status_code=429,
            headers={**cors, "Retry-After": str(RATE_WINDOW_SECONDS)},
        )

    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "Payload too large"}, status_code=413, headers=cors)
    if not body:
        return JSONResponse({"detail": "A JSON request body is required"}, status_code=400, headers=cors)
    try:
        raw_payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JSONResponse({"detail": "Malformed JSON body"}, status_code=400, headers=cors)
    try:
        payload = PublicSubmissionPayload.model_validate(raw_payload)
        cleaned_data = _validate_submission_fields(widget, payload)
    except ValidationError as exc:
        safe_errors = [
            {"loc": list(item.get("loc", ())), "msg": item.get("msg", "Invalid value"), "type": item.get("type", "value_error")}
            for item in exc.errors()
        ]
        return JSONResponse({"detail": safe_errors}, status_code=422, headers=cors)
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=422, headers=cors)

    if payload.website.strip():
        # Quietly pretend success so simple bots do not learn the honeypot rule.
        return JSONResponse({"status": "accepted"}, status_code=202, headers=cors)

    country, city = await lookup_geo(client_ip)
    submission = Submission(
        widget_id=widget.id,
        tenant_id=widget.tenant_id,
        data=cleaned_data,
        visitor_ip_hash=_hash_ip(client_ip),
        country=country,
        city=city,
        spam_status="accepted",
    )
    db.add(submission)
    db.flush()
    job = BackgroundJob(submission_id=submission.id, job_type="submission_notification", status="pending")
    db.add(job)
    db.commit()
    db.refresh(submission)

    background_tasks.add_task(_safe_notification, {"submission_id": str(submission.id)})
    return JSONResponse(
        {"status": "accepted", "submission_id": str(submission.id)},
        status_code=201,
        headers=cors,
    )