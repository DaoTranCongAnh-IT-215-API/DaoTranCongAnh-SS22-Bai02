import sys
import json
import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Cấu hình UTF-8 cho Windows Console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from app.main import app

from app.database import Base, get_db
from app.core.security import SECRET_KEY, ALGORITHM

# Cấu hình test database in-memory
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
Base.metadata.create_all(bind=engine)
client = TestClient(app)
def print_separator(title=""):
    print("\n" + "=" * 80)
    if title:
        print(f" [TEST CASE] {title}")
        print("=" * 80)


def print_response(res, desc=""):
    if desc:
        print(f"--> {desc}")
    print(f"Status Code: {res.status_code}")
    try:
        print(f"Response Body: {json.dumps(res.json(), indent=2, ensure_ascii=False)}")
    except Exception:
        print(f"Response Body: {res.text}")


def main():
    print_separator("CHUẨN BỊ DỮ LIỆU: ĐĂNG KÝ TÀI KHOẢN BÁC SĨ & DƯỢC SĨ")

    # 1. Đăng ký Bác sĩ
    doc_register_payload = {
        "username": "dr_nguyen_van_a",
        "password": "DoctorSecurePass123@",
        "role": "doctor"
    }
    print(f"1. Gửi request POST /api/v1/medical/register (Bác sĩ): {doc_register_payload['username']}")
    res = client.post("/api/v1/medical/register", json=doc_register_payload)
    print_response(res, "Kết quả đăng ký Bác sĩ:")
    assert res.status_code == 201

    # 2. Đăng ký Dược sĩ
    pharm_register_payload = {
        "username": "pharm_le_thi_b",
        "password": "PharmSecurePass456@",
        "role": "pharmacist"
    }
    print(f"\n2. Gửi request POST /api/v1/medical/register (Dược sĩ): {pharm_register_payload['username']}")
    res = client.post("/api/v1/medical/register", json=pharm_register_payload)
    print_response(res, "Kết quả đăng ký Dược sĩ:")
    assert res.status_code == 201

    # TRƯỜNG HỢP 1
    print_separator("TRƯỜNG HỢP 1: BÁC SĨ ĐĂNG NHẬP, LẤY TOKEN & KÝ TẠO ĐƠN THUỐC ĐIỆN TỬ")

    # Bác sĩ đăng nhập
    doc_login_payload = {
        "username": "dr_nguyen_van_a",
        "password": "DoctorSecurePass123@"
    }
    print("1. Bác sĩ gửi request POST /api/v1/medical/login")
    login_res = client.post("/api/v1/medical/login", json=doc_login_payload)
    print_response(login_res, "Bác sĩ đăng nhập thành công, nhận JWT Token:")
    assert login_res.status_code == 200
    doctor_token = login_res.json()["access_token"]

    # Decode xem claims
    decoded_payload = jwt.decode(doctor_token, SECRET_KEY, algorithms=[ALGORITHM])
    print(f"-> JWT Claims đã giải mã: {json.dumps(decoded_payload, indent=2)}")

    # Bác sĩ gọi API tạo đơn thuốc
    prescription_data = {
        "patient_name": "Phạm Văn C (35 tuổi)",
        "diagnosis": "Viêm phế quản cấp tính",
        "medications": "Klamentin 1g (uống 1v x 2 lần/ngày, 7 ngày), Acetylcystein 200mg (uống 1 gói x 3 lần/ngày)"
    }
    print("\n2. Bác sĩ gửi request POST /api/v1/prescriptions với Bearer Token:")
    doc_headers = {"Authorization": f"Bearer {doctor_token}"}
    create_res = client.post("/api/v1/prescriptions", json=prescription_data, headers=doc_headers)
    print_response(create_res, "Tạo và ký đơn thuốc thành công:")
    assert create_res.status_code == 201
    print("==> KẾT QUẢ TRƯỜNG HỢP 1: THÀNH CÔNG (HTTP 201 Created)")

    # TRƯỜNG HỢP 2
    print_separator("TRƯỜNG HỢP 2: DƯỢC SĨ ĐĂNG NHẬP, TẠO ĐƠN THUỐC BỊ TỪ CHỐI (403), XEM ĐƠN THUỐC THÀNH CÔNG (200)")

    # Dược sĩ đăng nhập
    pharm_login_payload = {
        "username": "pharm_le_thi_b",
        "password": "PharmSecurePass456@"
    }
    print("1. Dược sĩ gửi request POST /api/v1/medical/login")
    login_res = client.post("/api/v1/medical/login", json=pharm_login_payload)
    print_response(login_res, "Dược sĩ đăng nhập thành công, nhận JWT Token:")
    assert login_res.status_code == 200
    pharm_token = login_res.json()["access_token"]

    # Dược sĩ cố gắng tạo đơn thuốc -> 403 Forbidden
    pharm_headers = {"Authorization": f"Bearer {pharm_token}"}
    print("\n2. Dược sĩ gửi request POST /api/v1/prescriptions (Hành vi không được phép):")
    pharm_create_res = client.post("/api/v1/prescriptions", json={
        "patient_name": "Nguyen Van X",
        "diagnosis": "Tự kê đơn",
        "medications": "Thuốc A"
    }, headers=pharm_headers)
    print_response(pharm_create_res, "Hệ thống từ chối quyền tạo đơn:")
    assert pharm_create_res.status_code == 403
    print("==> Dược sĩ bị chặn tạo đơn thành công: HTTP 403 Forbidden")

    # Dược sĩ xem danh sách đơn thuốc để bốc thuốc -> 200 OK
    print("\n3. Dược sĩ gửi request GET /api/v1/prescriptions/view (Xem đơn thuốc để bốc thuốc):")
    pharm_view_res = client.get("/api/v1/prescriptions/view", headers=pharm_headers)
    print_response(pharm_view_res, "Dược sĩ xem danh sách đơn thuốc thành công:")
    assert pharm_view_res.status_code == 200
    print("==> KẾT QUẢ TRƯỜNG HỢP 2: THÀNH CÔNG (Bị 403 khi tạo đơn, đạt 200 khi xem đơn)")

    # TRƯỜNG HỢP 3
    print_separator("TRƯỜNG HỢP 3: DÙNG TOKEN GIẢ MẠO / SỬA ĐỔI 1 KÝ TỰ (CHẶN BỞI 401 UNAUTHORIZED)")

    # Làm biến đổi ký tự cuối cùng của token
    last_char = doctor_token[-1]
    tampered_char = "a" if last_char != "a" else "b"
    tampered_token = doctor_token[:-1] + tampered_char
    print(f"Token gốc:        {doctor_token}")
    print(f"Token đã sửa đổi: {tampered_token}")

    tampered_headers = {"Authorization": f"Bearer {tampered_token}"}

    print("\n1. Gửi request POST /api/v1/prescriptions với Token giả mạo:")
    res_tampered_create = client.post("/api/v1/prescriptions", json=prescription_data, headers=tampered_headers)
    print_response(res_tampered_create, "Kết quả xác thực:")
    assert res_tampered_create.status_code == 401

    print("\n2. Gửi request GET /api/v1/prescriptions/view với Token giả mạo:")
    res_tampered_view = client.get("/api/v1/prescriptions/view", headers=tampered_headers)
    print_response(res_tampered_view, "Kết quả xác thực:")
    assert res_tampered_view.status_code == 401
    print("==> KẾT QUẢ TRƯỜNG HỢP 3: THÀNH CÔNG (Chữ ký bị sai lệch, hệ thống chặn lại với HTTP 401 Unauthorized)")

    print_separator("TỔNG KẾT: TẤT CẢ CÁC KỊCH BẢN KIỂM THỬ ĐỀU ĐÃ VƯỢT QUA 100%!")


if __name__ == "__main__":
    main()
