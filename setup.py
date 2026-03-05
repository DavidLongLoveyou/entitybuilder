"""
🏗️ Entity Builder — Project Setup
===================================
Tạo project mới với template files.
Chạy: python setup.py <tên-project>
Ví dụ: python setup.py propmason

User chỉ cần edit 2 files sau khi chạy:
  1. config.json — Thông tin brand
  2. sites.txt  — Danh sách website mục tiêu
"""
import json
import os
import re
import sys


# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECTS_DIR = os.path.join(BASE_DIR, 'projects')


def slugify(text):
    """Turn brand name into safe folder name: 'My Brand 2025' → 'my-brand-2025'"""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    return text


CONFIG_TEMPLATE = {
    "brand_name": "TÊN THƯƠNG HIỆU",
    "tagline": "",
    "niche": "NGÁCH KINH DOANH",
    "money_site": "https://your-website.com",
    "nap": {
        "name": "TÊN HIỂN THỊ",
        "address": "",
        "phone": "",
        "email": ""
    },
    "gmail": {
        "address": "your-email@gmail.com",
        "password": "MẬT KHẨU GMAIL"
    },
    "bio_mode": "ai"
}

SITES_TEMPLATE = """# ==========================================
# DANH SÁCH WEBSITE MỤC TIÊU
# ==========================================
# Mỗi dòng 1 website (domain only, không cần https://)
# Dòng bắt đầu bằng # là comment — sẽ bị bỏ qua
# Xóa # ở đầu dòng để kích hoạt website
#
# 📝 HƯỚNG DẪN:
#   - Thêm website mới: gõ domain vào dòng mới
#   - Tắt website: thêm # ở đầu dòng
#   - Xóa website: xóa cả dòng
# ==========================================

# --- Blog Platforms ---
blogger.com
wordpress.com
# medium.com
# tumblr.com

# --- Q&A / Community ---
quora.com

# --- Profile Sites ---
about.me
# gravatar.com
# linktree

# --- Social ---
# pinterest.com
# reddit.com

# --- Business ---
# crunchbase.com
# f6s.com
"""

README_TEMPLATE = """# 📘 {brand} — Entity Builder Project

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
Hoặc: `python run.py {slug}`

### Lệnh hữu ích

| Lệnh | Mô tả |
|-------|-------|
| `python run.py {slug}` | Chạy tool |
| `python run.py {slug} --status` | Xem trạng thái |
| `python run.py {slug} --dry-run` | Chạy thử, không mở trình duyệt |
| `python run.py {slug} --site quora.com` | Chạy 1 site cụ thể |
"""


def parse_sites_file(filepath):
    """Parse sites.txt: skip comments and empty lines"""
    sites = []
    if not os.path.exists(filepath):
        return sites
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                sites.append(line)
    return sites


def create_project(project_slug):
    """Create project folder with template files"""
    project_dir = os.path.join(PROJECTS_DIR, project_slug)

    # Create directories
    os.makedirs(os.path.join(project_dir, 'accounts'), exist_ok=True)
    os.makedirs(os.path.join(project_dir, 'content'), exist_ok=True)

    config_path = os.path.join(project_dir, 'config.json')
    sites_path = os.path.join(project_dir, 'sites.txt')
    readme_path = os.path.join(project_dir, 'README.md')

    # Check if already exists
    if os.path.exists(config_path):
        print(f"\n  ⚠️  Project '{project_slug}' đã tồn tại tại: {project_dir}")
        print(f"  📄 config.json: {config_path}")
        print(f"  📋 sites.txt:   {sites_path}")
        print(f"\n  Chỉnh sửa các file trên rồi chạy: /entity-builder")
        return project_dir

    # Write config template
    config = CONFIG_TEMPLATE.copy()
    brand_name = project_slug.replace('-', ' ').title()
    config['brand_name'] = brand_name
    config['nap'] = CONFIG_TEMPLATE['nap'].copy()
    config['nap']['name'] = brand_name

    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    # Write sites template
    with open(sites_path, 'w', encoding='utf-8') as f:
        f.write(SITES_TEMPLATE)

    # Write README
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(README_TEMPLATE.format(brand=brand_name, slug=project_slug))

    # Print success
    print(f"\n{'='*55}")
    print(f"  ✅  PROJECT '{project_slug.upper()}' ĐÃ TẠO!")
    print(f"{'='*55}")
    print(f"""
  📁 Thư mục: {project_dir}

  ⏩ BƯỚC TIẾP THEO — Edit 2 file:

  1️⃣  config.json → Điền brand, gmail, website
  2️⃣  sites.txt   → Bỏ # cho site muốn chạy

  📘 Xem README.md để biết ý nghĩa từng field.

  🚀 SAU KHI EDIT XONG:
     Gõ /entity-builder    (trong Antigravity)
     Hoặc: python run.py {project_slug}
""")
    print(f"{'='*55}")

    return project_dir


def validate_config(config):
    """Validate config has required fields filled in — returns list of (error, fix_hint)"""
    errors = []

    if not config.get('brand_name') or config['brand_name'] == CONFIG_TEMPLATE['brand_name']:
        errors.append(("brand_name chưa được điền", 'Mở config.json → sửa "brand_name": "Tên Brand Của Bạn"'))

    if not config.get('niche') or config['niche'] == CONFIG_TEMPLATE['niche']:
        errors.append(("niche chưa được điền", 'Mở config.json → sửa "niche": "từ khóa ngách, ví dụ: prop trading"'))

    if not config.get('money_site') or config['money_site'] == CONFIG_TEMPLATE['money_site']:
        errors.append(("money_site chưa được điền", 'Mở config.json → sửa "money_site": "https://your-site.com"'))

    gmail = config.get('gmail', {})
    if not gmail.get('address') or gmail['address'] == CONFIG_TEMPLATE['gmail']['address']:
        errors.append(("gmail.address chưa được điền", 'Mở config.json → sửa "address": "your@gmail.com"'))

    if not gmail.get('password') or gmail['password'] == CONFIG_TEMPLATE['gmail']['password']:
        errors.append(("gmail.password chưa được điền", 'Mở config.json → sửa "password": "mật khẩu đăng nhập Gmail"'))



    return errors


def main():
    if len(sys.argv) < 2:
        print("\n  🏗️  Entity Builder — Project Setup")
        print("  ===================================")
        print("\n  Cách dùng: python setup.py <tên-project>")
        print("  Ví dụ:     python setup.py propmason")
        print("             python setup.py vinamilk")
        print("             python setup.py my-brand")
        print()

        # List existing projects
        if os.path.exists(PROJECTS_DIR):
            projects = [d for d in os.listdir(PROJECTS_DIR)
                       if os.path.isdir(os.path.join(PROJECTS_DIR, d))]
            if projects:
                print(f"  📁 Projects hiện có: {', '.join(projects)}")
        sys.exit(1)

    project_slug = slugify(sys.argv[1])
    create_project(project_slug)


if __name__ == "__main__":
    main()
