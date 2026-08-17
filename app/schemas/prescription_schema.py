from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PrescriptionCreate(BaseModel):
    patient_name: str
    diagnosis: str
    medications: str


class PrescriptionResponse(BaseModel):
    id: int
    patient_name: str
    diagnosis: str
    medications: str
    doctor_username: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

