---
name: spec-to-test
description: Viết và chạy test JUnit 5 từ file spec, rồi xuất báo cáo test, bug và câu hỏi mở. Dùng khi người dùng muốn sinh test, kiểm tra code có đúng spec không hoặc bổ sung test cho một spec. Không dùng để viết code tính năng, sửa bug hay giải thích JUnit.
---

# Viết test từ spec

Mục tiêu: mọi yêu cầu đều có test hoặc câu hỏi mở, và **mọi test đỏ đều có lời giải thích**. Không phải là làm cho xanh hết.

Chép checklist này ra và tích dần:

- [ ] 1. Đọc file spec, đánh mã từng yêu cầu theo thứ tự: R1, R2, …
- [ ] 2. Yêu cầu thiếu thông tin: ghi vào "Câu hỏi mở", không tự đoán và không viết test. Vẫn làm tiếp các yêu cầu khác.
- [ ] 3. Tìm file test của class liên quan.
  - Đã có: chạy bước 4 ngay để biết trạng thái ban đầu, chưa sửa gì. Sau đó bổ sung test cho yêu cầu còn thiếu.
  - Chưa có: viết mới.
  - Dùng JUnit 5, mỗi yêu cầu ít nhất một test, tên test bắt đầu bằng mã, ví dụ `r1_giamTheoPhanTram`. Spec nêu ngưỡng thì có test đúng tại ngưỡng.
- [ ] 4. Chạy một vòng: `bash .claude/skills/spec-to-test/scripts/run-tests.sh <TênClassTest>`. Với mỗi test đỏ, so lại với spec:
  - **Test sai so với spec:** sửa test.
  - **Code sai so với spec:** giữ nguyên test đỏ, ghi vào "Bug tìm thấy". Không sửa code trong `src/main`, không sửa test cho xanh.
- [ ] 5. Vừa sửa hoặc thêm test thì lặp lại bước 4. Script cho tối đa 3 vòng. Hết 3 vòng thì ghi phần chưa xong vào báo cáo.
- [ ] 6. Xuất `docs/test-report/<tên-spec>.md` theo đúng mẫu [report-template.md](assets/report-template.md).
