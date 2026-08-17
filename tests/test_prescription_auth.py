import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import jwt

from app.main import app
from app.database import Base, get_db
from app.core.security import SECRET_KEY, ALGORITHM

# Sử dụng SQLite in-memory database với StaticPool cho test suite
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()



@pytest.fixture
def client():
    return TestClient(app)
def test_register_doctor_and_pharmacist(client):
    # Đăng ký Bác sĩ
    res_doc = client.post("/api/v1/medical/register", json={
        "username": "dr_hoang",
        "password": "Password123@",
        "role": "doctor"
    })
    assert res_doc.status_code == 201
    data_doc = res_doc.json()
    assert data_doc["username"] == "dr_hoang"
    assert data_doc["role"] == "doctor"
    assert "password" not in data_doc

    # Đăng ký Dược sĩ
    res_pharm = client.post("/api/v1/medical/register", json={
        "username": "pharm_lan",
        "password": "Password456@",
        "role": "pharmacist"
    })
    assert res_pharm.status_code == 201
    data_pharm = res_pharm.json()
    assert data_pharm["username"] == "pharm_lan"
    assert data_pharm["role"] == "pharmacist"


def test_login_and_token_structure(client):
    # Đăng nhập Bác sĩ
    res = client.post("/api/v1/medical/login", json={
        "username": "dr_hoang",
        "password": "Password123@"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # Giải mã và kiểm tra claims
    token = data["access_token"]
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert payload["sub"] == "dr_hoang"
    assert payload["role"] == "doctor"
    assert "iat" in payload
    assert "exp" in payload
    # Kiểm tra thời gian hết hạn xấp xỉ 20 phút (1200 giây)
    assert 1190 <= (payload["exp"] - payload["iat"]) <= 1210


def test_login_invalid_credentials(client):
    # Sai password
    res1 = client.post("/api/v1/medical/login", json={
        "username": "dr_hoang",
        "password": "WrongPassword@"
    })
    assert res1.status_code == 401
    assert res1.json()["detail"] == "Thông tin đăng nhập không chính xác"

    # Sai username
    res2 = client.post("/api/v1/medical/login", json={
        "username": "non_existent_user",
        "password": "Password123@"
    })
    assert res2.status_code == 401
    assert res2.json()["detail"] == "Thông tin đăng nhập không chính xác"


def test_case_1_doctor_create_and_view_prescription(client):
    """
    KỊCH BẢN 1: Bác sĩ đăng nhập thành công, lấy token, gọi được API tạo đơn thuốc.
    """
    # 1. Login lấy token của Bác sĩ
    login_res = client.post("/api/v1/medical/login", json={
        "username": "dr_hoang",
        "password": "Password123@"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # 2. Bác sĩ gọi API tạo đơn thuốc
    headers = {"Authorization": f"Bearer {token}"}
    pres_res = client.post("/api/v1/prescriptions", json={
        "patient_name": "Nguyen Van A",
        "diagnosis": "Viêm phổi cấp",
        "medications": "Augmentin 1g x 14 viên, Paracetamol 500mg x 10 viên"
    }, headers=headers)

    assert pres_res.status_code == 201
    pres_data = pres_res.json()
    assert pres_data["patient_name"] == "Nguyen Van A"
    assert pres_data["doctor_username"] == "dr_hoang"
    assert pres_data["diagnosis"] == "Viêm phổi cấp"
    assert "id" in pres_data


def test_case_2_pharmacist_forbidden_create_but_can_view(client):
    """
    KỊCH BẢN 2: Dược sĩ đăng nhập thành công, lấy token:
    - Gọi API tạo đơn thuốc -> Bị từ chối (403 Forbidden).
    - Gọi API xem đơn thuốc -> Thành công (200 OK).
    """
    # 1. Login lấy token của Dược sĩ
    login_res = client.post("/api/v1/medical/login", json={
        "username": "pharm_lan",
        "password": "Password456@"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Dược sĩ cố gắng tạo đơn thuốc -> 403 Forbidden
    create_res = client.post("/api/v1/prescriptions", json={
        "patient_name": "Tran Thi B",
        "diagnosis": "Đau dạ dày",
        "medications": "Nexium 40mg x 14 viên"
    }, headers=headers)

    assert create_res.status_code == 403
    assert "Không đủ quyền hạn" in create_res.json()["detail"]

    # 3. Dược sĩ gọi API xem danh sách đơn thuốc -> 200 OK
    view_res = client.get("/api/v1/prescriptions/view", headers=headers)
    assert view_res.status_code == 200
    prescriptions = view_res.json()
    assert isinstance(prescriptions, list)
    assert len(prescriptions) >= 1
    assert prescriptions[0]["patient_name"] == "Nguyen Van A"


def test_case_3_tampered_token_rejected(client):
    """
    KỊCH BẢN 3: Dùng một token đã bị sửa đổi 1 ký tự tự do (giả mạo chữ ký)
    gọi vào hệ thống -> Bị chặn lại (401 Unauthorized).
    """
    # 1. Login lấy token hợp lệ
    login_res = client.post("/api/v1/medical/login", json={
        "username": "dr_hoang",
        "password": "Password123@"
    })
    valid_token = login_res.json()["access_token"]

    # 2. Sửa đổi 1 ký tự ở phần signature của token
    # Đổi ký tự cuối cùng
    last_char = valid_token[-1]
    replacement = "a" if last_char != "a" else "b"
    tampered_token = valid_token[:-1] + replacement

    headers = {"Authorization": f"Bearer {tampered_token}"}

    # 3. Gọi API tạo đơn thuốc bằng tampered token -> 401 Unauthorized
    res_create = client.post("/api/v1/prescriptions", json={
        "patient_name": "Gia Mao",
        "diagnosis": "Test",
        "medications": "Test"
    }, headers=headers)
    assert res_create.status_code == 401
    assert "Token không hợp lệ hoặc chữ ký sai" in res_create.json()["detail"]

    # 4. Gọi API xem đơn thuốc bằng tampered token -> 401 Unauthorized
    res_view = client.get("/api/v1/prescriptions/view", headers=headers)
    assert res_view.status_code == 401
    assert "Token không hợp lệ hoặc chữ ký sai" in res_view.json()["detail"]


def test_expired_token_rejected(client):
    """
    Kiểm tra token đã hết hạn -> 401 Unauthorized
    """
    # Tạo token đã hết hạn cách đây 5 phút
    past_time = datetime.now(timezone.utc) - timedelta(minutes=25)
    expired_time = past_time + timedelta(minutes=20)
    payload = {
        "sub": "dr_hoang",
        "role": "doctor",
        "iat": int(past_time.timestamp()),
        "exp": int(expired_time.timestamp())
    }
    expired_token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    headers = {"Authorization": f"Bearer {expired_token}"}
    res = client.get("/api/v1/prescriptions/view", headers=headers)
    assert res.status_code == 401
    assert "Token đã hết hạn" in res.json()["detail"]
