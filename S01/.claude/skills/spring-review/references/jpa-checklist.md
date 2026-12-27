# Checklist JPA và transaction

1. **Transaction:** method ghi từ hai lần trở lên có `@Transactional` không? Thiếu thì lỗi giữa chừng để lại dữ liệu ghi dở.
2. **Self-invocation:** có gọi method `@Transactional` từ chính class đó không? Gọi như vậy không đi qua proxy nên transaction không chạy.
3. **Rollback:** có ném checked exception mà thiếu `rollbackFor` không? Mặc định Spring chỉ rollback với RuntimeException và Error.
4. **N+1:** có truy cập quan hệ lazy trong vòng lặp không? Cân nhắc `JOIN FETCH` hoặc `@EntityGraph`.
5. **Query:** có nối chuỗi từ input vào JPQL/SQL không? Phải dùng tham số.
6. **Cập nhật đồng thời:** có đọc số lượng, tính rồi ghi lại không? Cân nhắc `@Version` hoặc câu UPDATE có điều kiện.
7. **Entity:** có trả thẳng entity ra API không? Dùng DTO.
