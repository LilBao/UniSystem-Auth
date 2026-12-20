# UniSystem Auth Service

> Microservice xác thực (Authentication) & phân quyền (Authorization / RBAC) độc lập cho hệ thống **UniSystem** (Đồ án Chuyên ngành CO4029).
> Sử dụng cơ sở dữ liệu PostgreSQL riêng (`dacn_auth`, cổng `5433`) chỉ lưu bảng `users` và mật khẩu băm `bcrypt`.

---

## Kiến trúc & Cấu trúc thư mục

```text
UniSystem-Auth/
├── db/migrations/
│   └── 001_initial_auth_schema.sql  # DDL PostgreSQL cho bảng users
├── src/app/
│   ├── main.py                      # FastAPI app, routers, health check
│   ├── dependencies.py              # Composition root & Bearer auth dependencies
│   ├── controllers/
│   │   └── auth_controller.py       # 11 REST API endpoints (/api/v1/auth/*)
│   ├── services/
│   │   └── auth_service.py          # Business logic đăng ký, đăng nhập, JWT, RBAC
│   ├── repositories/
│   │   └── auth_repository.py       # Truy vấn ORM trên bảng users
│   ├── models/
│   │   ├── base.py                  # SQLAlchemy DeclarativeBase
│   │   └── user_model.py            # ORM model bảng users
│   ├── schemas/
│   │   └── auth_schema.py           # Pydantic DTO cho request/response
│   └── core/
│       ├── authorization.py         # JWT HS256, bcrypt, ma trận 23 quyền RBAC
│       ├── config.py                # Cấu hình biến môi trường
│       ├── database.py              # AsyncSession, auto-migration & local seed
│       ├── error_codes.py           # Danh mục mã lỗi chuẩn
│       └── exceptions.py            # AppError exception
├── tests/
│   └── test_auth_service.py         # 6 unit & API tests cho Auth Service
├── .env.example
├── docker-compose.yml               # postgres-auth (5433) + auth-api (8001)
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── seed_local.sql                   # 26 tài khoản mẫu đồng bộ UUID với UniSystem-BE
```

---

## Quick Start

### 1. Khởi động PostgreSQL cho Auth (cổng `5433`)

```powershell
docker compose up -d postgres-auth
```

*(Tùy chọn nạp đủ 26 tài khoản mẫu đồng bộ với `UniSystem-BE`:)*

```powershell
Get-Content .\seed_local.sql -Encoding UTF8 | docker compose exec -T postgres-auth psql -U dacn -d dacn_auth
```

### 2. Cài đặt môi trường sạch (Python 3.12+)

**Cách 1 — Dùng `uv` (khuyên dùng để tái lập môi trường sạch từ `pyproject.toml`):**

```powershell
uv run --extra dev pytest -q
```

**Cách 2 — Dùng `python -m venv` + `pip`:**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

### 3. Khởi chạy Auth Service (cổng `8001`)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir src --port 8001
```

Kiểm tra: `http://localhost:8001/health` (Swagger UI: `http://localhost:8001/docs`).

Khi `APP_ENV=local`, ứng dụng tự động khởi tạo bảng `users` và có thể dùng các tài khoản mẫu trong `seed_local.sql` (mật khẩu chung `Password123!`):
- Admin: `admin@example.test`
- Giảng viên: `gv1@hcmut.edu.vn` .. `gv5@hcmut.edu.vn`
- Sinh viên: `sv01@hcmut.edu.vn` .. `sv20@hcmut.edu.vn`

---

## Danh sách API Endpoints (`/api/v1/auth`)

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/api/v1/auth/register` | Đăng ký tài khoản mới và nhận cặp `access_token` + `refresh_token` |
| `POST` | `/api/v1/auth/login` | Đăng nhập bằng email & password |
| `POST` | `/api/v1/auth/refresh` | Làm mới cặp JWT từ `refresh_token` |
| `POST` | `/api/v1/auth/verify` | Xác thực `access_token` và trả về thông tin user (cho các microservice khác) |
| `GET` | `/api/v1/auth/me` | Lấy thông tin tài khoản hiện tại và danh sách quyền |
| `POST` | `/api/v1/auth/change-password` | Đổi mật khẩu tài khoản hiện tại |
| `GET` | `/api/v1/auth/permissions/matrix` | Lấy ma trận 23 quyền RBAC theo vai trò |
| `POST` | `/api/v1/auth/permissions/check` | Kiểm tra quyền hạn của user theo role |
| `GET` | `/api/v1/auth/users` | Danh sách người dùng (Admin) |
| `GET` | `/api/v1/auth/users/{user_id}` | Tra cứu thông tin user theo ID |
| `PATCH` | `/api/v1/auth/users/{user_id}/role` | Cập nhật `global_role` hoặc `is_active` (Admin) |
| `GET` | `/health` | Kiểm tra trạng thái hoạt động của service |

---

## Kiểm thử & Linting

```powershell
# Chạy 6/6 unit & API tests trên môi trường sạch bằng uv
uv run --extra dev pytest -q

# Hoặc chạy trong .venv cục bộ
.\.venv\Scripts\python.exe -m pytest -v

# Linting & Type checking
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy src
```
