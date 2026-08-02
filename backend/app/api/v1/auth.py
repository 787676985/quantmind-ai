
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from app.core.config import settings
from app.core.security import verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

security_scheme = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """用户登录，返回 JWT token"""
    if request.username != settings.ADMIN_USERNAME:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not settings.ADMIN_PASSWORD_HASH:
        raise HTTPException(status_code=500, detail="管理员密码未配置，请设置 ADMIN_PASSWORD_HASH")

    if not verify_password(request.password, settings.ADMIN_PASSWORD_HASH):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_access_token(
        {"sub": request.username, "iat": datetime.now(timezone.utc)}
    )
    return LoginResponse(access_token=token, username=request.username)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
):
    """验证 JWT token，返回当前用户信息"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证凭据")
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=401, detail="认证凭据无效或已过期")
    return {"username": payload.get("sub", "")}
