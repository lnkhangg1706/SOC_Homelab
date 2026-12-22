# Changelog

Mọi thay đổi đáng chú ý của dự án **SOC Home Lab** đều được ghi nhận tại tệp này.

Định dạng dựa trên [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Phần 0 — Khởi tạo Repository độc lập:**
  - Khởi tạo Git repository cô lập tại `SOC_Homelab` kèm `.gitignore` chặn thông tin nhạy cảm, khóa bí mật, bản xuất cấu hình thô chưa làm sạch và dữ liệu dump/capture.
  - Tạo khung tài liệu tổng quan `README.md` (9 mục chuẩn), giấy phép `LICENSE` (MIT) và lịch sử thay đổi `CHANGELOG.md`.
  - Tạo sơ đồ kiến trúc mạng & luồng telemetry tối giản chuẩn Draw.io (`assets/soc-architecture.drawio` và `assets/soc-architecture.svg`).
  - Tạo cây thư mục chuẩn cho `docs/`, `configs/` (`pfsense`, `ad-endpoint`, `sysmon`, `wazuh`), `assets/images/` (`01-pfsense`, `02-ad-endpoint`, `03-wazuh`, `04-test-cases`) và khuôn mẫu kiểm thử `test-cases/_template.md`.
