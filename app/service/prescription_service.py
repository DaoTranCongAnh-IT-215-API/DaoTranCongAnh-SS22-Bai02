from typing import List
from sqlalchemy.orm import Session

from app.models.prescription_model import Prescription
from app.schemas.prescription_schema import PrescriptionCreate


def create_prescription(
    db: Session,
    prescription_in: PrescriptionCreate,
    doctor_username: str
) -> Prescription:
    """
    Ký và tạo mới đơn thuốc điện tử bởi Bác sĩ.
    """
    prescription = Prescription(
        patient_name=prescription_in.patient_name,
        diagnosis=prescription_in.diagnosis,
        medications=prescription_in.medications,
        doctor_username=doctor_username
    )

    db.add(prescription)
    db.commit()
    db.refresh(prescription)

    return prescription


def get_all_prescriptions(db: Session) -> List[Prescription]:
    """
    Lấy danh sách các đơn thuốc để Dược sĩ hoặc Bác sĩ xem và bốc thuốc.
    """
    return db.query(Prescription).order_by(Prescription.created_at.desc()).all()
