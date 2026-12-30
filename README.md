# SOC Home Lab — Môi trường Thực hành SOC L1 (pfSense, Active Directory, Wazuh 5.0.0 & Atomic Red Team)

Dự án xây dựng mô hình Security Operations Center (SOC Tier 1) cô lập trên VMware Workstation, tập trung thực hành từ phân vùng mạng, triển khai miền Active Directory, thu thập nhật ký tập trung trên Wazuh 5.0.0 (Space Standard), tiếp nhận cảnh báo (Alert Triage) cho đến truy vấn và phân tích log chuyên sâu (Log Analysis) theo khung MITRE ATT&CK.

- **Tường lửa & Phân tách mạng**: VMware Workstation (26.0.1) & pfSense CE 2.9.2-RELEASE (WAN / LAN / SOC).
- **Hạ tầng Miền & Endpoint Telemetry**: Windows Server 2022 (AD DS soc.local, GPO SOC-Audit, SACL DCSync), Windows 11 IoT Enterprise LTSC (26100.1742) & Sysmon64 (SwiftOnSecurity schema 4.50, tích hợp Event ID 10 lsass.exe).
- **SIEM Platform**: Wazuh 5.0.0 All-in-One trên Ubuntu Server 24.04.5 LTS (Agent Groups, Wazuh Common Schema, Space Standard Ruleset, Threat Hunting & Explore Discover).
- **Giả lập tấn công**: Bộ công cụ chính thức Red Canary Invoke-AtomicRedTeam.

## 1. Kiến trúc & Luồng dữ liệu

![Sơ đồ kiến trúc SOC Home Lab](assets/soc-architecture.svg)

- **Thu thập Telemetry từ vùng LAN**: Win11-Endpoint (192.168.10.20) và AD-Server (192.168.10.10) đẩy nhật ký Windows Security, System, Application, Sysmon, PowerShell và Windows Defender qua tường lửa pfSense về Wazuh-SIEM (192.168.100.10) qua cổng hợp nhất HTTPS/TCP 1517.
- **Cô lập liên vùng & Nhật ký biên**: pfSense kiểm soát định tuyến Layer 3 giữa LAN và SOC (chỉ mở TCP 1517 về SIEM, chặn truy cập chéo RFC1918), ghi nhận nhật ký mạng trực tiếp tại Status → System Logs → Firewall trên WebGUI.
- **Chuẩn hóa & Điều tra trên SIEM**: Wazuh 5.0.0 chuẩn hóa sự kiện theo Wazuh Common Schema (WCS) vào luồng wazuh-events-v5-* và đối chiếu bộ luật Space Standard mặc định sinh cảnh báo vào wazuh-findings-v5-*; SOC Analyst truy cập Dashboard từ Host PC (192.168.100.2) qua HTTPS 443.

## 2. Quy hoạch Hạ tầng & Phân vùng Mạng

### Thông số 4 máy ảo (Tổng 17 GB / 32 GB RAM Host PC)

| Máy ảo | Hệ điều hành & Phiên bản thực tế | Địa chỉ IP | Tài nguyên | Vai trò chính |
|---|---|---|---|---|
| pfSense | pfSense CE 2.9.2-RELEASE (FreeBSD 16.0) | LAN: 192.168.10.1/24<br>SOC: 192.168.100.1/24 | 1 vCPU, 1 GB RAM, 20 GB Disk | Firewall, Routing L3, NAT, Firewall Logs |
| AD-Server | Windows Server 2022 Standard Eval (20348.587) | 192.168.10.10/24 | 2 vCPU, 4 GB RAM, 50 GB Disk | Domain Controller (soc.local), DNS, GPO SOC-Audit, Sysmon, Wazuh Agent |
| Win11-Endpoint | Windows 11 IoT Enterprise LTSC Eval (26100.1742) | 192.168.10.20/24 | 2 vCPU, 4 GB RAM, 50 GB Disk | Domain Workstation, Sysmon, Wazuh Agent, Atomic Red Team Executor |
| Wazuh-SIEM | Ubuntu Server 24.04.5 LTS (Wazuh v5.0.0) | 192.168.100.10/24 | 4 vCPU, 8 GB RAM, 60 GB Disk | Wazuh 5.0.0 All-in-One (Manager, Indexer, Dashboard) |

### Phân vùng 3 mạng trên VMware & pfSense

| Phân vùng | Kết nối VMware | Dải mạng & Gateway | DHCP | Thành phần kết nối |
|---|---|---|---|---|
| WAN | VMnet8 (VMware NAT) | Nhận DHCP từ VMware NAT | Bật (NAT) | Đường ra Internet cho Lab |
| LAN | LAN Segment: Endpoint | 192.168.10.0/24 (GW: 192.168.10.1) | Tắt | AD-Server (192.168.10.10), Win11-Endpoint (192.168.10.20) |
| SOC | VMnet1 (Host-Only) | 192.168.100.0/24 (GW: 192.168.100.1) | Tắt | Wazuh-SIEM (192.168.100.10), Host PC (192.168.100.2 — không đặt Default GW) |

