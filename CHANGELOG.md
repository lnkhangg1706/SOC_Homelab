# Changelog

Mọi thay đổi đáng chú ý của dự án SOC Home Lab đều được ghi nhận tại tệp này.

Định dạng dựa trên [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Phần 1 — Hạ tầng mạng VMware, Base OS 4 VM & pfSense CE 2.9.2:
  - Dựng Base OS sạch cho 4 máy ảo trên VMware Workstation: pfSense CE 2.9.2-RELEASE, AD-Server (Windows Server 2022 Standard Eval), Win11-Endpoint (Windows 11 IoT Enterprise LTSC Eval Build 26100) và Wazuh-SIEM (Ubuntu Server 24.04.5 LTS).
  - Thiết lập phân vùng 3 mạng (WAN VMnet8 NAT, LAN Segment Endpoint 192.168.10.0/24, SOC VMnet1 Host-Only 192.168.100.0/24), tạo Alias RFC1918, tắt Anti-Lockout Rule và áp dụng bộ Firewall Rules cô lập LAN/SOC.
  - Cấu hình Remote Syslog (BSD RFC 3164, UDP 514) đẩy Firewall Events từ cổng SOC về Wazuh-SIEM (192.168.100.10).
  - Xuất bản sao lưu cấu hình đã làm sạch khóa nhạy cảm tại configs/pfsense/config-sanitized.xml và hoàn thiện tài liệu docs/01-pfsense-network.md kèm 13 ảnh chụp bằng chứng thực tế.
- Phần 0 — Khởi tạo Repository độc lập:
  - Khởi tạo Git repository cô lập tại SOC_Homelab kèm .gitignore chặn thông tin nhạy cảm, khóa bí mật, bản xuất cấu hình thô chưa làm sạch và dữ liệu dump/capture.
  - Tạo khung tài liệu tổng quan README.md (9 mục chuẩn), giấy phép LICENSE (MIT) và lịch sử thay đổi CHANGELOG.md.
  - Tạo sơ đồ kiến trúc mạng & luồng telemetry tối giản chuẩn Draw.io (assets/soc-architecture.drawio và assets/soc-architecture.svg).
  - Tạo cây thư mục chuẩn cho docs/, configs/ (pfsense, ad-endpoint, sysmon, wazuh), assets/images/ (01-pfsense, 02-ad-endpoint, 03-wazuh, 04-test-cases) và khuôn mẫu kiểm thử test-cases/_template.md.
