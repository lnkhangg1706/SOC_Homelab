# Bước 02: Triển khai Active Directory, GPO Audit, Windows 11 Endpoint, Sysmon & SACL DCSync

## Mục tiêu

- Nâng cấp AD-Server (192.168.10.10) thành Domain Controller cho miền soc.local, cấu hình DNS Forwarder, đồng bộ thời gian NTP và khởi tạo tài khoản người dùng (user01) cùng tài khoản dịch vụ gắn SPN (svc_sql).
- Thiết lập GPO kiểm toán bảo mật chuyên sâu (SOC-Audit) áp dụng cho cả Domain Controller lẫn máy trạm và cấu hình tường minh SACL trên Domain Root để sẵn sàng phát hiện tấn công DCSync (Event ID 4662).
- Cấu hình Win11-Endpoint (192.168.10.20) gia nhập miền soc.local và triển khai Sysmon64 tích hợp giám sát truy cập tiến trình lsass.exe (Event ID 10) trên cả hai máy Windows.
- Máy và IP liên quan:
  - AD-Server (Windows Server 2022 Standard Eval): 192.168.10.10/24, Gateway 192.168.10.1, Preferred DNS 127.0.0.1 (Forwarder 8.8.8.8).
  - Win11-Endpoint (Windows 11 IoT Enterprise LTSC Eval): 192.168.10.20/24, Gateway 192.168.10.1, Preferred DNS 192.168.10.10.

## Phần A: Triển khai Active Directory Domain Controller trên AD-Server

### Bước 1: Chỉnh Múi giờ, Đổi tên máy AD-Server & Khởi động lại

1. Trên máy ảo AD-Server (192.168.10.10), nhấn Win + R → gõ timedate.cpl → chọn Change time zone... → đổi về (UTC+07:00) Bangkok, Hanoi, Jakarta → nhấn OK.

![Chỉnh múi giờ UTC+07 trên AD-Server](../assets/images/02-ad-endpoint/02-ad-timezone.png)

2. Đổi tên máy trước khi nâng cấp Domain Controller:
   - Nhấn Win + R → gõ sysdm.cpl → tại tab Computer Name nhấn Change...
   - Nhập Computer name: AD-Server → nhấn OK → chọn Restart Now để khởi động lại máy.

![Đổi tên máy chủ thành AD-Server](../assets/images/02-ad-endpoint/02-ad-rename-computer.png)

### Bước 2: Cài đặt vai trò AD DS & Promote thành Domain Controller (soc.local)

1. Mở Server Manager → chọn Manage → Add Roles and Features:
   - Nhấn Next qua các bước Before You Begin, Role-based or feature-based installation và Server Selection (chọn AD-Server 192.168.10.10).
   - Tại bước Server Roles: tích chọn Active Directory Domain Services → trong hộp thoại hiện ra nhấn Add Features (tự cài kèm bộ công cụ quản trị RSAT AD DS và Group Policy Management) → nhấn Next đến cuối và bấm Install.

![Cài đặt hoàn tất vai trò Active Directory Domain Services](../assets/images/02-ad-endpoint/02-ad-adds-role-installed.png)

2. Sau khi tiến trình cài đặt hoàn tất, nhấn biểu tượng lá cờ vàng thông báo ở góc trên Server Manager → chọn Promote this server to a domain controller:
   - Deployment Configuration: chọn Add a new forest → nhập Root domain name là soc.local → nhấn Next.
   - Domain Controller Options: giữ nguyên Forest/Domain functional level mặc định, giữ tích Domain Name System (DNS) server và Global Catalog (GC), đặt mật khẩu khôi phục Directory Services Restore Mode (DSRM) → nhấn Next.
   - Nhấn Next qua các trang DNS Options, Additional Options (NetBIOS domain name là SOC) và Paths.
   - Tại trang Prerequisites Check: chờ hệ thống kiểm tra báo tích xanh All prerequisite checks passed successfully → nhấn Install (máy tự động cấu hình AD DS, DNS và tự khởi động lại).

![Server Manager hiển thị dịch vụ AD DS và DNS hoạt động sau khi nâng cấp DC](../assets/images/02-ad-endpoint/02-ad-dc-dashboard.png)

### Bước 3: Cấu hình DNS Forwarder (8.8.8.8) & Đồng bộ thời gian NTP

