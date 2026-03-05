---
description: 'Scout a website — open browser, analyze DOM, test interactions, generate recipes + content, save to DB. Run with /scout <site_url> or /scout (batch all unscouted)'
---

// turbo-all

# Scout Workflow — Entity Builder V2

> Phân tích website, tạo recipe tự động, gen sẵn content vào DB.
> User cùng Antigravity mở browser → cào DOM → test → lưu data.

---

## Prerequisites

Trước khi chạy scout, cần có project đã setup:
- Project config tại `projects/{project_name}/config.json` (brand_name, niche, money_site, gmail)
- NAP data tại `projects/{project_name}/nap_variations.json`
- Skills: `skills/entity-profile-generator/SKILL.md` và `skills/entity-content-writer/SKILL.md`

---

## Step 1: Xác định site(s) cần scout

### Mode A: Batch — `/scout` (không argument)
1. Phát hiện project đang active (từ `projects/` folder — nếu nhiều project thì hỏi David chọn)
2. Load `projects/{project_name}/sites.txt`
3. Chạy `python scripts/scout_utils.py unscouted --project {project_name}` để lấy danh sách unscouted sites
4. Scout tuần tự tất cả unscouted sites: `[1/{total}] Scouting quora.com...`
5. Sau mỗi site → in report → chuyển site tiếp theo (NONSTOP)

### Mode B: Single — `/scout quora.com`
1. Scout 1 site duy nhất được chỉ định

---

**Với cả 2 mode**: Load project config từ `projects/{project_name}/config.json` để lấy:
- `brand_name`, `niche`, `money_site`, `gmail`
- NAP data

---

## Step 2: Mở Browser → Navigate

1. Mở browser (Antigravity browser_subagent)
2. Navigate tới `https://{site_domain}`
3. Screenshot trang chủ

**Output bước này**: Ghi nhận homepage URL + tên trang + mô tả ngắn.

---

## Step 3: Scout Module REGISTER

Tìm và phân tích trang đăng ký:

1. Tìm link đăng ký: `/register`, `/signup`, `/join`, hoặc "Sign Up" button
2. Navigate đến trang đăng ký
3. **Phân tích DOM**:
   - Form fields: tên, type, placeholder, required?
   - OAuth buttons: Google, Facebook, Apple, GitHub
   - CAPTCHA: loại gì? (none, reCAPTCHA, hCaptcha, text)
   - Email verification yêu cầu không?
   - Phone verification? → Nếu có → ghi nhận `HUMAN_NEEDED`
4. **Test thử**: Click vào Google OAuth → quan sát flow (popup hay redirect?)
5. Screenshot kết quả

**⚠️ Nếu CAPTCHA xuất hiện**: Thử giải 2 lần. Không được → ghi `captcha_type` vào recipe, đánh dấu `HUMAN_NEEDED`, TIẾP TỤC module tiếp theo.

**Output**: JSON cho module `register`:
```json
{
  "url": "https://site.com/signup",
  "method": "google_oauth",
  "captcha": "none|recaptcha|hcaptcha|text",
  "email_verify": true,
  "phone_verify": false,
  "steps": [
    {"action": "goto", "url": "/signup"},
    {"action": "click", "selector": "button.google-sign-in"}
  ]
}
```

---

## Step 4: Scout Module LOGIN WITH

1. Tìm trang login: `/login`, `/signin`
2. Xác định phương thức login:
   - Google OAuth flow: popup hay redirect?
   - Email + password
   - Magic link?
3. **Giữ nguyên logic từ run.py**: Google OAuth preferred, popup window handling
4. Test login flow → screenshot

**Output**: JSON cho module `login_with`

---

## Step 5: Scout Module EDIT PROFILE

1. Sau khi login → navigate tới profile/settings
2. **Phân tích tất cả fields** có thể điền:
   - Display name: selector, max length
   - Bio/About: selector, max length, HTML cho phép?
   - Website/URL: selector, clickable? dofollow?
   - Social links: bao nhiêu slots? format?
   - Location: free text hay dropdown?
   - Cover/banner image?
3. **Avatar**: Ghi nhận có mandatory không. Nếu có → dùng avatar từ `projects/{brand}/avatar.png` (400×400px professional)
4. Screenshot trang profile sau khi điền

**⚠️ Nếu không chắc field nào**: Báo user — "Không rõ field này dùng cho gì, David hãy hướng dẫn"

**Output**: JSON cho module `edit_profile` với chi tiết tất cả fields

---

## Step 6: Scout Module POST

1. Kiểm tra site có hỗ trợ đăng bài không (blog, article, question, pin, status)
2. Nếu KHÔNG hỗ trợ → `"post": null` và bỏ qua
3. Nếu CÓ:
   - **Cào danh sách categories/topics** của site
   - So sánh với brand niche → chọn categories phù hợp
   - Editor type: rich text, markdown, plain text?
   - Link trong content: clickable? dofollow? nofollow?
   - Tags/labels: hỗ trợ không?
   - Min/max content length?
   - Moderation: auto-publish hay chờ duyệt?
