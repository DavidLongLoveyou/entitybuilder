# BMAD Method Workflow Classification

BMAD (Breakthrough Method for Agile AI-Driven Development) là một framework giúp tối ưu hóa quá trình làm việc giữa con người và AI thông qua các workflow có cấu trúc chặt chẽ.

Dưới đây là phân loại chi tiết các workflow của BMAD Method:

## 1. Giai đoạn Phân tích (Analysis)
Dùng để xác định tầm nhìn và nghiên cứu tính khả thi của dự án.
- **research**: Thực hiện nghiên cứu thị trường, kỹ thuật hoặc tên miền để xác thực các giả định.
- **create-product-brief**: Tạo văn bản định hướng chiến lược cho sản phẩm.

## 2. Giai đoạn Lập kế hoạch (Planning)
Chuyển hóa ý tưởng thành các yêu cầu cụ thể.
- **create-prd (Product Requirements Document)**: Định nghĩa chi tiết các tính năng và yêu cầu phi chức năng.
- **create-ux-design**: Thiết kế luồng trải nghiệm người dùng (User Experience).

## 3. Giai đoạn Giải pháp (Solutioning)
Thiết kế kiến trúc và chuẩn bị cho việc triển khai.
- **create-architecture**: Quyết định stack công nghệ, cấu trúc hệ thống và ghi lại ADR (Architectural Decision Records).
- **create-epics-and-stories**: Chia nhỏ PRD thành các Epic và User Story có thể thực hiện được.
- **check-implementation-readiness**: Cổng kiểm soát (gate check) để đảm bảo mọi thứ đã sẵn sàng trước khi bắt đầu code.

## 4. Giai đoạn Thực thi (Implementation)
Chu kỳ phát triển lặp lại (Agile Sprint).
- **sprint-planning**: Khởi tạo và theo dõi trạng thái sprint.
- **create-story / dev-story**: Quy trình triển khai mã nguồn cho từng story cụ thể.
- **code-review**: Đảm bảo chất lượng mã nguồn thông qua kiểm tra chéo.
- **correct-course**: Xử lý các thay đổi đột xuất trong quá trình phát triển.
- **retrospective**: Đúc kết kinh nghiệm sau mỗi giai đoạn hoàn thành.

## 5. Các Workflow Bổ trợ & Nhanh
- **bmad-quick-flow**: Dành cho các tác vụ nhỏ, rõ ràng, giúp bỏ qua các bước phân tích rườm rà.
- **document-project**: Tự động hóa việc tạo tài liệu cho dự án.
- **qa-generate-e2e-tests**: Tạo các bài kiểm tra đầu cuối (End-to-End) để đảm bảo độ ổn định.

## Cấu trúc thư mục sau cài đặt
Sau khi chạy lệnh `npx bmad-method install`, hệ thống sẽ khởi tạo:
- `_bmad/`: Chứa các agent, module (bmm) và cấu hình hệ thống.
- `_bmad-output/`: Nơi lưu trữ các file artifact (PRD, Architecture, Story documents) được tạo ra từ workflow.
- `.claude/` (hoặc tương ứng): Các file hướng dẫn cho AI Agent của bạn.

---
> [!TIP]
> Bạn có thể chạy `/bmad-help` bất cứ lúc nào trong IDE để AI hướng dẫn bước tiếp theo phù hợp với trạng thái hiện tại của dự án.
