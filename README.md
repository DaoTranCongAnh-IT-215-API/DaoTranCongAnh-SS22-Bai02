# MedCare E-Prescription System (Hệ Thống Xác Thực Bác Sĩ & Cấp Quyền Ký Đơn Thuốc Điện Tử)

Dự án tái cấu trúc hệ thống xác thực cho Bệnh viện Đa khoa MedCare sử dụng **FastAPI**, cơ chế xác thực phi trạng thái **Stateless JWT (HS256)** và băm mật khẩu chuẩn bảo mật y tế với **bcrypt**.

---

## 1. Cấu trúc Thư mục Dự án

```text
Bai02/
├── .env.example                     # Mẫu biến môi trường
├── .env                             # Biến môi trường hệ thống
├── requirements.txt                 # Danh sách thư viện phụ thuộc
├── README.md                        # Hướng dẫn dự án
├── TEST_CASES.md                    # Tài liệu báo cáo kết quả kiểm thử
├── run_test_scenarios.py            # Kịch bản kiểm thử trực quan từng case
├── tests/
│   └── test_prescription_auth.py   # Test suite tự động bằng Pytest
└── app/
    ├── __init__.py
    ├── main.py                      # Khởi chạy ứng dụng FastAPI & lifespan
    ├── database.py                  # Cấu hình SQLAlchemy database engine & Session
    ├── core/
    │   ├── __init__.py
    │   └── security.py              # Module độc lập: bcrypt băm/kiểm tra & JWT encode/decode/deps
    ├── models/
    │   ├── __init__.py
    │   ├── user_model.py            # SQLAlchemy Model: MedicalUser
    │   └── prescription_model.py    # SQLAlchemy Model: Prescription
    ├── schemas/
    │   ├── __init__.py
    │   ├── user_schema.py           # Pydantic Schemas: Register, Login, Response, Token
    │   └── prescription_schema.py   # Pydantic Schemas: Prescription Create & Response
    ├── router/
    │   ├── __init__.py
    │   ├── medical.py               # Router API: /api/v1/medical/register, /login
    │   └── prescription.py          # Router API: /api/v1/prescriptions (Ký đơn & Xem đơn)
    └── service/
        ├── __init__.py
        ├── medical_service.py       # Logic nghiệp vụ đăng ký/đăng nhập
        └── prescription_service.py  # Logic nghiệp vụ tạo đơn & truy vấn đơn thuốc
```

---

## 2. Hướng dẫn Cài đặt & Chạy ứng dụng

### 2.1. Cài đặt môi trường

```bash
# Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```

### 2.2. Thiết lập cấu hình (.env)

Sao chép `.env.example` thành `.env`:

```env
MEDCARE_SECRET_KEY=medcare_super_secret_jwt_key_2026_hospital_secure
DATABASE_URL=sqlite:///./medcare.db
```

### 2.3. Khởi chạy Server

```bash
uvicorn app.main:app --reload --port 8000
```

Truy cập tài liệu Swagger UI tại: `http://127.0.0.1:8000/docs`

---

## 3. Danh sách Endpoints API

| Phương thức | Endpoint                     | Yêu cầu Quyền hạn      | Mô tả                                                              |
| :---------- | :--------------------------- | :--------------------- | :----------------------------------------------------------------- |
| `POST`      | `/api/v1/medical/register`   | Công khai              | Đăng ký tài khoản (`doctor` / `pharmacist`), mật khẩu băm `bcrypt` |
| `POST`      | `/api/v1/medical/login`      | Công khai              | Đăng nhập, xác thực `bcrypt.checkpw()`, cấp JWT hạn 20 phút        |
| `POST`      | `/api/v1/prescriptions`      | `doctor`               | Ký và tạo đơn thuốc điện tử (Chỉ Bác sĩ)                           |
| `GET`       | `/api/v1/prescriptions/view` | `doctor`, `pharmacist` | Xem danh sách đơn thuốc để bốc thuốc                               |

---

## 4. Chạy Kiểm Thử (Testing)

```bash
# Chạy toàn bộ Unit Tests với Pytest
python -m pytest -v tests/test_prescription_auth.py

# Chạy kịch bản trực quan in chi tiết Request / Response từng trường hợp
python run_test_scenarios.py
```
