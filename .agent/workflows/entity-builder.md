---
description: Single-action NONSTOP workflow for Entity Identity Builder. User runs /entity-builder → tool does everything automatically without pausing.
---

# Entity Identity Builder — Workflow

// turbo-all

## Cơ Chế Session Tracking

### Tại sao cần?
Antigravity có thể bị tắt bất cứ lúc nào (user đóng, crash, mất mạng...).
Nếu không có session tracking → lần chạy sau phải bắt đầu lại từ đầu.

### Cách nhận diện "bị tắt giữa chừng"

```
Session bị ngắt = session.json TỒN TẠI + state ≠ "COMPLETED"
```

**Giải thích:**
1. Khi bắt đầu workflow → `create_session()` tạo file `session.json` với `state: "STARTED"`
2. Mỗi bước hoàn thành → `update_state()` ghi state mới (`BIO_DONE`, `GMAIL_DONE`, `SITE_LOOP`...)
3. Khi xong hết → `complete_session()` set `state: "COMPLETED"` và archive vào history
4. **Nếu Antigravity bị tắt** → `complete_session()` KHÔNG ĐƯỢC GỌI → `session.json` vẫn giữ state dở dang
5. Lần chạy tiếp → `run.py` đọc `session.json`, thấy `state ≠ COMPLETED` → hiện resume prompt

### Session States Flow

```
STARTED → BIO_REVIEW → BIO_DONE → GMAIL_AUTH → GMAIL_DONE → SITE_LOOP → COMPLETED
                                                                ↑
                                                          (mỗi site done
                                                           → mark_site_done)
```

Nếu bị tắt ở bất kỳ state nào trước COMPLETED → resume sẽ nhảy đến đúng bước cần tiếp tục.

---

## Workflow Steps

### Step 0: Session Check (BẮT BUỘC — LUÔN CHẠY ĐẦU TIÊN)

Antigravity agent PHẢI làm bước này TRƯỚC khi hỏi bất cứ gì:

1. Hỏi user: "Tên project?" (nếu chưa biết)
2. Chạy:
```powershell
python run.py {project} --status
```

3. Đọc output:
   - **Nếu có `🔄 PREVIOUS SESSION DETECTED`** → Có session bị ngắt
     - Hiện thông tin cho user: session ID, trạng thái cuối, site đang làm dở
     - Hỏi: "Session trước bị ngắt. Bạn muốn **tiếp tục** hay **bắt đầu mới**?"
     - Tiếp tục → chạy `python run.py {project} --resume`
     - Bắt đầu mới → chạy `python run.py {project} --new-session`
   - **Nếu KHÔNG có** → Proceed bình thường (fresh start)

### Step 1: Project Detection

1. Check if `projects/{project}/` exists
   - YES → proceed
   - NO → run `python setup.py {project}`, tell user edit config.json + sites.txt → STOP

### Step 2: Validate & Init

```powershell
python run.py {project}
```

- Nếu `--resume` → script tự skip các bước đã hoàn thành
- Nếu fresh → script tạo session mới, bắt đầu từ đầu
- Nếu validation fail → show lỗi → STOP

### Step 3: AI Bio Generation (NONSTOP — nếu bio_mode = "ai" VÀ chưa có generated.json)

Script sẽ in `AI GENERATION REQUIRED` nếu cần:

1. Read skill: `skills/entity-profile-generator/SKILL.md`
2. Generate bios + keywords theo config context
3. **KHÔNG chờ user** — save ngay vào `projects/{project}/generated.json`
4. **Re-run ngay lập tức:**
```powershell
python run.py {project}
```

### Step 4: Gmail Tab (Mở sẵn tab Gmail để đọc OTP)

1. Dùng `browser_subagent` mở https://mail.google.com
2. Login bằng gmail credentials từ config.json (nếu chưa login)
3. **Giữ tab Gmail mở suốt session** — KHÔNG đóng tab này
4. Tab này sẽ dùng để đọc email OTP/verify link khi đăng ký các site
5. Login thành công → **Update session:**
```powershell
python -c "import sys; sys.path.insert(0,'scripts'); from session_manager import update_state; update_state('{project}', 'GMAIL_DONE', gmail_logged_in=True)"
```

> ⚠️ **KHÔNG dùng App Password / IMAP** — chỉ dùng browser tab Gmail.
> Khi site cần verify email → chuyển sang tab Gmail → tìm email → lấy OTP/link → quay lại.