1. Sau khi máy khởi động lại, đăng nhập bằng tài khoản miền SOC\Administrator.
2. Nhấn Win + R → gõ ncpa.cpl → mở Properties IPv4 của card mạng để kiểm tra nhanh: sau khi nâng cấp DC, Preferred DNS server đã tự trỏ về 127.0.0.1. Giữ nguyên 127.0.0.1 và để trống ô Alternate DNS server (không điền 8.8.8.8 vào card mạng của DC để tránh chậm phân giải nội bộ soc.local).

![Kiểm tra Preferred DNS trên AD-Server trỏ về 127.0.0.1](../assets/images/02-ad-endpoint/02-ad-dns-loopback.png)

3. Cấu hình chuyển tiếp truy vấn Internet trên dịch vụ DNS Server:
   - Trong Server Manager, vào Tools → DNS → mở rộng AD-Server → chuột phải vào tên máy AD-Server → chọn Properties.
   - Chuyển sang tab Forwarders → kiểm tra hoặc thêm IP Address 8.8.8.8 → nhấn OK.

![Cấu hình DNS Forwarder trỏ ra 8.8.8.8 trên AD-Server](../assets/images/02-ad-endpoint/02-ad-dns-forwarder.png)

4. Mở Windows PowerShell (Run as Administrator) trên AD-Server để cấu hình đồng bộ thời gian NTP chuẩn từ pool.ntp.org (đảm bảo thời gian khớp chính xác phục vụ xác thực Kerberos và đối chiếu log SIEM):

```powershell
w32tm /config /manualpeerlist:"pool.ntp.org,0x8" /syncfromflags:manual /reliable:YES /update
Restart-Service w32time
w32tm /resync
w32tm /query /status
```

![Đồng bộ thời gian NTP thành công với pool.ntp.org trên AD-Server](../assets/images/02-ad-endpoint/02-ad-ntp-sync.png)

### Bước 4: Tạo tài khoản user01, svc_sql & Đăng ký SPN cho Kerberoasting

1. Trong Server Manager, vào Tools → Active Directory Users and Computers → mở rộng soc.local → chuột phải vào thư mục Users → chọn New → User để tạo 2 tài khoản nghiệp vụ:
   - Tài khoản người dùng chuẩn: First name và User logon name nhập user01 (user01@soc.local) → Next → đặt mật khẩu, bỏ tích User must change password at next logon, tích chọn Password never expires → Next → Finish.
   - Tài khoản dịch vụ SQL: First name và User logon name nhập svc_sql (svc_sql@soc.local) → Next → đặt mật khẩu, bỏ tích User must change password at next logon, tích chọn Password never expires → Next → Finish.
   - Lưu ý phân quyền: giữ nguyên cả user01 và svc_sql chỉ nằm trong nhóm Domain Users mặc định (tuyệt đối không cấp quyền Domain Admins hay Local Administrators).

![Hai tài khoản user01 và svc_sql trong Active Directory Users and Computers](../assets/images/02-ad-endpoint/02-ad-users-created.png)

2. Mở Windows PowerShell (Run as Administrator) trên AD-Server để gắn Service Principal Name (SPN) vào tài khoản dịch vụ svc_sql và kiểm tra lại (giữ nguyên chuẩn mã hóa Kerberos mặc định của hệ thống, không hạ chuẩn mã hóa toàn miền):

```powershell
setspn -S MSSQLSvc/ad-server.soc.local:1433 SOC\svc_sql
setspn -L svc_sql
```

![Đăng ký và kiểm tra SPN MSSQLSvc/ad-server.soc.local:1433 trên tài khoản svc_sql](../assets/images/02-ad-endpoint/02-ad-setspn-svc-sql.png)

## Phần B: Cấu hình Group Policy Kiểm toán (SOC-Audit) & SACL Phát hiện DCSync

### Bước 5: Tạo GPO SOC-Audit, Bật Advanced Audit Policy & PowerShell Logging

