# SOC Home Lab — Môi trường Thực hành SOC L1 (pfSense, Active Directory, Wazuh 4.14.x & Atomic Red Team)

> **Trạng thái dự án hiện tại:** Đã khởi tạo cấu trúc Repository (**Phần 0**). Toàn bộ hạ tầng máy ảo, cấu hình dịch vụ, thu thập telemetry và kịch bản kiểm thử MITRE ATT&CK hiện ở trạng thái `[CHƯA KIỂM CHỨNG]` cho đến khi hoàn tất triển khai và vượt qua Gate Check thực tế ở các Phần 1–4.

---

## 1. Giới thiệu mô hình

**SOC Home Lab** là dự án xây dựng môi trường Security Operations Center (SOC Tier 1) cô lập trên nền **VMware Workstation**, phục vụ thực hành trọn vẹn quy trình từ thiết kế phân vùng mạng, dựng hạ tầng Windows Domain, thu thập và chuẩn hóa nhật ký tập trung, viết luật phát hiện (Detection Engineering) cho đến kiểm thử tấn công giả lập End-to-End theo khung **MITRE ATT&CK**.

### Danh sách 4 máy ảo (VM) trong Lab
1. **`pfSense`**: Tường lửa biên & định tuyến phân vùng mạng (`WAN` / `LAN` / `SOC`), xuất nhật ký firewall qua Remote Syslog.
2. **`AD-Server`**: Windows Server 2022 đóng vai trò Domain Controller cho miền `soc.local`, DNS Server, quản lý Group Policy kiểm toán (`SOC-Audit`) và cấu hình SACL phát hiện DCSync.
3. **`Win11-Endpoint`**: Máy trạm Windows 11 gia nhập miền `soc.local`, đóng vai trò đối tượng giám sát đầu cuối và máy thực thi các bài kiểm thử Atomic Red Team.
4. **`Wazuh-SIEM`**: Máy chủ Ubuntu Server triển khai Wazuh `4.14.x` All-in-One (Wazuh Manager, Wazuh Indexer, Wazuh Dashboard).

### Công nghệ cốt lõi
- **Ảo hóa & Phân tách mạng:** VMware Workstation (`VMnet8` NAT, `VMnet1` Host-Only, LAN Segment `Endpoint`).
- **Firewall & Segmentation:** `pfSense CE 2.9.2`.
- **Identity & Endpoint Telemetry:** Active Directory Domain Services (`soc.local`), Windows Advanced Audit Policy (`SOC-Audit`), PowerShell Script Block/Module Logging, Sysinternals `Sysmon64` (`SwiftOnSecurity/sysmon-config`), Directory Service Replication SACL.
- **SIEM / XDR:** `Wazuh 4.14.x` (Log Collection, FIM, Registry Monitoring, Vulnerability Detection, CIS SCA, OpenSearch 2.x ISM Retention 21 ngày, Custom XML Decoders & Rules).
- **Adversary Emulation:** `Invoke-AtomicRedTeam` chính thức (không triển khai SOAR, không dùng máy Kali rời, không dùng script tấn công tự viết).

---

## 2. Kiến trúc & Sơ đồ hoạt động

![Sơ đồ kiến trúc SOC Home Lab](assets/soc-architecture.svg)

### Luồng hoạt động chính
1. **`Win11-Endpoint` (`192.168.10.20`)** thu thập Windows Event Log (`Security`), Sysmon (`Microsoft-Windows-Sysmon/Operational`), PowerShell (`Microsoft-Windows-PowerShell/Operational`), Windows Defender, File Integrity Monitoring (FIM) và Registry Monitoring, gửi qua tường lửa `pfSense` tới **`Wazuh-SIEM` (`192.168.100.10`)** bằng giao thức **TCP `1514`** (sau khi đăng ký Agent qua **TCP `1515`**).
2. **`AD-Server` (`192.168.10.10`)** thu thập nhật ký `Security` (bao gồm Kerberos `4769`, Directory Service Access `4662`), `Directory Service`, Sysmon, PowerShell, FIM và Registry, gửi tới **`Wazuh-SIEM` (`192.168.100.10`)** qua **TCP `1514`**.
3. **`pfSense` (`192.168.100.1`)** đẩy nhật ký Firewall Events (`filterlog`) trực tiếp từ interface `SOC` tới **`Wazuh-SIEM` (`192.168.100.10`)** qua giao thức **Syslog UDP `514`**.
4. **Wazuh Manager** giải mã sự kiện (Decoders), đối chiếu với hệ thống luật mặc định và **6 Custom Detection Rules** (`100101`–`100106`), sau đó lập chỉ mục cảnh báo vào **Wazuh Indexer** (kèm chính sách ISM tự động xóa index `wazuh-alerts-*` sau 21 ngày).
5. **SOC Analyst** sử dụng trình duyệt từ **`Host PC` (`192.168.100.2`)** truy cập **Wazuh Dashboard** qua `https://192.168.100.10` (`TCP 443`) và quản trị WebGUI `pfSense` qua `https://192.168.100.1` (`TCP 443`).

