import os
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

import bcrypt
import jwt
from fastapi import HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

SECRET_KEY = os.getenv("MEDCARE_SECRET_KEY", "medcare_super_secret_jwt_key_2026_hospital_secure")

ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 20

security_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    """
    Băm mật khẩu sử dụng bcrypt kèm salt ngẫu nhiên.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Xác thực mật khẩu sử dụng bcrypt.checkpw().
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(username: str, role: str) -> str:
    """
    Sinh JWT access token với HS256, sub, role, iat, exp (20 phút) được ký bởi MEDCARE_SECRET_KEY.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Giải mã và kiểm tra JWT token. Bắt các lỗi hết hạn hoặc sai chữ ký / không hợp lệ.
    """
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc chữ ký sai",
            headers={"WWW-Authenticate": "Bearer"}
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme)
) -> Dict[str, Any]:
    """
    Dependency lấy thông tin nhân viên y tế hiện tại từ Bearer token trong Header.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    username = payload.get("sub")
    role = payload.get("role")

    if not username or not role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token thiếu thông tin định danh hợp lệ",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return {
        "username": username,
        "role": role,
        "payload": payload
    }


def require_role(allowed_roles: List[str]):
    """
    Factory dependency kiểm tra quyền hạn (Role-based access control).
    """
    def role_checker(
        current_user: Dict[str, Any] = Security(get_current_user)
    ) -> Dict[str, Any]:
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Không đủ quyền hạn: Tài khoản không được phép thực hiện thao tác này"
            )
        return current_user

    return role_checker
