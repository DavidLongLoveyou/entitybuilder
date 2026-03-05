---
description: Framework BMAD Method (Breakthrough Method for Agile AI-Driven Development) — Phân tích, Thiết kế, Thực thi Agile.
---

# BMAD Method — Main Hub

// turbo-all

BMAD (Breakthrough Method for Agile AI-Driven Development) là một framework giúp tối ưu hóa quá trình làm việc giữa con người và AI thông qua các workflow có cấu trúc chặt chẽ.

## 1. Giai đoạn Phân tích (Analysis)
Dùng để xác định tầm nhìn và nghiên cứu tính khả thi của dự án.
- `/bmad research`: Thực hiện nghiên cứu thị trường, kỹ thuật hoặc tên miền để xác thực các giả định.
- `/bmad create-product-brief`: Tạo văn bản định hướng chiến lược cho sản phẩm.

## 2. Giai đoạn Lập kế hoạch (Planning)
Chuyển hóa ý tưởng thành các yêu cầu cụ thể.
- `/bmad create-prd (Product Requirements Document)`: Định nghĩa chi tiết các tính năng và yêu cầu phi chức năng.
- `/bmad create-ux-design`: Thiết kế luồng trải nghiệm người dùng (User Experience).

## 3. Giai đoạn Giải pháp (Solutioning)
Thiết kế kiến trúc và chuẩn bị cho việc triển khai.
- `/bmad create-architecture`: Quyết định stack công nghệ, cấu trúc hệ thống và ghi lại ADR (Architectural Decision Records).
- `/bmad create-epics-and-stories`: Chia nhỏ PRD thành các Epic và User Story có thể thực hiện được.
- `/bmad check-implementation-readiness`: Cổng kiểm soát (gate check) để đảm bảo mọi thứ đã sẵn sàng trước khi bắt đầu code.

## 4. Giai đoạn Thực thi (Implementation)
Chu kỳ phát triển lặp lại (Agile Sprint).
- `/bmad sprint-planning`: Khởi tạo và theo dõi trạng thái sprint.
- `/bmad create-story / dev-story`: Quy trình triển khai mã nguồn cho từng story cụ thể.
- `/bmad code-review`: Đảm bảo chất lượng mã nguồn thông qua kiểm tra chéo.
- `/bmad correct-course`: Xử lý các thay đổi đột xuất trong quá trình phát triển.
- `/bmad retrospective`: Đúc kết kinh nghiệm sau mỗi giai đoạn hoàn thành.

## 5. Các Workflow Bổ trợ & Nhanh
- `/bmad bmad-quick-flow`: Dành cho các tác vụ nhỏ, rõ ràng, giúp bỏ qua các bước phân tích rườm rà.
- `/bmad document-project`: Tự động hóa việc tạo tài liệu cho dự án.
- `/bmad qa-generate-e2e-tests`: Tạo các bài kiểm tra đầu cuối (End-to-End) để đảm bảo độ ổn định.

---
> [!TIP]
> Bạn có thể chạy `/bmad-help` bất cứ lúc nào trong IDE để AI hướng dẫn bước tiếp theo phù hợp với trạng thái hiện tại của dự án.

## Hướng dẫn Vận hành cho Antigravity Agent:
1. Khi user gọi `/bmad <subcommand>`, hãy đọc các file tương ứng trong thư mục `f:\entitybuilder\bmad\_bmad\core\workflows\` để biết các step cụ thể.
2. Luôn ghi nhận kết quả đầu ra vào thư mục `f:\entitybuilder\bmad\_bmad-output/`.
3. Nếu chưa biết stage hiện tại của dự án, hãy đọc `f:\entitybuilder\bmad\BMAD_Workflows.md` và đề xuất task tiếp theo.