---

## 3. Quy hoạch hạ tầng & Mạng

### 3.1. Bảng thông số tài nguyên 4 VM (Tổng 17 GB / 32 GB RAM vật lý Host)

| VM | Hệ điều hành mục tiêu | Địa chỉ IP | vCPU | RAM | Disk | Vai trò chính |
|---|---|---|---|---|---|---|
| `pfSense` | FreeBSD 64-bit (`pfSense CE 2.9.2`) | LAN: `192.168.10.1/24`<br>SOC: `192.168.100.1/24` | 1 | 1 GB | 20 GB | Firewall, Routing L3, NAT, Remote Syslog |
| `AD-Server` | `Windows Server 2022 Standard Eval` (Desktop Experience) | `192.168.10.10/24` | 2 | 4 GB | 50 GB | Domain Controller (`soc.local`), DNS, GPO `SOC-Audit`, Sysmon, Wazuh Agent |
| `Win11-Endpoint` | `Windows 11 IoT Enterprise LTSC Eval` (`26100.1742`) | `192.168.10.20/24` | 2 | 4 GB | 50 GB | Domain Workstation, Sysmon, Wazuh Agent, Atomic Red Team Executor |
| `Wazuh-SIEM` | `Ubuntu Server 24.04.5 LTS` | `192.168.100.10/24` | 4 | 8 GB | 60 GB | Wazuh `4.14.x` All-in-One (Manager, Indexer, Dashboard) |

*Lưu ý tài nguyên:* Tổng RAM cấp phát cho 4 VM là **17 GB** trên nền **32 GB RAM vật lý** của `Host PC`, chừa ~15 GB an toàn cho hệ điều hành Windows Host và VMware Workstation. Mọi mốc Snapshot trên VMware đều bắt buộc thực hiện ở trạng thái tắt sạch (**Powered Off**) để không sinh tệp bộ nhớ `.vmem`.

### 3.2. Phân vùng 3 mạng trên VMware & pfSense

| Phân vùng | Interface pfSense | Kết nối VMware | Dải mạng & Gateway | DHCP | Thành phần kết nối |
|---|---|---|---|---|---|
| **WAN** | `WAN` | `VMnet8` (VMware NAT) | Nhận DHCP từ VMware NAT | VMware NAT DHCP | Đường ra Internet cho Lab |
| **LAN** | `LAN` | LAN Segment: `Endpoint` | `192.168.10.0/24` (GW: `192.168.10.1`) | **Disabled** | `AD-Server` (`192.168.10.10`), `Win11-Endpoint` (`192.168.10.20`) |
| **SOC** | `SOC` | `VMnet1` (Host-Only) | `192.168.100.0/24` (GW: `192.168.100.1`) | **Disabled** (cả VMnet1 & pfSense) | `Wazuh-SIEM` (`192.168.100.10`), `Host PC` (`192.168.100.2`, không đặt Default Gateway trên `VMnet1`, không join domain) |

### 3.3. Giới hạn kiến trúc Layer 2 / Layer 3 cần lưu ý
- **Lưu lượng nội bộ cùng Subnet đi trực tiếp ở Layer 2:** Giữa `Host PC` (`192.168.100.2`) và `Wazuh-SIEM` (`192.168.100.10`) trên `VMnet1`, cũng như giữa `AD-Server` (`192.168.10.10`) và `Win11-Endpoint` (`192.168.10.20`) trên LAN Segment `Endpoint`, gói tin trao đổi trực tiếp ở Layer 2 và **không đi qua `pfSense`**.
- **Lưu lượng liên vùng (Cross-Zone / Internet) đi ở Layer 3 qua `pfSense`:** `pfSense` chỉ kiểm soát và ghi log lưu lượng định tuyến qua các interface của nó (ví dụ `LAN -> SOC` trên TCP `1514`/`1515`, hoặc chặn truy cập chéo sang dải `RFC1918`).
- **Quy tắc kiểm thử Multi-homed:** Do `Host PC` sở hữu card mạng vật lý ra Internet thật (giữ Default Gateway chính) và card `VMnet1` không đặt Default Gateway, mọi bài kiểm tra Negative Check xác minh luật chặn Layer 3 từ vùng `SOC` bắt buộc thực hiện từ máy ảo **`Wazuh-SIEM` (`192.168.100.10`)**, không thực hiện từ `Host PC`.