4. Screenshot editor

**Output**: JSON cho module `post` bao gồm `categories`, `niche_match`

---

## Step 7: Scout Module COMMENT

1. Kiểm tra site có hỗ trợ comment/reply không
2. Nếu KHÔNG → `"comment": null` và bỏ qua
3. Nếu CÓ:
   - Comment format: text, rich text, markdown?
   - Reply/nested? Hỗ trợ reply trực tiếp?
   - Link cho phép trong comment?
   - **Anti-spam**: Cooldown, min karma, new account limit?
   - **Giới hạn**: 1 comment / 1 thread / 1 forum
4. **ĐỌC 1 thread/post mẫu** → hiểu ngữ cảnh (chủ đề, tone, ý chính)
5. **KHÔNG LƯU raw content** — chỉ ghi ngữ cảnh tóm tắt

**Output**: JSON cho module `comment` + context notes

---

## Step 8: Scout Module INTERACT

1. Kiểm tra các tương tác organic:
   - Upvote/Like: selector, toggle hay 1-click?
   - Share: method (copy link, repost)?
   - Follow user/topic: selector
   - Bookmark/Save: selector
   - React types (like, love, etc.)
2. Ghi nhận selectors

**Output**: JSON cho module `interact`

---

## Step 9: Pre-Generate Content

Dùng thông tin project (brand_name, niche, money_site, NAP) + kết quả scout:

### 9.1: Generate Bio Variants
Sử dụng `skills/entity-profile-generator/SKILL.md`:
- Input: brand_name, niche, tagline, money_site, NAP
- Output: bio_short (≤160 chars), bio_medium (≤500 chars), bio_long (≤1000 chars)
- Output: niche_keywords, entity_descriptors, content_angles

### 9.2: Generate Blog Post (nếu site hỗ trợ POST)
Sử dụng `skills/entity-content-writer/SKILL.md`:
- Input: niche topic (từ categories match), brand, money_site, anchor text
- Output: Blog post 600-800 words
- Anchor text rotation: 70% branded, 20% naked URL, 10% contextual

### 9.3: Generate Comment Content (nếu site hỗ trợ COMMENT)
Sử dụng `skills/entity-content-writer/SKILL.md`:
- Input: thread context summary + brand info
- Output: 3 comment variations (50-100 words mỗi cái)
- **Anti-spam**: Không quá promotional, value-first
- Link chèn: chỉ 1/5 comments có link (80% pure organic)

---

## Step 10: Save to Database

Chạy lệnh Python save tất cả data:

```bash
python scripts/scout_utils.py save --project {project_name} --site {site_domain} --recipe recipe.json --content content.json
```

Hoặc agent tự gọi:
```python
from scripts.scout_utils import save_scout_result
save_scout_result(
    project_name="{project_name}",
    site_name="{site_domain}",
    recipe_json=recipe_data,
    generated_content=content_list,
    capabilities=["profile", "bio", "website_link", "blog", "comments"]
)
```

---

## Step 11: Report kết quả

In báo cáo tóm tắt:

```
✅ SCOUT COMPLETE: {site_domain}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Modules:
  ✅ REGISTER — google_oauth, no captcha
  ✅ LOGIN WITH — google popup
  ✅ EDIT PROFILE — bio(300), website(clickable), 3 social slots
  ✅ POST — blog, rich text, [Tech, Business] categories
  ⚠️ COMMENT — text only, no links, needs 5 karma
  ✅ INTERACT — upvote, follow, bookmark

Content Generated:
  📝 Bio: short (155 chars), medium (420 chars), long (890 chars)
  📄 Blog post: 750 words on "{niche topic}"
  💬 Comments: 3 variations ready

Saved: recipe → DB | content → generated_content table
```

### Batch mode: Lặp lại Step 2-11 cho site tiếp theo

Nếu đang ở batch mode (`/scout` không argument):
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BATCH PROGRESS: [3/15] sites completed
  ✅ quora.com — done
  ✅ blogger.com — done
  ✅ about.me — done
  ⏳ Next: medium.com...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

→ Continue Step 2 cho site tiếp theo. NONSTOP.

---

## ⚠️ NONSTOP Rules

1. **CAPTCHA fail 2 lần** → ghi HUMAN_NEEDED → tiếp tục module tiếp theo, KHÔNG DỪNG
2. **Không chắc về field/element** → hỏi David hướng dẫn → chờ answer → tiếp tục
3. **Site error / timeout** → ghi note → bỏ qua site → chuyển site tiếp theo
4. **Mọi kết quả** (success/fail/human_needed) đều được ghi vào DB