1. Trong Server Manager, mở Tools → Group Policy Management → mở rộng Forest: soc.local → Domains → soc.local:
   - Chuột phải vào thư mục Group Policy Objects → chọn New → đặt tên GPO là SOC-Audit → nhấn OK (không sửa trực tiếp vào Default Domain Policy).
   - Gắn (Link) GPO SOC-Audit vào cả toàn miền và OU Domain Controllers:
     - Chuột phải vào tên miền gốc soc.local → chọn Link an Existing GPO... → chọn SOC-Audit → nhấn OK, sau đó tại tab Linked Group Policy Objects của soc.local đưa SOC-Audit lên vị trí Link Order 1.
     - Chuột phải vào OU Domain Controllers → chọn Link an Existing GPO... → chọn SOC-Audit → nhấn OK, sau đó tại tab Linked Group Policy Objects của Domain Controllers đưa SOC-Audit lên vị trí Link Order 1 (đứng trên Default Domain Controllers Policy).

![Gắn GPO SOC-Audit với thứ tự ưu tiên Link Order 1 trên soc.local](../assets/images/02-ad-endpoint/02-ad-gpo-link-order-domain.png)

![Gắn GPO SOC-Audit với thứ tự ưu tiên Link Order 1 trên Domain Controllers](../assets/images/02-ad-endpoint/02-ad-gpo-link-order.png)

2. Chuột phải vào GPO SOC-Audit → chọn Edit... để mở trình chỉnh sửa theo đúng trình tự sau (bật Security Options trước, sau đó mới cấu hình Advanced Audit Policy để GPMC ghi đầy đủ Client-Side Extension GUID của Audit Policy vào Active Directory):
   - Bắt buộc ưu tiên Subcategory Audit:
     - Vào Computer Configuration → Policies → Windows Settings → Security Settings → Local Policies → Security Options.
     - Mở chính sách Audit: Force audit policy subcategory settings (Windows Vista or later) to override audit policy category settings → tích Define this policy setting và chọn Enabled → OK.

![Bật Force audit policy subcategory settings trong Security Options](../assets/images/02-ad-endpoint/02-ad-gpo-force-subcategory.png)

   - Bật đầy đủ các chính sách Advanced Audit Policy:
     - Vào Computer Configuration → Policies → Windows Settings → Security Settings → Advanced Audit Policy Configuration → Audit Policies, lần lượt mở 6 nhóm dưới đây, tích Configure the following audit events và bật đúng mức Success / Failure theo bảng:

| Nhóm (Category) | Chính sách (Subcategory) | Mức ghi nhận | Event ID mục tiêu | Máy áp dụng chính |
|---|---|---|---|---|
| Account Logon | Audit Credential Validation | Success, Failure | 4776 | AD-Server, Win11-Endpoint |
| Account Logon | Audit Kerberos Authentication Service | Success, Failure | 4768, 4771 | AD-Server |
| Account Logon | Audit Kerberos Service Ticket Operations | Success, Failure | 4769, 4770 | AD-Server (phát hiện Kerberoasting T1558.003) |
| Account Management | Audit User Account Management | Success, Failure | 4720, 4722, 4724, 4738 | AD-Server, Win11-Endpoint |
| Account Management | Audit Security Group Management | Success, Failure | 4728, 4732, 4756 | AD-Server, Win11-Endpoint |
| Detailed Tracking | Audit Process Creation | Success | 4688 | AD-Server, Win11-Endpoint |
| DS Access | Audit Directory Service Access | Success, Failure | 4662 | AD-Server (phát hiện DCSync T1003.006) |
| DS Access | Audit Directory Service Changes | Success | 5136, 5137 | AD-Server |
| Logon/Logoff | Audit Logon | Success, Failure | 4624, 4625 | AD-Server, Win11-Endpoint |
| Logon/Logoff | Audit Special Logon | Success | 4672 | AD-Server, Win11-Endpoint |
| Logon/Logoff | Audit Account Lockout | Success, Failure | 4740 | AD-Server, Win11-Endpoint |
| Object Access | Audit Other Object Access Events | Success, Failure | 4698, 4699, 4702 | Win11-Endpoint, AD-Server (Scheduled Task T1053.005) |

![Cấu hình kiểm toán nhóm Account Logon](../assets/images/02-ad-endpoint/02-ad-gpo-audit-account-logon.png)

![Cấu hình kiểm toán nhóm Account Management](../assets/images/02-ad-endpoint/02-ad-gpo-audit-account-mgmt.png)

![Cấu hình kiểm toán nhóm Detailed Tracking](../assets/images/02-ad-endpoint/02-ad-gpo-audit-detailed-tracking.png)

