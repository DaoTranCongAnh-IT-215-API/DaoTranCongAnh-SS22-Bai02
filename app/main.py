from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import Base, engine
import app.models.user_model
import app.models.prescription_model
from app.router.medical import router as medical_router
from app.router.prescription import router as prescription_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Khởi tạo bảng cơ sở dữ liệu nếu chưa tồn tại
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="MedCare E-Prescription API",
    description="Hệ thống xác thực Bác sĩ & Dược sĩ, Cấp quyền ký đơn thuốc điện tử",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(medical_router)
app.include_router(prescription_router)


@app.get("/", tags=["Health Check"])
def root():
    return {
        "system": "MedCare E-Prescription System",
        "status": "online",
        "version": "1.0.0"
    }
