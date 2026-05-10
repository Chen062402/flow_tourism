from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.security import create_access_token, decode_token, verify_password
from app.models.admin import AdminUser
from app.schemas.auth import LoginRequest, TokenResponse, VisitorLoginRequest, VisitorTokenResponse

router = APIRouter()
security = HTTPBearer()


@router.post("/login")
async def login(payload: LoginRequest, session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(AdminUser).where(AdminUser.username == payload.username))
    admin = result.scalar_one_or_none()
    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    token = create_access_token(str(admin.id), role="admin")
    return {
        "code": 0,
        "data": TokenResponse(access_token=token, admin_name=admin.username).model_dump(),
        "msg": "登录成功"
    }


@router.post("/visitor-login")
async def visitor_login(payload: VisitorLoginRequest):
    token = create_access_token(payload.device_id, role="visitor")
    return {
        "code": 0,
        "data": VisitorTokenResponse(access_token=token, visitor_name=payload.name).model_dump(),
        "msg": "登录成功"
    }


@router.post("/refresh")
async def refresh(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_db)
):
    payload = decode_token(credentials.credentials)
    admin = await session.get(AdminUser, int(payload.get("sub")))
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号无效")
    token = create_access_token(str(admin.id), role="admin")
    return {
        "code": 0,
        "data": TokenResponse(access_token=token, admin_name=admin.username).model_dump(),
        "msg": "刷新成功"
    }
