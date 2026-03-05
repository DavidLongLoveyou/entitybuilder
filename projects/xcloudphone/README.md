# 📘 Xcloudphone — Entity Builder Project

## Hướng dẫn nhanh

### 1. Edit `config.json`

| Field | Ý nghĩa | Ví dụ |
|-------|---------|-------|
| `brand_name` | ✅ Tên thương hiệu | `"PropMason"` |
| `niche` | ✅ Ngách kinh doanh (dùng từ khóa SEO) | `"prop trading, forex"` |
| `money_site` | ✅ Website chính | `"https://propmason.com"` |
| `gmail.address` | ✅ Gmail để đăng ký trên các site | `"abc@gmail.com"` |
| `gmail.password` | ✅ Mật khẩu đăng nhập Gmail | `"your-password"` |
| `tagline` | Slogan ngắn (tùy chọn) | `"So sánh prop firm tốt nhất"` |
| `nap.name` | Tên hiển thị trên profile | `"PropMason"` |
| `nap.address` | Địa chỉ (tùy chọn) | `"TP.HCM, Vietnam"` |
| `nap.phone` | SĐT (tùy chọn) | `"+84 xxx"` |
| `nap.email` | Email liên hệ (tùy chọn) | `"contact@propmason.com"` |

### 2. `bio_mode` — Chế độ tạo Bio

| Giá trị | Ý nghĩa |
|---------|---------|
| `"ai"` | 🤖 AI tự tạo bio + keywords theo chuẩn SEO → bạn review → confirm |
| `"manual"` | ✍️ Tự nhập bio bằng tay (tạo `generated.json` thủ công) |

### 3. Edit `sites.txt`

- 1 dòng = 1 website (chỉ cần domain, ví dụ: `quora.com`)
- Thêm `#` ở đầu dòng = tắt website đó
- Bỏ `#` = bật lại

### 4. Chạy tool

```
/entity-builder
```
Hoặc: `python run.py xcloudphone`

### Lệnh hữu ích

| Lệnh | Mô tả |
|-------|-------|
| `python run.py xcloudphone` | Chạy tool |
| `python run.py xcloudphone --status` | Xem trạng thái |
| `python run.py xcloudphone --dry-run` | Chạy thử, không mở trình duyệt |
| `python run.py xcloudphone --site quora.com` | Chạy 1 site cụ thể |
