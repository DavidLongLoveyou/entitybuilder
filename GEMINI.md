---
trigger: always_on
---

# Entity Builder — Antigravity Config

## Quy Tắc

1. **NONSTOP EXECUTION** — Không dừng giữa chừng để hỏi user. Tự generate, save, re-run.
2. **Session Tracking** — Luôn update session state sau mỗi bước.
3. **Tab Management** — Giữ tối đa 15 tab. Đóng tab cũ nhất khi đạt giới hạn.
4. **HUMAN_NEEDED = SKIP** — Gặp CAPTCHA/SMS → bỏ qua, tiếp tục site sau.

## Workflow Chính

- `/entity-builder` → Chạy workflow tại `.agent/workflows/entity-builder.md`
- `/bmad` → Chạy workflow tại `.agent/workflows/bmad.md` - Framework BMAD Method (Phân tích, Thiết kế, Thực thi Agile)

## Thư Mục Quan Trọng

| Path | Mô tả |
|------|-------|
| `run.py` | Main orchestrator |
| `setup.py` | Tạo project mới |
| `scripts/` | Core modules (db, session, link_wheel...) |
| `projects/` | Dữ liệu từng brand |
| `skills/` | AI skills (bio generator...) |
| `data/sites_db.json` | Database khả năng từng website |