---

## 4. Hướng dẫn triển khai

Các tài liệu hướng dẫn triển khai chi tiết sẽ được xây dựng và xác minh tuần tự theo từng giai đoạn:

1. **Phần 1 — Hạ tầng mạng VMware, Base OS 4 VM & pfSense CE 2.9.2:** `docs/01-pfsense-network.md` — `[CHƯA KIỂM CHỨNG]`
2. **Phần 2 — Active Directory (`soc.local`), GPO Audit, Endpoint, Sysmon & SACL DCSync:** `docs/02-ad-windows-endpoint.md` — `[CHƯA KIỂM CHỨNG]`
3. **Phần 3 — Wazuh 4.14.x SIEM, OpenSearch ISM, Agents, Syslog & 6 Custom Rules:** `docs/03-wazuh-siem.md` — `[CHƯA KIỂM CHỨNG]`

---

## 5. Kiểm thử & Test Cases

Toàn bộ kịch bản kiểm thử sử dụng **Atomic Red Team** chính thức và tuân thủ chuẩn biên bản tại [test-cases/_template.md](test-cases/_template.md):

- **Cài đặt Atomic Red Team & Thiết lập Snapshot `Baseline`:** `test-cases/setup-atomic-red-team.md` — `[CHƯA KIỂM CHỨNG]`
- **Đợt 1 — Smoke Test (Thông luồng Endpoint & Domain Controller):**
  1. `test-cases/T1059.001-powershell.md` (`T1059.001` — PowerShell) — `[CHƯA KIỂM CHỨNG]`
  2. `test-cases/T1558.003-kerberoasting.md` (`T1558.003` — Kerberoasting) — `[CHƯA KIỂM CHỨNG]`
- **Đợt 2 — Mở rộng & Đặc quyền (Hoàn tất 6/6 MITRE Coverage):**
  3. `test-cases/T1105-ingress-tool-transfer.md` (`T1105` — Ingress Tool Transfer) — `[CHƯA KIỂM CHỨNG]`
  4. `test-cases/T1053.005-scheduled-task.md` (`T1053.005` — Scheduled Task) — `[CHƯA KIỂM CHỨNG]`
  5. `test-cases/T1003.001-lsass-memory.md` (`T1003.001` — LSASS Memory) — `[CHƯA KIỂM CHỨNG]`
  6. `test-cases/T1003.006-dcsync.md` (`T1003.006` — DCSync) — `[CHƯA KIỂM CHỨNG]`

---

## 6. Bảng phiên bản thực tế đã xác minh

| Hạng mục | Thành phần | Phiên bản mục tiêu / Thiết kế | Phiên bản & Checksum / Hash thực tế | Trạng thái xác minh |
|---|---|---|---|---|
| **Host Hypervisor** | VMware Workstation (Host 32 GB RAM) | VMware Workstation | `26.0.1 build-25688693` (Host RAM: `31.84 GB`) | Đã kiểm tra trên Host |
| **Firewall VM** | `pfSense` | `pfSense CE 2.9.2` (AMD64) | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **Domain Controller VM** | `AD-Server` | `Windows Server 2022 Standard Evaluation` (Desktop Experience) | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **Endpoint VM** | `Win11-Endpoint` | `Windows 11 IoT Enterprise LTSC Evaluation` (`26100.1742`) | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **SIEM OS VM** | `Wazuh-SIEM` | `Ubuntu Server 24.04.5 LTS` (Noble Numbat) | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **SIEM Platform** | Wazuh Manager / Indexer / Dashboard / Agent | Nhánh `Wazuh 4.14.x` (`/4.14/`) | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **Endpoint Telemetry** | Sysinternals `Sysmon64` + `SwiftOnSecurity/sysmon-config` | `Sysmon64` + commit hash thực tế khi tải | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |
| **Adversary Emulation** | `Invoke-AtomicRedTeam` + `atomics` | Repository chính thức Red Canary | `[CHƯA KIỂM CHỨNG]` | `[CHƯA KIỂM CHỨNG]` |