## 3. Hướng dẫn Triển khai Hạ tầng

1. Phần 1 — Hạ tầng mạng VMware, Base OS 4 VM & pfSense CE 2.9.2: [docs/01-pfsense-network.md](docs/01-pfsense-network.md) — Đã hoàn tất
2. Phần 2 — Active Directory (soc.local), GPO Audit, Endpoint, Sysmon & SACL DCSync: [docs/02-ad-windows-endpoint.md](docs/02-ad-windows-endpoint.md) — Đã hoàn tất
3. Phần 3 — Wazuh 5.0.0 SIEM & Thu thập Log Tập trung từ Windows Agents: [docs/03-wazuh-siem.md](docs/03-wazuh-siem.md) — Đã hoàn tất

## 4. Kịch bản Kiểm thử & Phân tích Log (MITRE ATT&CK)

Các bài kiểm thử sử dụng Atomic Red Team (cài đặt tại test-cases/setup-atomic-red-team.md — [CHƯA KIỂM CHỨNG]) và trình bày theo chuẩn biên bản điều tra SOC L1 tại [test-cases/_template.md](test-cases/_template.md):

| MITRE ID & Kỹ thuật | Nguồn Log & Event ID | Trọng tâm dấu vết phân tích trên Log (SOC L1) | Biên bản & Trạng thái |
|---|---|---|---|
| T1059.001 — PowerShell | PowerShell (4104), Sysmon (1) trên Win11-Endpoint | Cờ mã hóa (-enc, -w hidden), hàm tải/thực thi ẩn (IEX, DownloadString) và nội dung giải mã trong ScriptBlock 4104 | test-cases/T1059.001-powershell.md — [CHƯA KIỂM CHỨNG] |
| T1105 — Ingress Tool Transfer | Sysmon (1, 3, 11) trên Win11-Endpoint | Tiến trình gọi công cụ tải tệp (certutil, Invoke-WebRequest, curl), kết nối mạng ra ngoài (Sysmon 3) và tệp tạo mới (Sysmon 11) | test-cases/T1105-ingress-tool-transfer.md — [CHƯA KIỂM CHỨNG] |
| T1003.001 — LSASS Memory | Sysmon (10) trên Win11-Endpoint | Tiến trình lạ mở TargetImage lsass.exe với quyền đọc bộ nhớ nhạy cảm (GrantedAccess 0x1010, 0x1410, 0x1fffff...), loại trừ MsMpEng.exe | test-cases/T1003.001-lsass-memory.md — [CHƯA KIỂM CHỨNG] |
| T1053.005 — Scheduled Task | Security (4698), Sysmon (1) trên Win11-Endpoint | Lệnh schtasks.exe /create hoặc Register-ScheduledTask (Sysmon 1) và nội dung định nghĩa XML của tác vụ trong Event ID 4698 | test-cases/T1053.005-scheduled-task.md — [CHƯA KIỂM CHỨNG] |
| T1558.003 — Kerberoasting | Security (4769) trên AD-Server | Yêu cầu vé TGS thành công (0x0) nhắm vào SPN tài khoản dịch vụ (svc_sql) dùng mã hóa RC4 yếu (Ticket Encryption Type 0x17/0x18) | test-cases/T1558.003-kerberoasting.md — [CHƯA KIỂM CHỨNG] |
| T1003.006 — DCSync | Security (4662) trên AD-Server | Tài khoản khác AD-Server$ và SYSTEM truy xuất các GUID quyền đồng bộ mở rộng AD (1131f6aa-..., 1131f6ad-..., 89e95b76-...) | test-cases/T1003.006-dcsync.md — [CHƯA KIỂM CHỨNG] |

## 5. Hướng phát triển & Giấy phép

- **Mở rộng kịch bản điều tra**: Bổ sung bài tập phân tích log cho Lateral Movement (RDP T1021.001, SMB T1021.002), Brute Force / Password Spraying (4625, 4771, 4776) và Persistence trên Windows.
- **Chuẩn hóa Playbook Triage**: Tổng hợp baseline hành vi nền hợp lệ của Windows 11 và Windows Server 2022 giúp rút ngắn thời gian loại trừ cảnh báo giả (False Positive).
- **Chuyển tiếp kỹ năng lên SOC L2**: Tích hợp đẩy log tường lửa pfSense (Remote Syslog + Custom Decoder) về SIEM và nghiên cứu viết luật phát hiện tùy chỉnh (Detection Engineering).
- **Lưu ý & Giấy phép**: Dự án chỉ phục vụ học tập Blue Team / SOC L1 trong môi trường Lab cô lập (không áp dụng nguyên trạng cấu hình thử nghiệm lên Production). Phát hành dưới giấy phép [MIT License](LICENSE) — xem lịch sử cập nhật tại [CHANGELOG.md](CHANGELOG.md).
