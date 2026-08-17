from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base


class Prescription(Base):
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    patient_name = Column(String(150), nullable=False)
    diagnosis = Column(String(255), nullable=False)
    medications = Column(Text, nullable=False)
    doctor_username = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
