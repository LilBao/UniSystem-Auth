# UniSystem Auth Service

> Microservice xác thực (Authentication) & phân quyền (Authorization / RBAC) độc lập cho hệ thống UniSystem.
> Sử dụng cơ sở dữ liệu PostgreSQL riêng chỉ chứa bảng `users` và thông tin xác thực cơ bản.

---

## Kiến trúc & Cấu trúc thư mục

```
Auth-Service/
├── db/migrations/
│   └── 001_initial_auth_schema.sql  # DDL PostgreSQL cho bảng users
├── src/app/
│   ├── main.py                      # FastAPI app, routers, health check
│   ├── dependencies.py              # Composition root & Bearer auth dependencies
│   ├── controllers/
│   │   └── auth_controller.py       # REST API endpoints (/api/v1/auth/*)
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
│       ├── authorization.py         # Mã hóa/giải mã JWT, bcrypt, ma trận RBAC
│       ├── config.py                # Cấu hình biến môi trường
│       ├── database.py              # AsyncSession, auto-migration & local seed
│       ├── error_codes.py           # Danh mục mã lỗi chuẩn
│       └── exceptions.py            # AppError exception
├── tests/
│   └── test_auth_service.py         # Unit & API tests cho Auth Service
├── .env.example
├── docker-compose.yml               # PostgreSQL (port 5433) + Auth API (port 8001)
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── seed_local.sql                   # Dữ liệu mẫu cho bảng users
```

---

## Quick Start

### 1. Cài đặt môi trường

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps

if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

### 2. Khởi chạy Auth Service (mặc định cổng 8001)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir src --port 8001 --reload
```

Khi `APP_ENV=local`, ứng dụng tự động khởi tạo bảng `users` và nạp sẵn 5 tài khoản mẫu (mật khẩu chung: `Password123!`):
- `admin@example.test` (`admin`)
- `instructor@example.test` (`instructor`)
- `ta@example.test` (`user`)
- `local-test@example.test` (`student`)
- `student2@example.test` (`student`)

---

## Danh sách API Endpoints (`/api/v1/auth`)

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/api/v1/auth/register` | Đăng ký tài khoản mới và nhận cặp `access_token` + `refresh_token` |
| `POST` | `/api/v1/auth/login` | Đăng nhập bằng email & password |
| `POST` | `/api/v1/auth/refresh` | Làm mới cặp JWT từ `refresh_token` |
| `POST` | `/api/v1/auth/verify` | Xác thực `access_token` và trả về thông tin user (dành cho các microservice khác) |
| `GET` | `/api/v1/auth/me` | Lấy thông tin tài khoản hiện tại và danh sách quyền |
| `POST` | `/api/v1/auth/change-password` | Đổi mật khẩu tài khoản hiện tại |
| `GET` | `/api/v1/auth/permissions/matrix` | Lấy ma trận phân quyền RBAC |
| `POST` | `/api/v1/auth/permissions/check` | Kiểm tra quyền hạn của user theo role |
| `GET` | `/api/v1/auth/users` | Danh sách người dùng (Admin) |
| `GET` | `/api/v1/auth/users/{user_id}` | Tra cứu thông tin user theo ID |
| `PATCH` | `/api/v1/auth/users/{user_id}/role` | Cập nhật `global_role` hoặc `is_active` (Admin) |
| `GET` | `/health` | Kiểm tra trạng thái hoạt động của service |

---

## Kiểm thử & Linting

```powershell
# Unit & API tests
.\.venv\Scripts\python.exe -m pytest

# Linting
.\.venv\Scripts\python.exe -m ruff check src tests

# Type checking
.\.venv\Scripts\python.exe -m mypy src
```
