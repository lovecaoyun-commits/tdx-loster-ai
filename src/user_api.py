"""
用户管理 API
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

from .database import get_db
from .models import User
from .auth import (
    verify_password, get_password_hash,
    generate_api_key, create_access_token, decode_access_token,
    generate_qq_token
)

router = APIRouter(prefix="/api/user", tags=["用户管理"])
security = HTTPBearer()


# ==================== Pydantic 模型 ====================

class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=32, description="用户名")
    password: str = Field(..., min_length=6, description="密码")
    qq_id: Optional[str] = Field(None, description="QQ 号 (可选)")


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class TokenResponse(BaseModel):
    """Token 响应"""
    access_token: str
    token_type: str = "bearer"
    user_info: dict


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    qq_id: Optional[str]
    role: str
    api_key: str
    quota: dict
    usage: dict
    created_at: datetime

    class Config:
        from_attributes = True


class QQLoginRequest(BaseModel):
    """QQ 快捷登录请求"""
    qq_id: str = Field(..., description="QQ 号")
    verify_code: Optional[str] = Field(None, description="验证码 (首次登录需要)")


# ==================== 依赖项 ====================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """获取当前用户"""
    token = credentials.credentials
    payload = decode_access_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )

    return user


# ==================== API 接口 ====================

@router.post("/register", response_model=TokenResponse, summary="用户注册")
async def register(request: UserRegister, db: Session = Depends(get_db)):
    """
    注册新用户
    - 用户名必须唯一
    - 密码自动加密存储
    - 自动生成 API Key
    """
    # 检查用户名是否存在
    if db.query(User).filter(User.username == request.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 检查 QQ 号是否存在
    if request.qq_id and db.query(User).filter(User.qq_id == request.qq_id).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="QQ 号已绑定其他账户"
        )

    # 创建用户
    user = User(
        username=request.username,
        hashed_password=get_password_hash(request.password),
        qq_id=request.qq_id,
        api_key=generate_api_key()
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 生成 Token
    token = create_access_token(data={"sub": str(user.id), "username": user.username})

    return TokenResponse(
        access_token=token,
        user_info={
            "id": user.id,
            "username": user.username,
            "role": user.role
        }
    )


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(request: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录
    - 验证用户名和密码
    - 返回 JWT Token
    """
    user = db.query(User).filter(User.username == request.username).first()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账户已被禁用"
        )

    # 更新最后登录时间
    user.last_login_at = datetime.now()
    db.commit()

    # 生成 Token
    token = create_access_token(data={"sub": str(user.id), "username": user.username})

    return TokenResponse(
        access_token=token,
        user_info={
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "last_login": user.last_login_at.isoformat()
        }
    )


@router.post("/qq/login", response_model=TokenResponse, summary="QQ 快捷登录")
async def qq_login(request: QQLoginRequest, db: Session = Depends(get_db)):
    """
    QQ 快捷登录
    - 首次登录自动创建账户
    - 后续登录直接返回 Token
    """
    user = db.query(User).filter(User.qq_id == request.qq_id).first()

    if not user:
        # 首次登录，创建账户
        username = f"qq_{request.qq_id}"
        user = User(
            username=username,
            qq_id=request.qq_id,
            hashed_password=secrets.token_urlsafe(16),
            api_key=generate_api_key(),
            is_verified=bool(request.verify_code)
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账户已被禁用"
        )

    # 更新最后登录时间
    user.last_login_at = datetime.now()
    db.commit()

    # 生成 Token
    token = generate_qq_token(request.qq_id)

    return TokenResponse(
        access_token=token,
        user_info={
            "id": user.id,
            "username": user.username,
            "qq_id": user.qq_id,
            "role": user.role
        }
    )


@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """获取当前登录用户的详细信息"""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        qq_id=current_user.qq_id,
        role=current_user.role,
        api_key=current_user.api_key,
        quota={
            "daily_calls": current_user.quota_daily_calls,
            "daily_backtests": current_user.quota_daily_backtests
        },
        usage={
            "used_calls_today": current_user.used_calls_today,
            "used_backtests_today": current_user.used_backtests_today
        },
        created_at=current_user.created_at
    )


@router.get("/list", response_model=List[UserResponse], summary="用户列表 (仅管理员)")
async def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户列表 (仅管理员可用)"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )

    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.post("/api-key/reset", summary="重置 API Key")
async def reset_api_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """重置当前用户的 API Key"""
    from .auth import generate_api_key

    current_user.api_key = generate_api_key()
    db.commit()

    return {"api_key": current_user.api_key, "message": "API Key 已重置"}


@router.get("/quota", summary="获取配额使用情况")
async def get_quota(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户的配额使用情况"""
    return {
        "quota": {
            "daily_calls": current_user.quota_daily_calls,
            "daily_backtests": current_user.quota_daily_backtests
        },
        "used": {
            "calls_today": current_user.used_calls_today,
            "backtests_today": current_user.used_backtests_today
        },
        "remaining": {
            "calls": current_user.quota_daily_calls - current_user.used_calls_today,
            "backtests": current_user.quota_daily_backtests - current_user.used_backtests_today
        }
    }
