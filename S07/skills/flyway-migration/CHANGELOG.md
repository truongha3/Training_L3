# Changelog: flyway-migration

Owner: truongha3. Phiên bản theo semver: Major khi người dùng phải đổi theo, Minor khi đổi cách kích hoạt hoặc thêm khả năng, Patch khi hành vi không đổi.

## 1.1.0 - 2026-12-28

- Đổi: description thay "dòng" bằng "bảng".
- Vì sao: "dòng" là dữ liệu, làm câu xoá dữ liệu bị gọi nhầm skill.
- Kết quả: precision 5/7 lên 5/6, recall giữ 5/5 ([evals/1.1.0.md](evals/1.1.0.md)).
- Ngừng dùng 1.0.0 từ hôm nay. Cần làm: git pull. Bản mới gây lỗi thì báo owner để revert.
- Sửa 2026-12-29: description trong SKILL.md ghi lại đúng từng chữ bản v3 đã đo ở S04 (trước đó đảo thứ tự "cột, bảng").

## 1.0.0 - 2026-12-27

- Bản đầu tiên: viết file migration Flyway khi cần đổi cấu trúc database.
- Kết quả: precision 5/7, recall 5/5 ([evals/1.0.0.md](evals/1.0.0.md)).
