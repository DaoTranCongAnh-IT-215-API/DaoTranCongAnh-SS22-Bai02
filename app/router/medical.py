from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user_schema import (
    MedicalLogin,
    MedicalRegister,
    MedicalResponse,
    TokenResponse,
)
from app.service import medical_service


router = APIRouter(
    prefix="/api/v1/medical",
    tags=["Medical Authentication"]
)


@router.post(
    "/register",
    response_model=MedicalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký tài khoản Nhân viên Y tế (Doctor / Pharmacist)"
)
def register(
    user: MedicalRegister,
    db: Session = Depends(get_db)
):
    return medical_service.register_user(db, user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Đăng nhập & nhận JWT Access Token (20 phút)"
)
def login(
    user: MedicalLogin,
    db: Session = Depends(get_db)
):
    return medical_service.login_user(db, user)
