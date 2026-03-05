# 🏗️ Cài đặt Môi Trường (Cho Máy Mới)

### A. Cài Python
- Lên [python.org](https://python.org) tải **Python 3.10+**
- Khi cài → ✅ tích **"Add Python to PATH"**

### B. Tải Entity Builder về máy
```
git clone https://github.com/DavidLongLoveyou/entity-builder.git
```

Hoặc copy cả folder `entity-builder/` từ máy cũ sang.

### C. Mở workspace trong Antigravity

```
entity-builder/                  ← MỞ FOLDER NÀY làm workspace
  GEMINI.md                      ← Antigravity đọc config từ đây
  .agent/
    workflows/
      entity-builder.md          ← ⭐ Workflow (lệnh /entity-builder)
  run.py
  setup.py
  scripts/
  projects/
```

1. Mở **VS Code** (hoặc editor có Antigravity)
2. **Open Folder** → chọn folder `entity-builder`
3. Gõ `/entity-builder` → Antigravity nhận workflow = ✅

> ⚠️ **Phải mở đúng folder `entity-builder/`** làm workspace.
> Antigravity chỉ đọc `.agent/workflows/` và `GEMINI.md` từ folder đang mở.

### D. Kiểm tra nhanh

| Kiểm tra | Gõ lệnh | Kết quả đúng |
|----------|---------|--------------|
| Python | `python --version` | `3.10+` |
| Entity Builder | `python run.py` | Hiện menu |
| Workflow | Gõ `/entity-builder` trong Antigravity | Agent bắt đầu chạy |


---

### E. Setup Allow List Terminal Commands (Tự Động Duyệt Lệnh)

> ⚠️ **Vấn đề:** Mặc định Antigravity sẽ **hỏi "Proceed?"** mỗi khi agent muốn chạy 1 lệnh terminal.
> Khi chạy `/entity-builder`, agent chạy **hàng chục lệnh** → bạn phải ngồi canh bấm "Proceed" liên tục → rất mệt.

#### Cách 1: Bật "Always Proceed" (Nhanh nhất — Khuyên dùng)

1. Mở **Antigravity**
2. Nhấn vào **biểu tượng ⚙️ Settings** (góc dưới bên trái)
3. Chọn tab **"Agent"**
4. Tìm mục **"Terminal Command Execution"** (hoặc "Terminal Policy")
5. Đổi từ **"Request Review"** → **"Always Proceed"**

```
┌─────────────────────────────────────────┐
│  Terminal Command Execution             │
│                                         │
│  ○ Request Review    ← MẶC ĐỊNH        │
│  ● Always Proceed    ← CHỌN CÁI NÀY   │
│                                         │
│  Deny List: (để trống hoặc thêm lệnh   │
│  nguy hiểm bạn muốn chặn)              │
└─────────────────────────────────────────┘
```

> ✅ Sau khi bật → Agent tự chạy mọi lệnh mà **không hỏi** bạn nữa.

#### Cách 2: Dùng Allow List (An toàn hơn)

Nếu bạn muốn **chỉ tự động duyệt một số lệnh cụ thể** (thay vì tất cả):

1. Mở **Settings** → tab **"Agent"**
2. Giữ mode **"Request Review"**
3. Tìm mục **"Allow List"** (hoặc "Allowed Terminal Commands")
4. Thêm các lệnh sau (mỗi dòng 1 lệnh):

```
python run.py
python setup.py
python scripts
pip install
git status
git log
git diff
```

> 💡 **Cách hoạt động:** Nếu lệnh agent muốn chạy **bắt đầu bằng** 1 trong các prefix trên → tự động duyệt.
> Các lệnh khác vẫn sẽ hỏi bạn trước.

#### Cách 3: Dùng `// turbo-all` trong Workflow (Dành cho Dev)

Mở file `.agent/workflows/entity-builder.md` và thêm dòng `// turbo-all` ở bất kỳ đâu trong file:

```markdown
---
description: Entity Builder workflow
---
// turbo-all

1. Chạy validation...
2. Chạy tool...
```

> Khi có `// turbo-all`, tất cả lệnh `run_command` trong workflow đều **tự động chạy** mà không cần duyệt.
> Dùng `// turbo` (không có `-all`) nếu chỉ muốn auto 1 bước cụ thể.

#### 🛡️ Mẹo An Toàn

| Mẹo | Chi tiết |
|-----|----------|
| Dùng **Deny List** | Thêm các lệnh nguy hiểm vào deny list: `rm -rf`, `del /s`, `format` |
| Kiểm tra trước | Chạy thử 1-2 site với "Request Review" trước khi bật "Always Proceed" |
| Workspace riêng | Chỉ bật "Always Proceed" trong workspace `entity-builder`, không bật global |

#### Tóm tắt nhanh

| Cách | Độ tiện | Độ an toàn | Phù hợp |
|------|---------|------------|----------|
| **Always Proceed** | ⭐⭐⭐ | ⭐ | Khi bạn tin tưởng tool, muốn chạy nonstop |
| **Allow List** | ⭐⭐ | ⭐⭐ | Khi muốn kiểm soát, chỉ cho phép lệnh cụ thể |
| **`// turbo-all`** | ⭐⭐⭐ | ⭐⭐ | Dev muốn workflow tự chạy mà không đổi settings |

---

# 🏗️ Hướng dẫn Sử dụng Entity Builder
---

## Bước 1: Tạo Project

Mở **Antigravity** (hoặc terminal trong folder entity-builder), gõ đúng 1 dòng:

```
python setup.py ten-brand
```

> **Lưu ý:** `ten-brand` viết thường, không dấu, dùng dấu gạch ngang.

| Tên brand | Gõ lệnh |
|-----------|---------|
| PropMason | `python setup.py propmason` |
| Vinamilk | `python setup.py vinamilk` |
| Cửa hàng ABC | `python setup.py cua-hang-abc` |

✅ Sau khi chạy, tool tạo ra **1 thư mục** chứa 3 file:

```
projects/ten-brand/
  ├── config.json   ← BẠN SỬA FILE NÀY
  ├── sites.txt     ← BẠN SỬA FILE NÀY
  └── README.md     ← Đọc nếu cần tra cứu
```

---

## Bước 2: Điền Thông Tin Brand (nhớ ctrl+s sau khi xong)

Mở file **config.json** và thay thế các chỗ bằng thông tin thật:

```json
{
  "brand_name": "Tên thương hiệu của bạn",
  "tagline": "Slogan (để trống \"\" nếu không có)",
  "niche": "Lĩnh vực kinh doanh",
  "money_site": "https://website-chinh.com",
  "nap": {
    "name": "Tên hiển thị trên profile",
    "address": "Địa chỉ (để trống \"\" nếu không có)",
    "phone": "Số điện thoại (để trống \"\")",
    "email": "email@lien-he.com"
  },
  "gmail": {
    "address": "email-dang-ky@gmail.com",
    "password": "mat-khau-gmail"
  },
  "bio_mode": "ai"
}
```

### Giải thích từng dòng

| Field | Ý nghĩa | Ví dụ |
|-------|---------|-------|
| `brand_name` | ✅ Tên thương hiệu | `"PropMason"` |
| `niche` | ✅ Ngách kinh doanh (dùng từ khóa SEO) | `"prop trading, forex"` |
| `money_site` | ✅ Website chính | `"https://propmason.com"` |
| `gmail.address` | ✅ Email Gmail dùng để đăng ký | `"abc@gmail.com"` |
| `gmail.password` | ✅ Mật khẩu đăng nhập Gmail | `"matkhau123"` |
| `tagline` | Slogan ngắn (tùy chọn) | `"So sánh prop firm tốt nhất"` |
| `nap.name` | Tên hiển thị trên profile | `"PropMason"` |
| `nap.address` | Địa chỉ (tùy chọn) | `"TP.HCM, Vietnam"` |
| `nap.phone` | SĐT (tùy chọn) | `"+84 xxx"` |
| `nap.email` | Email liên hệ (tùy chọn) | `"contact@propmason.com"` |

> ⚠️ **Quan trọng:** Giữ nguyên dấu `"` quanh mỗi giá trị. Không xóa dấu phẩy `,` cuối dòng.

### bio_mode — Cách tạo Bio

| Giá trị | Ý nghĩa |
|---------|---------|
| `"ai"` | Tool tự viết bio bằng AI → hiện ra cho bạn xem → bạn OK hoặc sửa |
| `"manual"` | Bạn tự viết bio → điền vào file `generated.json` |



## Bước 3: Chọn Website Muốn Đăng Ký

Mở file **sites.txt**. Mỗi dòng là 1 website:

```text
# Thêm dấu # ở đầu = TẮT (không đăng ký)
# Bỏ dấu # = BẬT (sẽ đăng ký)

blogger.com
wordpress.com
quora.com
about.me
# medium.com       ← đang tắt
# pinterest.com    ← đang tắt
```

| Muốn... | Làm gì |
|---------|--------|
| Đăng ký trên Quora | Viết `quora.com` (không có `#`) |
| Tắt Medium | Thêm `#` ở đầu: `# medium.com` |
| Thêm website mới | Gõ domain vào dòng mới: `reddit.com` |

---

## Bước 4: Chạy Tool

Gõ trong Antigravity:

```
/entity-builder
```

Hoặc gõ trong terminal:

```
python run.py ten-brand
```

### Chuyện gì sẽ xảy ra?

```
1️⃣ Tool kiểm tra thông tin bạn đã điền
   → Nếu thiếu → báo lỗi, chỉ cách sửa

2️⃣ Tool viết Bio (giới thiệu) cho bạn bằng AI
   → Hiện bio ra → bạn đọc → OK hoặc sửa

3️⃣ Tool phân tích từng website (Site Analysis)
   → Cho thấy mỗi site làm được gì, đặt link ở đâu, gợi ý tối ưu

4️⃣ Tool tạo sơ đồ Link Wheel (liên kết chéo)
   → Tự chia nhóm nếu nhiều site (max 6/vòng)
   → Hiện sơ đồ → bạn xem → OK hoặc sửa

5️⃣ Tool mở tab Gmail và giữ mở suốt session
   → Dùng để đọc email OTP/verify link khi cần

6️⃣ Tool tự động vào từng website:
   → Đăng ký tài khoản
   → Nếu cần verify: chuyển sang tab Gmail, lấy mã OTP/link, quay lại
   → Điền thông tin profile
   → Đặt link theo sơ đồ Link Wheel
   → Lưu kết quả

7️⃣ Tool báo cáo: site nào thành công, site nào cần bạn xử lý tay
```

---

## Bước 5: Xem Kết Quả

```
python run.py ten-brand --status
```

Kết quả hiện ra:

```
  ✅ SUCCESS:      7     ← Đã xong
  ⏳ PENDING:      2     ← Chưa chạy
  ⚠️ HUMAN_NEEDED: 1     ← Cần bạn xử lý tay
  ❌ FAILED:       0     ← Lỗi
```

> **HUMAN_NEEDED** nghĩa là website yêu cầu **CAPTCHA hình ảnh**, **xác minh số điện thoại (SMS)**, hoặc **duyệt thủ công (manual approval)**.
> 
> 💡 **Mã OTP qua email thì tool TỰ ĐỘNG xử lý** (tự đọc Gmail, lấy mã, verify) — không cần bạn.

### Tool KHÔNG dừng khi gặp HUMAN_NEEDED

Bạn **không cần ngồi xem** tool chạy. Nếu gặp site cần CAPTCHA/SMS:

```
Tool chạy 10 sites:
  ✅ blogger.com     → xong
  ✅ wordpress.com   → xong
  ⚠️ quora.com       → CAPTCHA → BỎ QUA, tiếp tục ↓
  ✅ about.me        → xong
  ⚠️ crunchbase.com  → Manual approval → BỎ QUA, tiếp tục ↓
  ✅ medium.com      → xong
  ...

📋 KẾT QUẢ CUỐI:
  ✅ 8 xong | ⚠️ 2 cần xử lý tay
  💡 Xem chi tiết: python run.py ten-brand --human
```

### Xử lý site cần tay (KHI RẢNH)

Gõ:

```
python run.py ten-brand --human
```

Tool hiện:

```
  1. quora.com — captcha
     🌐 Mở: https://quora.com
     📋 Giải CAPTCHA → Save profile
     🔄 Sau khi xong: python run.py ten-brand --site quora.com
```

Làm theo hướng dẫn → chạy lại `--site` để tool tiếp tục site đó.

### 💾 Quản lý bộ nhớ (RAM)

Tool tự động đóng tab cũ trước khi mở site mới:

| Quy tắc | Chi tiết |
|---------|---------|
| Tối đa 15 tab | Đóng tab cũ nhất khi đạt giới hạn |
| Tự quản lý | Tool đóng tab site cũ khi cần |
| Gmail giữ suốt | Tab Gmail mở 1 lần, dùng cả session |

Bạn **không cần lo tràn RAM** — tool tự quản lý.

---

## 🔄 Bị Tắt Giữa Chừng? 
### Lần chạy tiếp 

Khi bạn gõ `/entity-builder` hoặc `python run.py ten-brand` lần sau, tool sẽ báo:

```
🔄 Lần trước bị ngắt khi đang làm quora.com.
   Đã xong: blogger.com ✅, wordpress.com ✅
   ▶️ Bạn muốn TIẾP TỤC hay BẮT ĐẦU MỚI?
```

| Bạn muốn | Gõ lệnh |
|-----------|---------|
| **Tiếp tục** từ chỗ dở | `python run.py ten-brand --resume` |
| **Bắt đầu mới** từ đầu | `python run.py ten-brand --new-session` |

### Tiếp tục thì sao?

- Tool **bỏ qua** các website đã xong (blogger.com, wordpress.com)
- Tool **bắt đầu lại** từ website đang dở (quora.com)
- Tool **tiếp tục** làm các website còn lại

### Bắt đầu mới thì sao?

- Tool **lưu kết quả cũ** vào lịch sử (không mất)
- Tool **chạy lại tất cả** từ đầu

---

## 🔗 Link Wheel — Liên Kết Chéo Tự Động

### Đây là gì?

Khi bạn tạo profile trên nhiều website, tool sẽ **tự động liên kết chúng với nhau** theo vòng tròn:

```
blogger.com → wordpress.com → quora.com → about.me → blogger.com ↩️
                    ↓               ↓            ↓           ↓
               website-chinh   website-chinh  website-chinh  website-chinh
```

### Nhiều site? Tool tự chia nhóm

Tool biết mỗi website thuộc loại gì (blog, profile, mạng xã hội...) và **tự chia thành nhiều vòng** nếu cần:

```
Ví dụ: 12 website → 3 vòng

  Vòng 1 — BLOG (5 sites):
    blogger.com → wordpress.com → medium.com → tumblr.com → quora.com ↩️

  Vòng 2 — PROFILE (5 sites):
    crunchbase.com → f6s.com → about.me → gravatar.com → linktree ↩️

  Vòng 3 — SOCIAL (2 sites):
    pinterest.com → reddit.com ↩️
```

**Quy tắc chia nhóm:**

| Quy tắc | Giải thích |
|---------|-----------|
| Tối đa 6 site/vòng | Quá nhiều thì không hiệu quả |
| Tối thiểu 2 site/vòng | Phải có ít nhất 2 để tạo vòng |
| Nhóm cùng loại | Blog đi chung, profile đi chung |
| Tự merge nhóm nhỏ | Nếu 1 nhóm chỉ có 1 site → gộp vào nhóm lớn |

### Tool làm tự động

1. Tool đọc `sites.txt` → nhận diện loại website → chia nhóm
2. Tạo sơ đồ → **hiện cho bạn xem trước khi chạy**
3. Bạn OK → tool đặt link khi đăng ký profile

### Bạn muốn sửa sơ đồ?

Mở file `link_plan.json` trong thư mục project → sửa `chain` hoặc `wheels` → xóa file `link_plan.json` để tool tạo lại, hoặc sửa trực tiếp.

---

## ❓ Lỗi Thường Gặp

| Lỗi | Nguyên nhân | Cách sửa |
|-----|------------|----------|
| `brand_name chưa được điền` | Quên thay text mẫu | Mở config.json, sửa `brand_name` |
| `gmail.password chưa được điền` | Chưa nhập mật khẩu | Sửa `password` trong config.json |
| `sites.txt trống` | Tất cả website đều có `#` | Bỏ `#` ở website muốn chạy |
| `Project chưa tồn tại` | Chưa tạo project | Chạy `python setup.py ten-brand` |
| `🔄 PREVIOUS SESSION DETECTED` | Lần trước bị tắt giữa chừng | Gõ `--resume` để tiếp tục hoặc `--new-session` để bắt đầu mới |

---

## 📌 Tóm Tắt Nhanh

```
python setup.py ten-brand                ← Bước 1: Tạo project
→ Sửa config.json                       ← Bước 2: Điền thông tin
→ Sửa sites.txt                         ← Bước 3: Chọn website
python run.py ten-brand                  ← Bước 4: Chạy
python run.py ten-brand --status         ← Bước 5: Xem kết quả
python run.py ten-brand --resume         ← Tiếp tục nếu bị tắt
python run.py ten-brand --new-session    ← Bắt đầu mới
```

> 💡 **Mẹo:** Lần đầu chạy thử với 2-3 website trước. Sau khi quen, thêm dần.

---

## 📁 Các File Tool Tạo Ra

Sau khi chạy, tool tự tạo thêm một số file. **Bạn không cần sửa** — chỉ cần biết chúng ở đâu nếu muốn xem:

```
projects/ten-brand/
  ├── config.json          ← Thông tin brand (BẠN SỬA)
  ├── sites.txt            ← Danh sách website (BẠN SỬA)
  ├── generated.json       ← Bio + keywords do AI viết (tự tạo)
  ├── link_plan.json       ← Sơ đồ link wheel (tự tạo, sửa nếu muốn)
  ├── session.json         ← Tool nhớ đang làm đến đâu (tự tạo)
  ├── session_history.json ← Lịch sử các lần chạy trước (tự tạo)
  └── accounts/            ← Tài khoản đã đăng ký (tự tạo)
```

| File | Bạn cần quan tâm? | Giải thích |
|------|--------------------|------------|
| `config.json` | ✅ Có — bạn sửa file này | Thông tin thương hiệu |
| `sites.txt` | ✅ Có — bạn sửa file này | Danh sách website |
| `generated.json` | 👀 Xem được — tool AI tạo | Bio + từ khóa |
| `link_plan.json` | 👀 Xem + sửa được | Sơ đồ link wheel (thứ tự link) |
| `session.json` | ❌ Không cần — tool tự quản lý | Ghi nhớ tiến trình |
| `session_history.json` | ❌ Không cần — tool tự quản lý | Lịch sử các lần chạy |
| `accounts/` | 👀 Xem được — tool tự tạo | Thông tin tài khoản đã đăng ký |
