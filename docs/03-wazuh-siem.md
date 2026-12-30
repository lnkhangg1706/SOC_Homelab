# Bước 03: Triển khai Wazuh 5.0.0 SIEM & Thu thập Log Tập trung từ Windows Agents

## Mục tiêu

- Triển khai nhanh gọn Wazuh 5.0.0 All-in-One (Wazuh Indexer, Wazuh Manager, Wazuh Dashboard) trên máy chủ Wazuh-SIEM (192.168.100.10), sử dụng trực tiếp bộ luật chuẩn mặc định (Space Standard).
- Triển khai Wazuh Agent 5.0.0 kết nối qua cổng HTTPS/TCP 1517 trên AD-Server (192.168.10.10) và Win11-Endpoint (192.168.10.20).
- Quản lý tập trung qua nhóm windows-endpoints ngay trên giao diện Wazuh Dashboard để thu thập trọn vẹn các nguồn log cốt lõi phục vụ điều tra SOC L1 (Windows Security, System, Application, Sysmon, PowerShell và Windows Defender), trong khi nhật ký tường lửa biên được theo dõi trực tiếp trên WebGUI của pfSense.
- Máy và IP liên quan:
  - Wazuh-SIEM (Ubuntu Server 24.04.5 LTS, 4 vCPU, 8 GB RAM, 60 GB Disk): 192.168.100.10/24, Gateway 192.168.100.1.
  - Host PC (SOC Analyst Console): 192.168.100.2/24 (VMnet1, truy cập Wazuh Dashboard qua https://192.168.100.10).
  - AD-Server (Domain Controller soc.local): 192.168.10.10/24.
  - Win11-Endpoint (Domain Workstation): 192.168.10.20/24.

## Bước 1: Cài đặt Wazuh 5.0.0 All-in-One trên Wazuh-SIEM

1. Đăng nhập SSH hoặc mở cửa sổ dòng lệnh của máy ảo Wazuh-SIEM (192.168.100.10) bằng tài khoản quản trị Ubuntu, đồng bộ múi giờ hệ thống về Asia/Ho_Chi_Minh (UTC+7) để khớp thời gian log với các máy Windows, sau đó tải và chạy trình cài đặt tự động Wazuh 5.0.0 ở chế độ All-in-One:

```bash
sudo timedatectl set-timezone Asia/Ho_Chi_Minh
curl -sO https://packages.wazuh.com/production/5.x/installation-assistant/wazuh-install-5.0.0.sh
sudo bash ./wazuh-install-5.0.0.sh -a
```

2. Ghi nhận thông tin đăng nhập quản trị, dọn tệp cài đặt và kiểm tra trạng thái dịch vụ:
   - Ngay khi trình cài đặt hoàn tất, màn hình hiển thị tài khoản admin kèm mật khẩu khởi tạo (đồng thời được lưu tại tệp /etc/wazuh-indexer/export/credentials.env trên máy chủ). Lưu lại mật khẩu này để đăng nhập Wazuh Dashboard.
   - Xóa tệp cài đặt và xác nhận cả 3 dịch vụ nền tảng đều ở trạng thái active:

```bash
rm -f ./wazuh-install-5.0.0.sh
sudo systemctl is-active wazuh-indexer wazuh-manager wazuh-dashboard
```

![Hoàn tất cài đặt Wazuh 5.0.0 All-in-One và kiểm tra dịch vụ hoạt động](../assets/images/03-wazuh/03-wazuh-install-complete.png)

3. Đăng nhập giao diện Wazuh Dashboard từ Host PC:
   - Trên Host PC (192.168.100.2), mở trình duyệt truy cập https://192.168.100.10 (chấp nhận cảnh báo chứng chỉ tự ký nội bộ).
   - Đăng nhập bằng Username là admin và mật khẩu đã lưu ở mục trên để vào trang tổng quan Wazuh 5.0.0 Dashboard (hệ thống đã kích hoạt sẵn bộ luật Space Standard mặc định).

![Giao diện trang chủ Wazuh 5.0.0 Dashboard sau khi đăng nhập](../assets/images/03-wazuh/03-wazuh-dashboard-home.png)

## Bước 2: Khởi tạo Enrollment Token và Cài đặt Wazuh Agent 5.0.0 trên AD-Server & Win11-Endpoint

1. Trên giao diện Wazuh Dashboard (từ Host PC), vào Menu (☰) → Agents management → Summary → nhấn Deploy new agent để tạo lệnh đăng ký cho từng máy Windows:
   - Bước chọn hệ điều hành: chọn Windows (MSI 64-bit).
   - Mục Server address: nhập 192.168.100.10, giữ nguyên cổng mặc định 1517 (HTTPS/TCP) và path prefix /wazuh-manager/.
   - Mục Enrollment token: nhấn Generate new token.
   - Mục Agent name: nhập AD-Server (lặp lại quy trình tương tự để tạo token riêng cho Win11-Endpoint). Dashboard sẽ sinh sẵn lệnh PowerShell kèm chuỗi WAZUH_ENROLLMENT_TOKEN thực tế để sao chép chạy trực tiếp, hoặc thay chuỗi token vào vị trí xxxx... trong lệnh bên dưới.
2. Trên máy ảo AD-Server (192.168.10.10), mở Windows PowerShell (Run as Administrator) chạy lệnh cài đặt và khởi động dịch vụ Wazuh Agent:

```powershell
Invoke-WebRequest -Uri https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi -OutFile $env:tmp\wazuh-agent-5.0.0.msi; msiexec.exe /i $env:tmp\wazuh-agent-5.0.0.msi /q WAZUH_ENROLLMENT_TOKEN='xxxx...' WAZUH_AGENT_NAME='AD-Server' | Out-Null; if ($LASTEXITCODE -ne 0) { Write-Error "The installation failed with exit code $LASTEXITCODE." }
NET START Wazuh
Get-Service -Name Wazuh
```

![Dịch vụ Wazuh Agent 5.0.0 hoạt động trên AD-Server](../assets/images/03-wazuh/03-ad-server-agent-running.png)

3. Trên máy ảo Win11-Endpoint (192.168.10.20), mở Windows PowerShell (Run as Administrator) và thực hiện tương tự với tên Win11-Endpoint:

```powershell
Invoke-WebRequest -Uri https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi -OutFile $env:tmp\wazuh-agent-5.0.0.msi; msiexec.exe /i $env:tmp\wazuh-agent-5.0.0.msi /q WAZUH_ENROLLMENT_TOKEN='xxxx...' WAZUH_AGENT_NAME='Win11-Endpoint' | Out-Null; if ($LASTEXITCODE -ne 0) { Write-Error "The installation failed with exit code $LASTEXITCODE." }
NET START Wazuh
Get-Service -Name Wazuh
```

![Cài đặt và khởi chạy dịch vụ Wazuh Agent 5.0.0 trên Win11-Endpoint](../assets/images/03-wazuh/03-win11-endpoint-agent-running.png)

## Bước 3: Cấu hình Tập trung Kênh Log Mở rộng & Kiểm tra Dữ liệu trên Dashboard

Mặc định mỗi Windows Agent sau khi cài đã tự động thu thập 3 kênh Application, Security (bao gồm các Event ID mục tiêu 4624, 4662, 4688, 4698, 4769) và System. Thay vì sửa tệp cục bộ trên từng máy, ta dùng tính năng Agent Groups trên Wazuh Dashboard để đẩy tập trung thêm 3 kênh nhật ký chuyên sâu là Sysmon, PowerShell và Windows Defender cho cả hai máy Windows (tham chiếu tổng hợp tại [configs/wazuh/ossec-sanitized.conf](../configs/wazuh/ossec-sanitized.conf)).

1. Tạo nhóm cấu hình chung cho cả hai máy Windows (windows-endpoints):
   - Trên Wazuh Dashboard, mở Menu (☰) → Agents management → Groups → nhấn Add new group.
   - Nhập tên nhóm là windows-endpoints → nhấn Save new group.
   - Mở nhóm windows-endpoints → chuyển sang tab Files → nhấn Edit group configuration (biểu tượng bút chì bên cạnh agent.conf).
   - Dán khối cấu hình bổ sung 3 kênh nhật ký Sysmon, PowerShell và Windows Defender bên dưới → nhấn Save:

```xml
<agent_config os="Windows">
  <localfile>
    <location>Microsoft-Windows-Sysmon/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>

  <localfile>
    <location>Microsoft-Windows-PowerShell/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>

  <localfile>
    <location>Microsoft-Windows-Windows Defender/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
</agent_config>
```

![Cấu hình tập trung agent.conf của nhóm windows-endpoints](../assets/images/03-wazuh/03-wazuh-group-windows-endpoints-conf.png)

2. Gán cả hai máy Windows vào nhóm windows-endpoints:
   - Chuyển sang tab Agents của nhóm windows-endpoints → nhấn Manage agents → chọn cả hai máy AD-Server và Win11-Endpoint → nhấn Apply changes (Wazuh Manager sẽ tự động đẩy cấu hình và tự khởi động lại dịch vụ Agent).

![Gán AD-Server và Win11-Endpoint vào nhóm windows-endpoints](../assets/images/03-wazuh/03-wazuh-group-windows-endpoints-agents.png)

3. Kiểm tra trạng thái kết nối và xác nhận đầy đủ luồng log đổ về SIEM:
   - Vào Menu (☰) → Agents management → Summary: chờ khoảng 1 phút để xác nhận cả hai máy AD-Server và Win11-Endpoint đều hiển thị trạng thái Active và cùng thuộc nhóm default, windows-endpoints.

![Hai máy Windows AD-Server và Win11-Endpoint hoạt động ở trạng thái Active](../assets/images/03-wazuh/03-wazuh-windows-agents-active.png)

   - Vào Menu (☰) → Explore → Discover, chọn nguồn dữ liệu wazuh-events-v5-system-activity*, bấm dấu + thêm các cột event.code, wazuh.agent.name, wazuh.integration.decoders ở danh sách trường bên trái và có thể lọc thử trên thanh DQL để xác nhận toàn bộ sự kiện Sysmon (1, 3, 10, 11), PowerShell (4104) và Windows Security (4624, 4662, 4672, 4688, 4698, 4769) đã hội tụ đầy đủ, sẵn sàng cho giai đoạn kiểm thử và phân tích log ở Phần 4:

```text
event.code : ("1" or "3" or "10" or "11" or "4104" or "4624" or "4662" or "4672" or "4688" or "4698" or "4769")
```

![Nhật ký Sysmon, PowerShell và Windows Security từ các máy Windows hiển thị trên Explore → Discover](../assets/images/03-wazuh/03-wazuh-windows-events-discover.png)
