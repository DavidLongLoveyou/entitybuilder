# 🏗️ Entity Builder V2 — Hướng Dẫn Sử Dụng Toàn Diện

> Dynamic AI-Driven Entity Identity Builder
> Recipe-based automation • Playwright • Kanban Dashboard

---

## 📋 Mục Lục

1. [Cài Đặt Môi Trường](#1-cài-đặt-môi-trường)
2. [Tạo Project](#2-tạo-project)
3. [Dashboard — Trung Tâm Điều Khiển](#3-dashboard--trung-tâm-điều-khiển)
4. [Scout Website (Giai Đoạn Học)](#4-scout-website)
5. [Execution (Giai Đoạn Thực Thi)](#5-execution)
6. [Export Dữ Liệu](#6-export-dữ-liệu)
7. [V1 Mode (Backward Compatible)](#7-v1-mode)
8. [Troubleshooting](#8-troubleshooting)
9. [Cấu Trúc File & Database](#9-cấu-trúc-file--database)

---

## 1. Cài Đặt Môi Trường

### A. Yêu cầu hệ thống
- **Python 3.10+** — [python.org](https://python.org) (tích ✅ "Add to PATH")
- **Git** — để clone repo
- **Antigravity Extension** — VS Code extension (cho /scout workflow)

### B. Clone & cài dependencies

```bash
git clone https://github.com/DavidLongLoveyou/entitybuilder.git
cd entitybuilder
pip install -r requirements.txt
playwright install chromium
```

### C. Khởi tạo Database

```bash
# Tạo mới (lần đầu)
python scripts/db.py

# HOẶC upgrade từ V1 (giữ data cũ)
python scripts/migrate_db.py
```

### D. Kiểm tra nhanh

| Kiểm tra | Lệnh | Kết quả đúng |
|----------|-------|---------------|
| Python | `python --version` | `3.10+` |
| Entity Builder | `python run.py` | Hiện menu chọn project |
| Database | `python scripts/db.py` | Tạo 9 tables |
| Dashboard | `python dashboard/app.py` | Server chạy :5000 |
| Scout workflow | Gõ `/scout` trong Antigravity | Workflow bắt đầu |

---

## 2. Tạo Project

### Cách 1: Tạo qua Dashboard (khuyên dùng) ⭐

1. Chạy `python dashboard/app.py`
2. Mở http://localhost:5000
3. Bấm **"+ New Project"** trên header
4. Điền form:

| Field | Mô tả | Ví dụ |
|-------|--------|-------|
| Project Slug | Tên viết liền, không dấu | `propmason` |
| Brand Name | Tên thương hiệu | `PropMason` |
| Niche | Lĩnh vực kinh doanh | `Real Estate` |
| Money Site | Website chính | `https://propmason.com` |
| Gmail | Email đăng ký accounts | `propmason.seo@gmail.com` |
| Gmail App Password | Mật khẩu ứng dụng 16 ký tự | `abcd efgh ijkl mnop` |
| Sites | Danh sách website (1 dòng/site) | `quora.com` ... |

5. Bấm **"Create Project"** → Done!

### Cách 2: Tạo qua CLI

```bash
python setup.py ten-brand
```

Sau đó sửa 2 file:
- `projects/ten-brand/config.json` — thông tin brand
- `projects/ten-brand/sites.txt` — danh sách website

### Config.json mẫu

```json
{
  "brand_name": "Tên thương hiệu",
  "tagline": "Slogan",
  "niche": "Lĩnh vực",
  "money_site": "https://website-chinh.com",
  "nap": {
    "name": "Tên hiển thị trên profile",
    "address": "Địa chỉ",
    "phone": "+84 xxx",
    "email": "contact@brand.com"
  },
  "gmail": {
    "address": "email@gmail.com",
    "password": "app-password-16-ký-tự"
  },
  "bio_mode": "ai",
  "captcha_provider": "gemini"
}
```

### Sites.txt mẫu

```
# Bỏ # ở đầu dòng để kích hoạt site
quora.com
blogger.com
about.me
wordpress.com
medium.com
# gravatar.com    ← site này tạm tắt
```

---

## 3. Dashboard — Trung Tâm Điều Khiển

### 3.1 Khởi động

```bash
python dashboard/app.py
```

Mở browser → **http://localhost:5000**

### 3.2 Tổng quan giao diện

Dashboard là **trung tâm điều khiển duy nhất** — mọi thao tác đều làm trên UI, không cần sửa file tay.

#### Header (thanh trên cùng)

| Element | Mô tả |
|---------|--------|
| **Project Select** | Dropdown chọn project đang làm việc |
| **+ New Project** | Mở form tạo project mới |
| **Workers: 5** | Slider kéo để chỉnh số browser đồng thời (1-20) |

#### Action Bar (thanh hành động — hiện khi chọn project)

| Button | Mô tả |
|--------|--------|
| **Phase Select** | Dropdown chọn phase: All / Register / Login / Profile / Post / Interact / Comment |
| **▶ Run** | Chạy execution cho phase đã chọn (Playwright headless) |
| **🔍 Dry Run** | Chạy thử — in ra danh sách task sẽ chạy, không mở browser |
| **⚙️ Settings** | Mở/đóng panel chỉnh config.json ngay trên Dashboard |
| **🌐 Sites** | Mở/đóng panel chỉnh sites.txt ngay trên Dashboard |
| **📤 Export...** | Dropdown xuất CSV: Accounts / Timeline / Activity / Content |

#### Kanban Board (bảng phân loại task)

6 cột tương ứng 6 phases:
- 📝 **Register** → 🔑 **Login** → 👤 **Profile** → 📄 **Post** → 🔄 **Interact** → 💬 **Comment**

Mỗi cột chứa các **task cards** theo status:
- ✅ `SUCCESS` — xong
- ⏳ `PENDING` — chờ chạy
- ⚠️ `HUMAN_NEEDED` — cần xử lý tay
- ❌ `FAILED` — lỗi

#### Stats Row (thanh thống kê)
5 ô: Total Tasks / ✅ Success / ⏳ Pending / ⚠️ Human / ❌ Failed

#### 4 Panel dưới cùng

| Panel | Nội dung |
|-------|---------|
| **🔗 Link Wheels** | Gợi ý link wheel sets + strategy + priority |
| **📅 Account Aging** | Timeline bars — xanh tím = đang ngâm, xanh lá = sẵn sàng (7+ ngày) |
| **🔍 Scout Status** | Recipes active/stale, sites đã scout |
| **📝 Content Inventory** | Số lượng bio/blog/comment đã pre-gen, bao nhiêu chưa dùng |

#### Alerts Bar (thanh cảnh báo — hiện khi có cảnh báo)
- 🌱 Accounts đủ tuổi → sẵn sàng seeding
- ⚠️ Recipe stale → cần re-scout
- 🖐️ Tasks cần xử lý tay
- 📝 Content pre-gen sẵn sàng

### 3.3 Chỉnh Config trên Dashboard

1. Chọn project
2. Bấm **⚙️ Settings**
3. Panel hiện ra 2 cột:
   - **Config Editor** — hiện toàn bộ config.json, sửa trực tiếp → bấm **💾 Save Config**
   - **Sites Manager** — hiện sites.txt, thêm/bớt/comment site → bấm **💾 Save Sites**
4. Sau khi save → Dashboard tự reload data

### 3.4 Chạy Execution trên Dashboard

1. Chọn project
2. Chọn phase (hoặc All)
3. Bấm **▶ Run** (hoặc **🔍 Dry Run** để test trước)
4. Panel **📟 Console Output** hiện ra — hiển thị output realtime
5. Sau khi xong → Kanban board tự cập nhật

### 3.5 Auto-refresh

Dashboard tự refresh mỗi **30 giây** — không cần F5. Nếu đang chạy execution ở terminal, Dashboard sẽ tự cập nhật status.

---

## 4. Scout Website

### Scout là gì?

Scout = giai đoạn **học** — Antigravity mở browser, phân tích website, tạo **recipe** (kịch bản tự động) và **pre-gen content** (bio, blog, comment). Dữ liệu được lưu vào Database để giai đoạn Execution dùng.

### 4.1 Batch Scout (scout cả list — khuyên dùng) ⭐

Trong Antigravity, gõ:
```
/scout
```

Antigravity sẽ:
1. Tự tìm project đang active
2. Load `sites.txt` → lọc ra các site **chưa scout**
3. Scout tuần tự từng site: `[1/15] Scouting quora.com...`
4. Sau mỗi site → report → chuyển site tiếp theo (**NONSTOP**)

### 4.2 Scout 1 site

```
/scout quora.com
```

### 4.3 Mỗi site scout 6 modules

| Module | Phân tích gì |
|--------|-------------|
| **Register** | Form fields, OAuth buttons, CAPTCHA type, email/phone verify |
| **Login With** | Google OAuth flow (popup/redirect), email+password |
| **Edit Profile** | Bio field (max length), website URL, social slots, avatar mandatory? |
| **Post** | Blog/article/question, categories, editor type, link dofollow? |
| **Comment** | Format, link allowed?, anti-spam, cooldown, min karma |
| **Interact** | Upvote/like, share, follow, bookmark selectors |

### 4.4 Pre-gen content (tự động khi scout)

Với mỗi site, sau khi scout xong, Antigravity tự gen sẵn content dùng skills có sẵn:

| Loại | Chi tiết |
|------|---------|
| **Bio** | 3 variants: short (≤160), medium (≤500), long (≤1000 chars) |
| **Blog post** | 600-800 words, anchor text rotation (70% branded, 20% naked URL, 10% contextual) |
| **Comments** | 3 variations (50-100 words), value-first, 80% pure organic (không link) |

### 4.5 Xem scout status

```bash
python scripts/scout_utils.py status
```

Hoặc xem trên Dashboard → panel **🔍 Scout Status**.

### 4.6 Quy tắc NONSTOP khi scout

| Tình huống | Hành xử |
|------------|---------|
| CAPTCHA xuất hiện | Thử 2 lần → fail → ghi HUMAN_NEEDED → **tiếp tục** module tiếp |
| Site error / timeout | Ghi note → bỏ qua → **chuyển site tiếp** |
| Không chắc field nào | Hỏi David hướng dẫn → chờ answer → tiếp tục |
| Phone verify | Ghi HUMAN_NEEDED → **tiếp tục** |
| Avatar mandatory | Skip site (logic auto-skip) |

---

## 5. Execution

### Execution là gì?

Execution = giai đoạn **thực thi** — hệ thống dùng recipe từ scout + content pre-gen để tự động đăng ký, login, điền profile, đăng bài, comment trên các website.

### 5.1 Chạy qua Dashboard (khuyên dùng) ⭐

1. Mở Dashboard → chọn project
2. Chọn phase từ dropdown
3. Bấm **▶ Run**
4. Xem output ở **📟 Console**

### 5.2 Chạy qua CLI

```bash
# Chạy 1 phase cụ thể
python run.py ten-brand --phase register --exec
python run.py ten-brand --phase profile --exec
python run.py ten-brand --phase post --exec

# Chạy tất cả phases tuần tự
python run.py ten-brand --phase all --exec

# Chạy 1 site cụ thể
python run.py ten-brand --phase register --exec --site quora.com

# Tùy chỉnh workers
python run.py ten-brand --phase all --exec --workers 3

# Chạy headless (không hiện browser window)
python run.py ten-brand --phase all --exec --headless

# Test trước (không chạy thật)
python run.py ten-brand --phase register --dry-run
```

### 5.3 Phases theo thứ tự

| Phase | Mô tả | Yêu cầu trước |
|-------|--------|---------------|
| `register` | Đăng ký tài khoản mới | Recipe có module register |
| `login` | Đăng nhập | Đã register xong |
| `profile` | Điền bio, website, social links | Đã login |
| `post` | Đăng bài blog/article | Đã login + profile |
| `interact` | Upvote, follow, share bài liên quan | Đã login |
| `comment` | Comment bài viết có ngữ cảnh | Đã login + account đủ tuổi |

> ⚠️ **Về Comment**: Nên chờ account ngâm **7+ ngày** trước khi comment để tránh bị detect spam. Dashboard sẽ hiện alert khi account đủ tuổi.

### 5.4 Luồng thực thi chi tiết

```
┌─ Load config + sites
├─ Check recipes → no recipe = HUMAN_NEEDED, skip nonstop
├─ Check cookies → reuse nếu có (skip login)
├─ WorkerPool dispatch → mỗi worker 1 browser riêng
│   ├─ RecipeExecutor chạy từng step trong recipe
│   ├─ Variable injection: {{bio}}, {{link}}, {{name}} từ DB
│   ├─ CAPTCHA: AI giải max 2 lần → fail = tiếp tục nonstop
│   └─ Email verify: IMAP auto-fetch OTP/URL
├─ Save cookies + update task status
└─ Report: ✅ SUCCESS / ❌ FAILED / ⚠️ HUMAN_NEEDED
```

### 5.5 Cookie Reuse

Sau khi login thành công, cookie được lưu vào Database. Lần chạy tiếp:
- Phase `login` → skip nếu cookie còn valid
- Phase `profile`, `post`, `comment` → tự dùng cookie, không cần login lại

### 5.6 HUMAN_NEEDED

Khi task bị đánh dấu HUMAN_NEEDED (CAPTCHA fail, phone verify, no recipe...):
- **Tool KHÔNG DỪNG** → tiếp tục site/phase tiếp theo
- Xem danh sách cần xử lý tay:

```bash
python run.py ten-brand --human
```

Hoặc xem trên Dashboard → alert bar sẽ hiện 🖐️

---

## 6. Export Dữ Liệu

### Qua CLI

```bash
python run.py ten-brand --export accounts    # Tài khoản đã đăng ký
python run.py ten-brand --export timeline    # Timeline aging
python run.py ten-brand --export activity    # Organic activity log
python run.py ten-brand --export content     # Pre-gen content
```

### Qua Dashboard

Chọn project → dropdown **📤 Export...** → chọn loại → file CSV xuất ra `projects/ten-brand/`

### Chi tiết các loại export

| Export | File | Nội dung |
|--------|------|---------|
| `accounts` | `accounts.csv` | site, username, email, profile_url, status, created |
| `timeline` | `timeline.csv` | site, registered, last_login, last_activity, activity_count |
| `activity` | `activity.csv` | site, type (upvote/follow/share), target_url, context, timestamp |
| `content` | `content.csv` | site, type (bio/blog/comment), content preview, anchor, used?, created |

---

## 7. V1 Mode (Backward Compatible)

Chạy **không có** `--exec` flag = V1 mode (text instructions cho Antigravity browser_subagent):

```bash
python run.py ten-brand              # V1: text instructions
python run.py ten-brand --status     # Xem trạng thái
python run.py ten-brand --resume     # Tiếp tục session bị ngắt
python run.py ten-brand --dry-run    # Chạy thử V1
python run.py ten-brand --site x.com # V1 cho 1 site

# Antigravity workflow V1
/entity-builder
```

---

## 8. Troubleshooting

### Lỗi thường gặp

| Lỗi | Nguyên nhân | Cách fix |
|-----|-------------|----------|
| `No recipe for site X` | Chưa scout site đó | `/scout x.com` hoặc `/scout` (batch) |
| `Recipe stale` | Recipe fail ≥3 lần | Re-scout: `/scout x.com` |
| `CAPTCHA failed` | AI không giải được | Dashboard → xem 🖐️ → xử lý tay |
| `Cookie expired` | Cookie cũ hết hạn | `--phase login --exec` |
| `DB not found` | Chưa khởi tạo DB | `python scripts/db.py` |
| `Playwright not installed` | Thiếu browser | `playwright install chromium` |
| `Dashboard 404` | Chạy sai folder | `cd entitybuilder && python dashboard/app.py` |
| `Gmail verify failed` | Sai app password | Vào config → gmail.password |
| `Config chưa hoàn chỉnh` | Thiếu field trong config.json | Dashboard → ⚙️ Settings → điền đủ |
| `Project not found` | Chưa tạo project | Dashboard → + New Project |

### Reset Database (⚠️ mất hết data)

```bash
python scripts/db.py reset
```

### Upgrade Database (giữ data cũ)

```bash
python scripts/migrate_db.py
```

---

## 9. Cấu Trúc File & Database

### Cây thư mục

```
entitybuilder/
├── run.py                      ← Main orchestrator (V1 + V2)
├── setup.py                    ← Tạo project mới (CLI)
├── requirements.txt            ← Dependencies
│
├── dashboard/                  ← 🎯 Dashboard Control Center
│   ├── app.py                  ← Flask server (:5000), 14 API routes
│   ├── templates/index.html    ← Kanban UI + Control Center
│   └── static/style.css        ← Premium dark theme
│
├── scripts/
│   ├── db.py                   ← Database (9 tables, 15+ queries)
│   ├── browser_engine.py       ← Playwright + stealth + cookies
│   ├── recipe_executor.py      ← 15 action types, variable injection
│   ├── captcha_solver.py       ← AI CAPTCHA (Gemini/OpenAI Vision)
│   ├── worker_pool.py          ← Concurrent execution (adjustable)
│   ├── migrate_db.py           ← V1 → V2 migration (idempotent)
│   ├── email_verifier.py       ← IMAP OTP/URL auto-verification
│   ├── scout_utils.py          ← Scout helpers + template matching
│   ├── link_wheel.py           ← Link wheel + suggest_wheels()
│   ├── gmail_verify.py         ← Gmail IMAP core functions
│   ├── nap_generator.py        ← NAP variations generator
│   ├── recipe_manager.py       ← Recipe file I/O
│   └── session_manager.py      ← Session tracking (V1)
│
├── .agent/workflows/
│   ├── scout.md                ← /scout workflow (batch + single)
│   └── entity-builder.md       ← /entity-builder workflow (V1)
│
├── skills/
│   ├── entity-profile-generator/  ← Bio + keyword generation skill
│   └── entity-content-writer/     ← Blog + comment generation skill
│
├── projects/
│   └── ten-brand/
│       ├── config.json         ← Brand info (sửa qua Dashboard)
│       ├── sites.txt           ← Website list (sửa qua Dashboard)
│       ├── avatar.png          ← Avatar 400×400 (tự thêm)
│       ├── generated.json      ← AI-generated bios/keywords
│       └── link_plan.json      ← Link wheel plan (auto-gen)
│
└── db/
    └── entity_builder.db       ← SQLite database
```

### Database Tables (9)

| Table | Mô tả | Key columns |
|-------|--------|-------------|
| `projects` | Thông tin project | name, brand, niche, money_site |
| `accounts` | Tài khoản đã đăng ký | site_name, username, email, profile_url |
| `recipes` | Recipe automation (từ scout) | site_name, recipe_json, version, status |
| `tasks` | Task queue (per phase per site) | site_name, phase, status, human_reason |
| `links` | Links đã đặt | url, anchor_text, dofollow |
| `cookies` | Cookie per site per project | site_name, cookie_data |
| `account_timeline` | Tuổi tài khoản | registered_at, last_login, activity_count |
| `organic_activities` | Upvote/follow/share history | activity_type, target_url, performed_at |
| `generated_content` | Bio/blog/comment pre-gen | content_type, content_text, used_at |

---

## ⚡ Quick Start (5 phút)

```bash
# 1. Cài đặt
pip install -r requirements.txt
playwright install chromium

# 2. Mở Dashboard
python dashboard/app.py
# → http://localhost:5000

# 3. Tạo project trên Dashboard
#    Bấm "+ New Project" → điền form → Create

# 4. Scout sites (trong Antigravity)
/scout
# → Tự load sites.txt → scout tuần tự tất cả

# 5. Chạy execution
#    Dashboard → chọn project → chọn phase → ▶ Run
#    HOẶC:
python run.py mybrand --phase register --exec

# 6. Theo dõi
#    Dashboard tự cập nhật mỗi 30s
#    Kanban hiện status từng site × phase

# 7. Export khi cần
python run.py mybrand --export accounts
```

---

## 📌 Tóm Tắt Lệnh

| Lệnh | Mô tả |
|-------|--------|
| `python dashboard/app.py` | Mở Dashboard Control Center |
| `python run.py brand --phase X --exec` | Chạy phase X bằng Playwright |
| `python run.py brand --phase all --exec --workers 3` | Chạy all, 3 browser đồng thời |
| `python run.py brand --dry-run` | Test trước, không chạy thật |
| `python run.py brand --export accounts` | Xuất CSV tài khoản |
| `python run.py brand --human` | Xem danh sách cần xử lý tay |
| `python run.py brand --status` | Xem trạng thái (V1) |
| `python scripts/scout_utils.py status` | Xem scout status |
| `python scripts/migrate_db.py` | Upgrade DB V1→V2 |
| `/scout` | Scout batch tất cả unscouted sites |
| `/scout quora.com` | Scout 1 site |
| `/entity-builder` | V1 workflow |
