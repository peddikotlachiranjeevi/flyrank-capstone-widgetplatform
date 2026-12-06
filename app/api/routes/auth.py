from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.tenant import Tenant
from app.schemas.auth import LoginRequest, SignupRequest, TenantSummary, TokenResponse

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


def _token_response(tenant: Tenant) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(str(tenant.id)),
        expires_in=settings.access_token_minutes * 60,
        tenant=TenantSummary.model_validate(tenant),
    )


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = str(payload.email).lower()
    existing = db.scalar(select(Tenant).where(Tenant.email == email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    tenant = Tenant(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(tenant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    db.refresh(tenant)
    return _token_response(tenant)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = str(payload.email).lower()
    tenant = db.scalar(select(Tenant).where(Tenant.email == email))
    if tenant is None or not verify_password(payload.password, tenant.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is disabled")
    return _token_response(tenant)