---

## 7. Bảng MITRE Coverage

| MITRE ID | Kỹ thuật (Technique) | Nguồn log & Event ID mục tiêu | Custom Rule ID | Trạng thái xác minh End-to-End |
|---|---|---|---|---|
| `T1059.001` | Command and Scripting Interpreter: PowerShell | `PowerShell/Operational` (`4104`) hoặc `Sysmon` (`1`) trên `Win11-Endpoint` | `100101` | `[CHƯA KIỂM CHỨNG]` |
| `T1105` | Ingress Tool Transfer | `Sysmon` (`1`, `3`, `11`) trên `Win11-Endpoint` | `100102` | `[CHƯA KIỂM CHỨNG]` |
| `T1003.001` | OS Credential Dumping: LSASS Memory | `Sysmon` (`10` — `ProcessAccess` vào `lsass.exe`) trên `Win11-Endpoint` | `100103` | `[CHƯA KIỂM CHỨNG]` |
| `T1053.005` | Scheduled Task/Job: Scheduled Task | `Security` (`4698`) hoặc `Sysmon` (`1`) trên `Win11-Endpoint` | `100104` | `[CHƯA KIỂM CHỨNG]` |
| `T1558.003` | Steal or Forge Kerberos Tickets: Kerberoasting | `Security` (`4769` trên `AD-Server`) | `100105` | `[CHƯA KIỂM CHỨNG]` |
| `T1003.006` | OS Credential Dumping: DCSync | `Security` (`4662` với Replication Extended Rights GUIDs trên `AD-Server`) | `100106` | `[CHƯA KIỂM CHỨNG]` |

---

## 8. Roadmap

1. **Mở rộng độ phủ Detection Engineering:** Bổ sung thêm các kỹ thuật Lateral Movement (`T1021.001` RDP, `T1021.002` SMB/Windows Admin Shares), Account Manipulation và Persistence qua Windows Registry / WMI Event Subscription.
2. **Tối ưu hóa False Positive & Baseline môi trường:** Thu thập thêm mẫu nhiễu vận hành thực tế từ tiến trình hệ thống Windows 11 / Windows Server 2022 (`MsMpEng.exe`, `svchost.exe`, tác vụ bảo trì định kỳ của AD) để tinh chỉnh điều kiện loại trừ chính xác hơn mà không tạo điểm mù (Blind Spot).
3. **Lộ trình nâng cấp & Migration từ Wazuh `4.14.x` lên Wazuh `5.0`:**
   - Nghiên cứu sự thay đổi kiến trúc lớn trên Wazuh `5.0` (chuyển sang đường dẫn `/var/wazuh-manager`, giao thức kết nối sự kiện Agent qua port `1517/TCP`, loại bỏ cơ chế XML Decoders/Rules truyền thống).
   - Chuyển đổi bộ 6 Custom XML Rules (`local_rules.xml`) và `filterlog` Decoder sang chuẩn **Wazuh Engine YAML**, ánh xạ trường theo **Wazuh Common Schema (WCS)** và đối chiếu với **Sigma Detectors** trên nhánh `5.x`.

---

## 9. Lưu ý học tập & Giấy phép

- **Phạm vi sử dụng:** Toàn bộ kiến trúc, tệp cấu hình mẫu và kịch bản kiểm thử trong repository này được xây dựng **chỉ dành riêng cho mục đích học tập, nghiên cứu phòng thủ (Blue Team / SOC L1) trong môi trường Lab cô lập**.
- **Cảnh báo vận hành thực tế (Production Warning):** Không sao chép nguyên trạng các cấu hình thử nghiệm phục vụ Lab (như thư mục loại trừ Windows Defender `C:\AtomicRedTeam`, chứng chỉ tự ký, mật khẩu mẫu `CHANGE_ME`, hoặc luật phát hiện chưa qua giai đoạn đo lường nhiễu thực tế của doanh nghiệp) áp dụng trực tiếp lên hệ thống Production.
- **Giấy phép:** Dự án được phát hành dưới giấy phép [MIT License](LICENSE). Xem lịch sử cập nhật chi tiết tại [CHANGELOG.md](CHANGELOG.md).