### Step 5: Site Register Loop

Chạy lại script để lấy danh sách pending:
```powershell
python run.py {project} --resume
```

Script sẽ tự động:
- Skip sites đã done trong session trước (nếu resume)
- Hiện DISPATCH instructions cho từng site pending
- Ghi `current_site` vào session (biết đang làm site nào)

**Với MỖI site:**

1. Dùng `browser_subagent` theo instructions
2. **Sau mỗi site — BẮT BUỘC update session:**

```powershell
# Nếu thành công:
python -c "import sys; sys.path.insert(0,'scripts'); from session_manager import mark_site_done; mark_site_done('{project}', '{site}', 'SUCCESS', profile_url='{url}')"

# Nếu cần xử lý thủ công:
python -c "import sys; sys.path.insert(0,'scripts'); from session_manager import mark_site_done; mark_site_done('{project}', '{site}', 'HUMAN_NEEDED', error='CAPTCHA')"

# Nếu lỗi:
python -c "import sys; sys.path.insert(0,'scripts'); from session_manager import mark_site_done; mark_site_done('{project}', '{site}', 'FAILED', error='Site down')"
```

### Step 6: Complete

Sau khi TẤT CẢ sites đã xử lý:

```powershell
python -c "import sys; sys.path.insert(0,'scripts'); from session_manager import complete_session; complete_session('{project}')"
python run.py {project} --status
```

---

## Quy Tắc Vàng Cho Antigravity Agent

> ⚠️ **RULE #1**: Sau MỌI browser_subagent action → PHẢI update session state.
> Nếu không update → lần resume tiếp sẽ không biết đã làm xong site đó.

> ⚠️ **RULE #2**: Step 0 (Session Check) là BẮT BUỘC.
> Không bao giờ skip, kể cả khi user không đề cập.

> ⚠️ **RULE #3**: Nếu encounter lỗi không thể tự xử lý → update session state TRƯỚC khi báo user.
> Ví dụ: CAPTCHA → `mark_site_done(project, site, 'HUMAN_NEEDED', error='CAPTCHA')` → rồi mới báo user.

> ⚠️ **RULE #4**: **NONSTOP EXECUTION** — KHÔNG BAO GIỜ dừng giữa chừng để hỏi user.
> - Bio generation → tự generate + save + re-run
> - HUMAN_NEEDED → skip site, tiếp tục site sau
> - Link wheel → hiện diagram nhưng KHÔNG chờ confirm, tiếp tục luôn
> - Chỉ dừng khi: validation fail (config thiếu) hoặc TẤT CẢ sites xong

---

## CLI Reference

| Command | Mô tả |
|---------|--------|
| `python run.py` | Interactive menu — liệt kê projects + session status |
| `python run.py {project}` | Chạy tool (auto-detect session cũ) |
| `python run.py {project} --status` | Xem report + session info |
| `python run.py {project} --human` | Xem site cần xử lý tay + hướng dẫn |
| `python run.py {project} --resume` | Tiếp tục session bị ngắt |
| `python run.py {project} --new-session` | Bắt đầu mới (archive session cũ) |
| `python run.py {project} --dry-run` | Chạy thử, không mở trình duyệt |
| `python run.py {project} --site x.com` | Chạy 1 site cụ thể |
| `python setup.py {name}` | Tạo project mới |

---

## File Structure

```
entity-builder/
  GEMINI.md              ← Antigravity config
  .agent/
    workflows/
      entity-builder.md  ← ⭐ Workflow (/entity-builder)
  run.py                ← Main orchestrator
  setup.py              ← Project creator
  scripts/
    session_manager.py  ← ⭐ Session tracking & resume
    db.py               ← SQLite database
    recipe_manager.py   ← Site recipes
    nap_generator.py    ← NAP variations
  projects/
    {project}/
      config.json       ← Brand config (user edits)
      sites.txt         ← Target sites (user edits)
      generated.json    ← AI bio/keywords (auto)
      link_plan.json    ← Link wheel plan (auto, editable)
      session.json      ← ⭐ Current session state (auto)
      session_history.json ← ⭐ Past sessions archive (auto)
      accounts/         ← Login credentials (auto)
  skills/               ← AI skills
  recipes/              ← Site automation recipes
  db/
    entity_builder.db   ← SQLite database file
```