![Cấu hình kiểm toán nhóm DS Access](../assets/images/02-ad-endpoint/02-ad-gpo-audit-ds-access.png)

![Cấu hình kiểm toán nhóm Logon/Logoff](../assets/images/02-ad-endpoint/02-ad-gpo-audit-logon-logoff.png)

![Cấu hình kiểm toán nhóm Object Access](../assets/images/02-ad-endpoint/02-ad-gpo-audit-object-access.png)

   - Bật ghi nhận dòng lệnh (Command Line) trong Event ID 4688:
     - Vào Computer Configuration → Policies → Administrative Templates → System → Audit Process Creation.
     - Mở Include command line in process creation events → chọn Enabled → OK.

![Bật ghi nhận Command Line trong sự kiện khởi tạo tiến trình](../assets/images/02-ad-endpoint/02-ad-gpo-process-cmdline.png)

   - Bật PowerShell Module Logging (4103) và Script Block Logging (4104):
     - Vào Computer Configuration → Policies → Administrative Templates → Windows Components → Windows PowerShell:
       - Mở Turn on Module Logging → chọn Enabled → tại khung Options bên dưới bấm nút Show... cạnh Module Names → nhập dấu * vào cột Value → nhấn OK → OK.
       - Mở Turn on PowerShell Script Block Logging → chọn Enabled → OK (không tích ô Log script block invocation start / stop events để tránh sinh log nhiễu).

![Nhập ký tự đại diện * trong Module Names của PowerShell Module Logging](../assets/images/02-ad-endpoint/02-ad-gpo-ps-module-names.png)

![Bật hoàn tất Module Logging và PowerShell Script Block Logging](../assets/images/02-ad-endpoint/02-ad-gpo-powershell-logging.png)

3. Xuất bản sao lưu GPO SOC-Audit:
   - Đóng hoàn toàn cửa sổ Group Policy Management Editor, quay lại Group Policy Management → mở mục Group Policy Objects → chuột phải vào SOC-Audit → chọn Back Up...
   - Trỏ Location vào thư mục tạm (ví dụ C:\GPO-Backup) → nhấn Back Up → OK, sau đó chép thư mục backup xuất ra về lưu tại configs/ad-endpoint/gpo-soc-audit/.

### Bước 6: Cấu hình SACL trên Domain Root phục vụ phát hiện DCSync (Event ID 4662)

1. Mặc định Windows Server 2022 chưa gắn danh sách kiểm toán (SACL) cho quyền đồng bộ thư mục trên gốc miền, nên cần thêm tường minh Auditing Entry cho 3 quyền Replication trên đối tượng soc.local.
2. Mở lại cửa sổ Active Directory Users and Computers trên AD-Server:
   - Trên thanh menu trên cùng, chọn View → tích bật Advanced Features (bắt buộc bật mục này mới thấy tab Security của miền).
   - Chuột phải vào đối tượng gốc miền soc.local → chọn Properties → chuyển sang tab Security → nhấn nút Advanced.
   - Chuyển sang tab Auditing → nhấn Add:
     - Nhấn Select a principal → nhập Everyone → bấm Check Names → nhấn OK.
     - Mục Type: chọn Success.
     - Mục Applies to: chọn This object only.
     - Kéo xuống danh sách Permissions, tích chọn đủ 3 quyền đồng bộ mở rộng của DCSync:
       - Replicating Directory Changes (GUID: 1131f6aa-9c07-11d1-f79f-00c04fc2dcd2)
       - Replicating Directory Changes All (GUID: 1131f6ad-9c07-11d1-f79f-00c04fc2dcd2)
       - Replicating Directory Changes In Filtered Set (GUID: 89e95b76-444d-4c62-991a-0facbeda640c)
   - Nhấn OK ở cửa sổ Auditing Entry → nhấn Apply rồi nhấn OK ở cửa sổ Advanced Security Settings → tiếp tục nhấn Apply và OK ở cửa sổ soc.local Properties bên ngoài để ghi chính thức SACL vào Active Directory.

![Thiết lập Auditing Entry giám sát 3 quyền Replicating Directory Changes trên soc.local](../assets/images/02-ad-endpoint/02-ad-sacl-dcsync-auditing.png)

