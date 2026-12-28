# Changelog

Mọi thay đổi đáng chú ý của dự án SOC Home Lab đều được ghi nhận tại tệp này.

Định dạng dựa trên [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Bổ sung luật tách biệt configs/wazuh/sigma-rules/t1053-005-scheduled-task-sysmon.yml bắt hành vi tạo Scheduled Task qua tiến trình Sysmon Event ID 1 (nâng tổng bộ luật lên 7 Custom Sigma Rules phủ 6 kỹ thuật MITRE ATT&CK).
- Bổ sung script kiểm tra tĩnh scripts/validate_rules.py (kiểm chứng cấu trúc YAML, UUID, trường WCS được đánh chỉ mục, modifier hợp lệ của Wazuh 5.0 và cú pháp XML/JSON cấu hình) kèm workflow CI .github/workflows/validate.yml.

### Changed
- Mở rộng cấu hình FIM thời gian thực cho C:\Windows\System32\Tasks và giám sát Registry Run/RunOnce theo từng người dùng (HKEY_USERS\*) trong configs/wazuh/ossec-sanitized.conf và docs/03-wazuh-siem.md.
- Tinh chỉnh độ chính xác và giảm cảnh báo giả cho bộ Sigma Rules trong configs/wazuh/sigma-rules/:
  - t1003-001-lsass-memory.yml: siết điều kiện TargetImage lsass.exe kèm danh sách mã quyền GrantedAccess nhạy cảm và chỉ loại trừ đúng đường dẫn gốc của Windows Defender MsMpEng.exe.
  - t1558-003-kerberoasting.yml: đối chiếu chính xác trường Ticket Encryption Type (0x17, 0x18) và Failure Code (0x0) trên Event ID 4769, tránh khớp nhầm chuỗi hex tự do.
  - t1059-001-powershell.yml: tách khoảng trắng cho các cờ mã hóa (-e , -ec , -enc , -EncodedCommand ) kết hợp modifier windash tránh bắt nhầm tham số lành tính -Encoding, bổ sung biến thể |iex.
  - t1053-005-scheduled-task.yml: tách riêng nhánh Windows Security Event ID 4698 và hạ mức cảnh báo xuống medium.
  - t1003-006-dcsync.yml: thay bộ lọc loại trừ toàn bộ tài khoản máy ($) bằng loại trừ đích danh tài khoản máy của Domain Controller (AD-Server$) và SYSTEM.
  - t1105-ingress-tool-transfer.yml: tách điều kiện tạo tệp của PowerShell khỏi thư mục tạm người dùng để tránh nhiễu khi nạp module cục bộ và bổ sung lệnh tắt curl, iwr.
- Chuẩn hóa khuôn mẫu biên bản kiểm thử test-cases/_template.md theo kiến trúc Wazuh 5.0.0 Security Analytics (bổ sung hạng mục kiểm chứng mẫu lành tính Benign Check và luồng wazuh-findings-v5-*).
- Đồng bộ kiến trúc Lab và tài liệu tường lửa sang Wazuh 5.0.0:
  - Cập nhật quy hoạch Firewall Rules tab LAN trên pfSense: bỏ 2 rule TCP 1514 và 1515, thay bằng 1 rule Pass TCP 1517 từ LAN subnets tới Wazuh-SIEM (192.168.100.10) đặt trên rule Block RFC1918.
  - Cập nhật sơ đồ kiến trúc (assets/soc-architecture.drawio, assets/soc-architecture.svg) và tài liệu (docs/01-pfsense-network.md, README.md) theo kiến trúc Wazuh 5.0.0 (cổng Agent HTTPS/TCP 1517, tiếp nhận Syslog UDP 514 qua rsyslog + Wazuh Agent nội bộ, Data Streams wazuh-events-v5-* và Security Analytics Sigma Detectors).

### Added
- Phần 3 — Wazuh 5.0.0 SIEM, OpenSearch ISM, Agents, rsyslog & 6 Sigma Rules:
  - Triển khai Wazuh 5.0.0 All-in-One trên Wazuh-SIEM (192.168.100.10), đồng bộ múi giờ Asia/Ho_Chi_Minh, tối ưu JVM Heap 2g trên VM 8 GB RAM và khóa cứng phiên bản gói bằng apt-mark hold.
  - Cấu hình và áp dụng chính sách vòng đời dữ liệu configs/wazuh/ism-retention-policy.json (stream-events-policy) lưu trữ 21 ngày (1d rollover + 20d delete) cho các chỉ mục nền .ds-wazuh-events-v5-*.
  - Cài đặt Wazuh Agent 5.0.0 kết nối cổng 1517/TCP cho AD-Server và Win11-Endpoint, quản lý cấu hình tập trung qua Agent Groups (windows-endpoints và ad-dc) thu thập Sysmon, PowerShell, Windows Defender, Directory Service trên DC, FIM thời gian thực và Registry Run/RunOnce không trùng kênh Security (tham chiếu tại configs/wazuh/ossec-sanitized.conf).
  - Triển khai configs/wazuh/rsyslog-pfsense.conf tiếp nhận Syslog UDP 514 định dạng BSD truyền thống chỉ từ 192.168.100.1, đọc qua nhóm pfsense-syslog trên Local Agent và bật Index unclassified events đưa vào luồng wazuh-events-v5-unclassified.
  - Xác minh FIM Inventory, Vulnerability Detection, CIS SCA và kích hoạt bộ 6 Custom Sigma Rules chuẩn Wazuh 5.0 WCS tại configs/wazuh/sigma-rules/ gắn với Detector windows-soc-detector, hoàn thiện tài liệu docs/03-wazuh-siem.md kèm 24 ảnh chụp thực tế.
- Phần 2 — Active Directory, GPO Audit, Windows 11 Endpoint, Sysmon & SACL DCSync:
  - Nâng cấp AD-Server (192.168.10.10) lên Domain Controller cho miền soc.local, cấu hình DNS Forwarder (8.8.8.8), đồng bộ NTP (pool.ntp.org), tạo tài khoản user01 và svc_sql (gắn SPN MSSQLSvc/ad-server.soc.local:1433).
  - Thiết lập và xuất bản sao lưu GPO SOC-Audit tại configs/ad-endpoint/gpo-soc-audit/ (bật Force Audit Subcategory, 12 mục Advanced Audit Policy, Process Creation CommandLine, PowerShell Module & Script Block Logging 4103/4104) và cấu hình Auditing Entry cho DCSync trên soc.local.
  - Cấu hình Win11-Endpoint (192.168.10.20) gia nhập miền soc.local, xác thực đăng nhập SOC\user01.
  - Triển khai Sysmon64 trên cả AD-Server và Win11-Endpoint với bộ cấu hình configs/sysmon/sysmonconfig-export.xml (SwiftOnSecurity commit 1836897f hợp nhất Event ID 10 theo dõi lsass.exe) và hoàn thiện tài liệu docs/02-ad-windows-endpoint.md kèm 33 ảnh chụp thực tế.
- Phần 1 — Hạ tầng mạng VMware, Base OS 4 VM & pfSense CE 2.9.2:
  - Dựng Base OS sạch cho 4 máy ảo trên VMware Workstation: pfSense CE 2.9.2-RELEASE, AD-Server (Windows Server 2022 Standard Eval), Win11-Endpoint (Windows 11 IoT Enterprise LTSC Eval Build 26100) và Wazuh-SIEM (Ubuntu Server 24.04.5 LTS).
  - Thiết lập phân vùng 3 mạng (WAN VMnet8 NAT, LAN Segment Endpoint 192.168.10.0/24, SOC VMnet1 Host-Only 192.168.100.0/24), tạo Alias RFC1918, tắt Anti-Lockout Rule và áp dụng bộ Firewall Rules cô lập LAN/SOC.
  - Cấu hình Remote Syslog (BSD RFC 3164, UDP 514) đẩy Firewall Events từ cổng SOC về Wazuh-SIEM (192.168.100.10).
  - Xuất bản sao lưu cấu hình đã làm sạch khóa nhạy cảm tại configs/pfsense/config-sanitized.xml và hoàn thiện tài liệu docs/01-pfsense-network.md kèm 13 ảnh chụp bằng chứng thực tế.
- Phần 0 — Khởi tạo cấu trúc dự án SOC Home Lab:
  - Tạo khung tài liệu tổng quan README.md (9 mục chuẩn), giấy phép LICENSE (MIT) và lịch sử thay đổi CHANGELOG.md.
  - Tạo sơ đồ kiến trúc mạng & luồng telemetry tối giản chuẩn Draw.io (assets/soc-architecture.drawio và assets/soc-architecture.svg).
  - Tạo cây thư mục chuẩn cho docs/, configs/ (pfsense, ad-endpoint, sysmon, wazuh), assets/images/ (01-pfsense, 02-ad-endpoint, 03-wazuh, 04-test-cases) và khuôn mẫu kiểm thử test-cases/_template.md.
