BEGIN;

-- Mật khẩu mặc định cho tất cả tài khoản mẫu: Password123!
INSERT INTO users (id, email, display_name, password_hash, global_role, is_active)
VALUES
    (
        '00000000-0000-4000-8000-000000000001',
        'local-test@example.test',
        'Nguyễn Văn A (Student Leader)',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'student',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000010',
        'admin@example.test',
        'System Administrator',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'admin',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000011',
        'instructor@example.test',
        'TS. Trần Văn Giảng Viên',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000012',
        'ta@example.test',
        'Lê Thị Trợ Giảng (TA)',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'user',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000013',
        'student2@example.test',
        'Phạm Minh B (Student Member)',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'student',
        true
    )
ON CONFLICT (id) DO UPDATE
SET
    password_hash = COALESCE(users.password_hash, EXCLUDED.password_hash),
    global_role = EXCLUDED.global_role,
    is_active = true;

COMMIT;