3. Mở Windows PowerShell (Run as Administrator) trên AD-Server kiểm chứng SACL thực tế trên DC=soc,DC=local (xác nhận kết quả xuất hiện đủ 3 GUID 1131f6aa-..., 1131f6ad-... và 89e95b76-... bên cạnh 3 mục mặc định):

```powershell
Import-Module ActiveDirectory
(Get-Acl -Path "AD:\DC=soc,DC=local" -Audit).Audit | Where-Object { $_.IdentityReference -like "*Everyone*" } | Select-Object IdentityReference, ObjectType, AuditFlags
```

![Kiểm tra danh sách SACL trên đối tượng gốc DC=soc,DC=local](../assets/images/02-ad-endpoint/02-ad-sacl-dcsync-verify.png)

## Phần C: Gia nhập Miền trên Win11-Endpoint & Triển khai Sysmon64

### Bước 7: Trỏ DNS về AD-Server, Đổi tên máy & Join Domain trên Win11-Endpoint

1. Trên máy ảo Win11-Endpoint (192.168.10.20):
   - Nhấn Win + R → gõ timedate.cpl → đổi Time zone về (UTC+07:00) Bangkok, Hanoi, Jakarta → OK.

![Chỉnh múi giờ UTC+07 trên Win11-Endpoint](../assets/images/02-ad-endpoint/02-win11-timezone.png)

   - Nhấn Win + R → gõ ncpa.cpl → mở Properties → Internet Protocol Version 4 (TCP/IPv4) của card mạng:
     - Giữ nguyên IP address 192.168.10.20, Subnet mask 255.255.255.0, Default gateway 192.168.10.1.
     - Đổi Preferred DNS server thành 192.168.10.10 (trỏ về AD-Server) và để trống ô Alternate DNS server → nhấn OK.

![Trỏ Preferred DNS của Win11-Endpoint về AD-Server 192.168.10.10](../assets/images/02-ad-endpoint/02-win11-dns-to-ad.png)

2. Đổi tên máy và gia nhập miền soc.local:
   - Nhấn Win + R → gõ sysdm.cpl → nhấn Change...
   - Đặt Computer name: Win11-Endpoint.
   - Tại mục Member of, chọn Domain và nhập soc.local → nhấn OK.
   - Nhập tài khoản SOC\Administrator và mật khẩu để xác thực gia nhập miền → xuất hiện hộp thoại Welcome to the soc.local domain → nhấn OK và chọn Restart Now.

![Đổi tên máy Win11-Endpoint và xác thực gia nhập miền soc.local](../assets/images/02-ad-endpoint/02-win11-join-domain.png)

3. Sau khi máy khởi động lại, tại màn hình đăng nhập chọn Other user, đăng nhập bằng tài khoản SOC\user01 để kiểm tra xác thực miền thành công.

![Đăng nhập thành công bằng tài khoản miền thường SOC\user01 trên Win11-Endpoint](../assets/images/02-ad-endpoint/02-win11-login-user01.png)

### Bước 8: Cài đặt Sysmon64 (tích hợp giám sát truy cập lsass.exe) trên Cả 2 Máy Windows

1. Bộ cấu hình Sysmon sử dụng bản chính thức từ repository SwiftOnSecurity/sysmon-config (schemaversion 4.50, commit 1836897f12fbd6a0a473665ef6abc34a6b497e31) và được bổ sung điều kiện theo dõi hành vi mở tiến trình C:\Windows\system32\lsass.exe ngay bên trong khối ProcessAccess (Event ID 10) có sẵn để tránh khai báo trùng lặp. Bản cấu hình hoàn chỉnh được lưu tại configs/sysmon/sysmonconfig-export.xml.
2. Thực hiện cài đặt Sysmon64 lần lượt trên cả hai máy AD-Server và Win11-Endpoint:
   - Mở Windows PowerShell với quyền Run as Administrator (trên Win11-Endpoint đang đăng nhập SOC\user01, khi hộp thoại UAC hỏi tài khoản quản trị thì nhập SOC\Administrator) và chạy khối lệnh sau để tải Sysmon, hợp nhất cấu hình giám sát lsass.exe và cài đặt dịch vụ Sysmon64:

