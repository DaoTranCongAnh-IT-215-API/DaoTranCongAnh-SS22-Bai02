from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.schemas.prescription_schema import (
    PrescriptionCreate,
    PrescriptionResponse,
)
from app.service import prescription_service


router = APIRouter(
    prefix="/api/v1/prescriptions",
    tags=["Prescriptions"]
)


@router.post(
    "",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo và ký đơn thuốc điện tử (Chỉ Bác sĩ - Doctor)"
)
def create_prescription(
    prescription_in: PrescriptionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Ký đơn thuốc điện tử.
    - Yêu cầu JWT token từ Header.
    - Chỉ tài khoản role 'doctor' được phép thực hiện.
    - Nếu role 'pharmacist' hoặc role khác -> Trả về lỗi 403 Forbidden.
    """
    user_role = current_user.get("role")
    if user_role != "doctor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không đủ quyền hạn: Chỉ Bác sĩ mới có quyền tạo và ký đơn thuốc"
        )

    doctor_username = current_user.get("username")
    return prescription_service.create_prescription(
        db=db,
        prescription_in=prescription_in,
        doctor_username=doctor_username
    )


@router.get(
    "/view",
    response_model=List[PrescriptionResponse],
    status_code=status.HTTP_200_OK,
    summary="Xem danh sách đơn thuốc để bốc thuốc (Doctor & Pharmacist)"
)
def view_prescriptions(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Xem đơn thuốc để bốc thuốc.
    - Yêu cầu JWT token từ Header.
    - Cho phép cả 'doctor' và 'pharmacist' truy cập.
    """
    user_role = current_user.get("role")
    if user_role not in ["doctor", "pharmacist"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không đủ quyền hạn truy cập danh sách đơn thuốc"
        )

    return prescription_service.get_all_prescriptions(db=db)
