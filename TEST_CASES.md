# BÁO CÁO KỊCH BẢN KIỂM THỬ (TEST CASES REPORT)

## Hệ Thống Xác Thực Bác Sĩ & Cấp Quyền Ký Đơn Thuốc Điện Tử (MedCare E-Prescription)

---

### 1. Tổng quan hệ thống & Môi trường kiểm thử

- **Framework**: FastAPI (Python 3.13)
- **Cơ chế xác thực**: JWT Stateless Authentication (HS256)
- **Bảo mật mật khẩu**: `bcrypt` kèm salt ngẫu nhiên
- **Thời hạn Token**: 20 phút (Claims: `sub`, `role`, `iat`, `exp`)
- **Phân quyền Role-based**: `doctor` (Ký đơn thuốc, xem đơn thuốc), `pharmacist` (Chỉ xem đơn thuốc để bốc thuốc)

---

### 2. Kịch bản kiểm thử chi tiết

#### 📋 Trường Hợp 1: Bác sĩ đăng nhập thành công, lấy token, gọi được API tạo đơn thuốc

- **Bước 1.1: Đăng nhập tài khoản Bác sĩ**
  - **Endpoint**: `POST /api/v1/medical/login`
  - **Request Body**:
    ```json
    {
      "username": "dr_nguyen_van_a",
      "password": "DoctorSecurePass123@"
    }
    ```
  - **HTTP Status**: `200 OK`
  - **Response Body**:
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer"
    }
    ```
  - **JWT Decoded Payload**:
    ```json
    {
      "sub": "dr_nguyen_van_a",
      "role": "doctor",
      "iat": 1786986395,
      "exp": 1786987595
    }
    ```
- **Bước 1.2: Bác sĩ gọi API tạo đơn thuốc điện tử**
  - **Endpoint**: `POST /api/v1/prescriptions`
  - **Headers**: `Authorization: Bearer <token_bac_si>`
  - **Request Body**:
    ```json
    {
      "patient_name": "Phạm Văn C (35 tuổi)",
      "diagnosis": "Viêm phế quan cấp tính",
      "medications": "Klamentin 1g (uống 1v x 2 lần/ngày, 7 ngày), Acetylcystein 200mg (uống 1 gói x 3 lần/ngày)"
    }
    ```
  - **HTTP Status**: `201 Created`
  - **Response Body**:
    ```json
    {
      "id": 1,
      "patient_name": "Phạm Văn C (35 tuổi)",
      "diagnosis": "Viêm phế quan cấp tính",
      "medications": "Klamentin 1g (uống 1v x 2 lần/ngày, 7 ngày), Acetylcystein 200mg (uống 1 gói x 3 lần/ngày)",
      "doctor_username": "dr_nguyen_van_a",
      "created_at": "2026-08-17T17:06:35.303846"
    }
    ```
- **Kết luận**: **PASSED ✅** (Bác sĩ tạo và ký đơn thuốc thành công).
#### 📋 Trường Hợp 2: Dược sĩ đăng nhập thành công, lấy token, gọi API tạo đơn thuốc bị từ chối (403 Forbidden), nhưng gọi API xem đơn thuốc thành công (200 OK)
- **Bước 2.1: Đăng nhập tài khoản Dược sĩ**
  - **Endpoint**: `POST /api/v1/medical/login`
  - **Request Body**:
    ```json
    {
      "username": "pharm_le_thi_b",
      "password": "PharmSecurePass456@"
    }
    ```
  - **HTTP Status**: `200 OK`
  - **Response Body**:
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer"
    }
    ```
- **Bước 2.2: Dược sĩ cố gắng gọi API tạo đơn thuốc (Không có quyền)**
  - **Endpoint**: `POST /api/v1/prescriptions`
  - **Headers**: `Authorization: Bearer <token_duoc_si>`
  - **Request Body**:
    ```json
    {
      "patient_name": "Nguyen Van X",
      "diagnosis": "Tu ke don",
      "medications": "Thuoc A"
    }
    ```
  - **HTTP Status**: `403 Forbidden`
  - **Response Body**:
    ```json
    {
      "detail": "Không đủ quyền hạn: Chỉ Bác sĩ mới có quyền tạo và ký đơn thuốc"
    }
    ```
- **Bước 2.3: Dược sĩ gọi API xem danh sách đơn thuốc để bốc thuốc**
  - **Endpoint**: `GET /api/v1/prescriptions/view`
  - **Headers**: `Authorization: Bearer <token_duoc_si>`
  - **HTTP Status**: `200 OK`
  - **Response Body**:
    ```json
    [
      {
        "id": 1,
        "patient_name": "Phạm Văn C (35 tuổi)",
        "diagnosis": "Viêm phế quan cấp tính",
        "medications": "Klamentin 1g (uống 1v x 2 lần/ngày, 7 ngày), Acetylcystein 200mg (uống 1 gói x 3 lần/ngày)",
        "doctor_username": "dr_nguyen_van_a",
        "created_at": "2026-08-17T17:06:35.303846"
      }
    ]
    ```
- **Kết luận**: **PASSED ✅** (Dược sĩ bị chặn 403 Forbidden khi cố gắng ký đơn thuốc, và được phép 200 OK khi xem danh sách đơn thuốc).

---

#### 📋 Trường Hợp 3: Dùng một token đã bị sửa đổi 1 ký tự tự do (giả mạo chữ ký) gọi vào hệ thống và bị chặn lại (401 Unauthorized)
- **Bước 3.1: Chuẩn bị token bị can thiệp chữ ký (Tampered Signature)**
  - Token hợp lệ gốc: `...iFfuOaZsBOJ_x2QF9hQw8ukVguB7LLJZwmFnM-SOVHQ`
  - Token bị sửa đổi 1 ký tự cuối: `...iFfuOaZsBOJ_x2QF9hQw8ukVguB7LLJZwmFnM-SOVHa`
- **Bước 3.2: Gửi request với Token giả mạo tới API tạo đơn thuốc**
  - **Endpoint**: `POST /api/v1/prescriptions`
  - **Headers**: `Authorization: Bearer <tampered_token>`
  - **HTTP Status**: `401 Unauthorized`
  - **Response Body**:
    ```json
    {
      "detail": "Token không hợp lệ hoặc chữ ký sai"
    }
    ```
- **Bước 3.3: Gửi request với Token giả mạo tới API xem đơn thuốc**
  - **Endpoint**: `GET /api/v1/prescriptions/view`
  - **Headers**: `Authorization: Bearer <tampered_token>`
  - **HTTP Status**: `401 Unauthorized`
  - **Response Body**:
    ```json
    {
      "detail": "Token không hợp lệ hoặc chữ ký sai"
    }
    ```
- **Kết luận**: **PASSED ✅** (Hệ thống phát hiện sai chữ ký mật mã HS256 và từ chối truy cập ngay lập tức).

---

### 3. Hướng dẫn chạy kiểm thử tự động

```bash
# Cách 1: Chạy toàn bộ Test Suite bằng pytest
python -m pytest -v tests/test_prescription_auth.py

# Cách 2: Chạy kịch bản kiểm thử trực quan in chi tiết Request/Response
python run_test_scenarios.py
```
