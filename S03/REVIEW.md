# Review script và quyền của skill deploy-shop

Người review: ____  Ngày: ____

Đọc `skill/deploy-shop/scripts/deploy.sh` rồi tự đánh dấu:

- [ ] Không gọi mạng, không tải code về chạy (`curl | bash`)
- [ ] Không đọc secret (`.env`, `~/.ssh`, token)
- [ ] Không xóa file, không dùng `eval`
- [ ] Biến được đặt trong nháy kép (`"$1"`), nên input không thành lệnh
- [ ] Dùng allow-list (`dev|staging`), giá trị khác đều bị từ chối
- [ ] Không có thư viện ngoài, chỉ cần `bash`
- [ ] `SKILL.md` không có chỉ dẫn ẩn và không xin `allowed-tools`

Rủi ro còn lại: skill chỉ là chỉ dẫn, agent vẫn có thể gọi thẳng `tools/deploy.sh`.
Khi dùng thật cần thêm `deny` trong settings và không để credential prod trên máy dev.