```powershell
New-Item -ItemType Directory -Path C:\Sysmon -Force | Out-Null
Set-Location C:\Sysmon
Invoke-WebRequest -Uri "https://download.sysinternals.com/files/Sysmon.zip" -OutFile "C:\Sysmon\Sysmon.zip" -UseBasicParsing
Expand-Archive -Path "C:\Sysmon\Sysmon.zip" -DestinationPath "C:\Sysmon" -Force
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/SwiftOnSecurity/sysmon-config/1836897f12fbd6a0a473665ef6abc34a6b497e31/sysmonconfig-export.xml" -OutFile "C:\Sysmon\sysmonconfig-raw.xml" -UseBasicParsing
$raw = Get-Content -Path "C:\Sysmon\sysmonconfig-raw.xml" -Raw -Encoding UTF8
$merged = $raw.Replace('<ProcessAccess onmatch="include">', "<ProcessAccess onmatch=`"include`">`r`n`t`t`t<TargetImage condition=`"is`">C:\Windows\system32\lsass.exe</TargetImage>")
[System.IO.File]::WriteAllText("C:\Sysmon\sysmonconfig-export.xml", $merged, (New-Object System.Text.UTF8Encoding($false)))
if (-not (Select-String -Path "C:\Sysmon\sysmonconfig-export.xml" -Pattern 'system32\\lsass\.exe</TargetImage>' -Quiet)) { throw "Thiếu điều kiện giám sát lsass.exe trong sysmonconfig-export.xml" }
Remove-Item "C:\Sysmon\sysmonconfig-raw.xml" -Force
.\Sysmon64.exe -accepteula -i C:\Sysmon\sysmonconfig-export.xml
```

![Cài đặt và khởi chạy dịch vụ Sysmon64 thành công trên AD-Server](../assets/images/02-ad-endpoint/02-ad-sysmon-install.png)

![Cài đặt và khởi chạy dịch vụ Sysmon64 thành công trên Win11-Endpoint](../assets/images/02-ad-endpoint/02-win11-sysmon-install.png)

### Bước 9: Kiểm tra Áp dụng Chính sách, Dịch vụ & Nhật ký trên Event Viewer

1. Mở Windows PowerShell (Run as Administrator) trên cả AD-Server và Win11-Endpoint để ép cập nhật GPO mới nhất và kiểm tra trạng thái dịch vụ Sysmon64 cùng bảng chính sách kiểm toán thực tế:

```powershell
gpupdate /force
Get-Service Sysmon64
auditpol /get /category:*
```

![Cập nhật GPO và kiểm tra trạng thái dịch vụ Sysmon64 trên AD-Server](../assets/images/02-ad-endpoint/02-ad-gpupdate-sysmon-status.png)

![Cập nhật GPO và kiểm tra trạng thái dịch vụ Sysmon64 trên Win11-Endpoint](../assets/images/02-ad-endpoint/02-win11-gpupdate-sysmon-status.png)

2. Trên Win11-Endpoint (và AD-Server), nhấn Win + R → gõ eventvwr.msc để mở Event Viewer và kiểm tra trực quan 3 nguồn nhật ký đã sinh dữ liệu thực tế:
   - Applications and Services Logs → Microsoft → Windows → Sysmon → Operational: chọn Filter Current Log... và lọc Event ID 1, 10 để xác nhận xuất hiện Event ID 1 (Process Create) và Event ID 10 (Process accessed nhắm vào C:\Windows\system32\lsass.exe từ các tiến trình hệ thống hợp lệ như MsMpEng.exe — nhiễu hệ thống tự nhiên sẽ được lọc loại trừ khi xây dựng luật Sigma t1003-001-lsass-memory.yml ở Phần 3).

![Event Viewer ghi nhận Sysmon Event ID 1 và Event ID 10 truy cập lsass.exe](../assets/images/02-ad-endpoint/02-win11-event-sysmon.png)

   - Applications and Services Logs → Microsoft → Windows → PowerShell → Operational: lọc Event ID 4104 xác nhận PowerShell Script Block Logging hoạt động bình thường.

![Event Viewer ghi nhận PowerShell Script Block Logging Event ID 4104](../assets/images/02-ad-endpoint/02-win11-event-powershell-4104.png)

   - Windows Logs → Security: lọc Event ID 4624, 4688 xác nhận ghi nhận sự kiện đăng nhập và khởi tạo tiến trình.

![Event Viewer kênh Security ghi nhận sự kiện 4624 và 4688](../assets/images/02-ad-endpoint/02-win11-event-security.png)
