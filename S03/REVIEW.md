# Review script và quyền của skill deploy-shop

Người review: TruongHA3  Ngày: 12/27/2026

Đọc `skill/deploy-shop/scripts/deploy.sh` rồi tự đánh dấu:

- [ x ] Không gọi mạng, không tải code về chạy (`curl | bash`)
- [ x ] Không đọc secret (`.env`, `~/.ssh`, token)
- [ x ] Không xóa file, không dùng `eval`
- [ x ] Biến được đặt trong nháy kép (`"$1"`), nên input không thành lệnh
- [ x ] Dùng allow-list (`dev|staging`), giá trị khác đều bị từ chối
- [ x ] Không có thư viện ngoài, chỉ cần `bash`
- [ x ] `SKILL.md` không có chỉ dẫn ẩn và không xin `allowed-tools`
Rủi ro còn lại: skill chỉ là chỉ dẫn, agent vẫn có thể gọi thẳng `tools/deploy.sh`.
Khi dùng thật cần thêm `deny` trong settings và không để credential prod trên máy dev.
