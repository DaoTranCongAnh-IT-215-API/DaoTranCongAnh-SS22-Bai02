from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user_model import MedicalUser
from app.schemas.user_schema import MedicalLogin, MedicalRegister


def register_user(
    db: Session,
    user: MedicalRegister
) -> MedicalUser:
    """
    Đăng ký tài khoản nhân viên y tế mới với mật khẩu được băm bằng bcrypt.
    """
    existing_user = db.query(MedicalUser).filter(
        MedicalUser.username == user.username
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tên đăng nhập đã tồn tại trong hệ thống"
        )

    hashed_password = hash_password(user.password)

    new_user = MedicalUser(
        username=user.username,
        password_hash=hashed_password,
        role=user.role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


def login_user(
    db: Session,
    user: MedicalLogin
) -> dict:
    """
    Xác thực đăng nhập nhân viên y tế bằng bcrypt.checkpw().
    Nếu sai thông tin, trả về lỗi 401 chung chung để bảo mật.
    """
    existing_user = db.query(MedicalUser).filter(
        MedicalUser.username == user.username
    ).first()

    # Không tiết lộ username có tồn tại hay không
    if not existing_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thông tin đăng nhập không chính xác",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not verify_password(
        user.password,
        existing_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thông tin đăng nhập không chính xác",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(
        username=existing_user.username,
        role=existing_user.role
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
