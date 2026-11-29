BEGIN;

-- Mật khẩu mặc định cho toàn bộ tài khoản mẫu: Password123!
-- Gồm: 1 Admin + 5 Giảng viên (gv1..gv5, gv5 chưa có đồ án) + 20 Sinh viên (sv01..sv20)
INSERT INTO users (id, email, display_name, password_hash, global_role, is_active)
VALUES
    -- Admin
    (
        '00000000-0000-4000-8000-000000000010',
        'admin@example.test',
        'System Administrator',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'admin',
        true
    ),
    -- 5 Giảng viên (GV5 chưa có lớp/đồ án để tự tạo và test)
    (
        '00000000-0000-4000-8000-000000000101',
        'gv1@hcmut.edu.vn',
        'TS. Nguyễn Hoàng Nam',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000102',
        'gv2@hcmut.edu.vn',
        'PGS.TS. Trần Minh Khoa',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000103',
        'gv3@hcmut.edu.vn',
        'TS. Lê Thị Thu Hà',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000104',
        'gv4@hcmut.edu.vn',
        'ThS. Phạm Đức Anh',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    (
        '00000000-0000-4000-8000-000000000105',
        'gv5@hcmut.edu.vn',
        'TS. Võ Quốc Bảo',
        '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
        'instructor',
        true
    ),
    -- 20 Sinh viên (SV01..SV12 thuộc 4 đồ án của GV1..GV4, mỗi đồ án 3 SV; SV13..SV20 tự do)
    ('00000000-0000-4000-8000-000000000201', 'sv01@hcmut.edu.vn', 'Nguyễn Minh Anh', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000202', 'sv02@hcmut.edu.vn', 'Trần Quốc Huy', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000203', 'sv03@hcmut.edu.vn', 'Lê Ngọc Linh', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000204', 'sv04@hcmut.edu.vn', 'Phạm Gia Bảo', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000205', 'sv05@hcmut.edu.vn', 'Huỳnh Tấn Phát', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000206', 'sv06@hcmut.edu.vn', 'Võ Thảo Nguyên', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000207', 'sv07@hcmut.edu.vn', 'Đặng Quang Vinh', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000208', 'sv08@hcmut.edu.vn', 'Bùi Khánh Vy', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000209', 'sv09@hcmut.edu.vn', 'Đỗ Hoàng Long', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000210', 'sv10@hcmut.edu.vn', 'Ngô Thanh Tùng', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000211', 'sv11@hcmut.edu.vn', 'Dương Mỹ Duyên', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000212', 'sv12@hcmut.edu.vn', 'Lý Trung Kiên', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000213', 'sv13@hcmut.edu.vn', 'Phan Nhật Minh', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000214', 'sv14@hcmut.edu.vn', 'Trương Hải Yến', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000215', 'sv15@hcmut.edu.vn', 'Vũ Tuấn Kiệt', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000216', 'sv16@hcmut.edu.vn', 'Mai Phương Thảo', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000217', 'sv17@hcmut.edu.vn', 'Hồ Văn Thịnh', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000218', 'sv18@hcmut.edu.vn', 'Nguyễn Thị Kim Ngân', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000219', 'sv19@hcmut.edu.vn', 'Tạ Duy Khang', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true),
    ('00000000-0000-4000-8000-000000000220', 'sv20@hcmut.edu.vn', 'Cao Bảo Trâm', '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.', 'student', true)
ON CONFLICT (id) DO UPDATE
SET
    email = EXCLUDED.email,
    display_name = EXCLUDED.display_name,
    password_hash = COALESCE(users.password_hash, EXCLUDED.password_hash),
    global_role = EXCLUDED.global_role,
    is_active = true;

COMMIT;
