# Bước 03: Triển khai Wazuh 5.0.0 SIEM, ISM Retention, Agents, rsyslog & 7 Sigma Rules

## Mục tiêu

- Triển khai Wazuh 5.0.0 All-in-One (Wazuh Indexer, Wazuh Manager, Wazuh Dashboard) trên máy chủ Wazuh-SIEM (192.168.100.10), tối ưu bộ nhớ JVM Heap phù hợp cấu hình 8 GB RAM và khóa phiên bản gói bằng apt-mark hold.
- Thiết lập chính sách vòng đời dữ liệu OpenSearch ISM tự động xoay vòng và xóa dữ liệu sau 21 ngày cho hệ thống Data Streams wazuh-events-v5-* của Wazuh 5.0.0.
- Triển khai Wazuh Agent 5.0.0 kết nối qua cổng HTTPS/TCP 1517 trên AD-Server (192.168.10.10) và Win11-Endpoint (192.168.10.20), thu thập đầy đủ Sysmon, PowerShell, Windows Defender, Directory Service (riêng AD-Server), giám sát toàn vẹn tệp tin (FIM) và khóa Registry Run/RunOnce (cả mức hệ thống lẫn từng người dùng) mà không khai báo trùng kênh Security.
- Tiếp nhận nhật ký tường lửa pfSense (Syslog UDP 514) vào Wazuh-SIEM thông qua dịch vụ rsyslog (chỉ chấp nhận gói tin từ 192.168.100.1) kết hợp Wazuh Agent nội bộ trên máy chủ.
- Xác minh hoạt động của Vulnerability Detection, CIS Configuration Assessment (SCA) và xây dựng 7 Custom Sigma Rules gắn vào Detector trên Wazuh Dashboard phủ 6 kỹ thuật MITRE ATT&CK mục tiêu.
- Máy và IP liên quan:
  - Wazuh-SIEM (Ubuntu Server 24.04.5 LTS, 4 vCPU, 8 GB RAM, 60 GB Disk): 192.168.100.10/24, Gateway 192.168.100.1.
  - Host PC (SOC Analyst Console): 192.168.100.2/24 (VMnet1, truy cập Wazuh Dashboard qua https://192.168.100.10).
  - pfSense (Firewall): giao diện SOC 192.168.100.1/24 (đẩy Syslog UDP 514 về 192.168.100.10, mở Pass TCP 1517 từ LAN sang 192.168.100.10).
  - AD-Server (Domain Controller soc.local): 192.168.10.10/24.
  - Win11-Endpoint (Domain Workstation): 192.168.10.20/24.

## Phần A: Cài đặt Wazuh 5.0.0 All-in-One & Thiết lập ISM Retention 21 ngày

### Bước 1: Cài đặt Wazuh 5.0.0 All-in-One, Tối ưu JVM Heap & Khóa phiên bản gói

1. Đăng nhập SSH hoặc mở cửa sổ dòng lệnh của máy ảo Wazuh-SIEM (192.168.100.10) bằng tài khoản quản trị Ubuntu, đồng bộ múi giờ hệ thống về Asia/Ho_Chi_Minh (UTC+7) để khớp thời gian với pfSense và các máy Windows, sau đó tải trình cài đặt chính thức của Wazuh 5.0.0 và thực thi chế độ All-in-One:

```bash
sudo timedatectl set-timezone Asia/Ho_Chi_Minh
curl -sO https://packages.wazuh.com/production/5.x/installation-assistant/wazuh-install-5.0.0.sh
sudo bash ./wazuh-install-5.0.0.sh -a
```

2. Ghi nhận thông tin đăng nhập quản trị và dọn dẹp tệp cài đặt:
   - Ngay khi trình cài đặt hoàn tất, màn hình hiển thị tài khoản admin cùng mật khẩu khởi tạo (đồng thời được hệ thống lưu tại tệp /etc/wazuh-indexer/export/credentials.env trên máy chủ). Lưu lại mật khẩu này để đăng nhập Wazuh Dashboard.
   - Xóa tệp script cài đặt tại thư mục người dùng sau khi chạy xong:

```bash
rm -f ./wazuh-install-5.0.0.sh
```

3. Kiểm tra và hiệu chỉnh JVM Heap của Wazuh Indexer phù hợp máy ảo 8 GB RAM:
   - Gói cài đặt mặc định đặt mức JVM Heap là 1g. Trên mô hình All-in-One 8 GB RAM (chạy đồng thời Wazuh Indexer, Wazuh Manager 5.0 Engine, Wazuh Dashboard và Wazuh Agent nội bộ), mức cấp phát chuẩn theo khuyến nghị 1/4 tổng RAM là 2g (-Xms2g và -Xmx2g) để đảm bảo hiệu năng truy vấn OpenSearch mà vẫn chừa đủ 6 GB RAM cho hệ điều hành cùng tiến trình giải mã và cơ sở dữ liệu lỗ hổng CVE.
   - Cập nhật thông số trong /etc/wazuh-indexer/jvm.options và khởi động lại dịch vụ wazuh-indexer:

```bash
sudo sed -i 's/^-Xms.*/-Xms2g/; s/^-Xmx.*/-Xmx2g/' /etc/wazuh-indexer/jvm.options
sudo systemctl restart wazuh-indexer
sudo grep -E '^-Xm[sx]' /etc/wazuh-indexer/jvm.options
```

4. Khóa cứng phiên bản 3 gói nền tảng bằng apt-mark hold để ngăn lệnh cập nhật hệ điều hành tự động nâng cấp lệch phiên bản giữa các thành phần, sau đó kiểm tra trạng thái hoạt động:

```bash
sudo apt-mark hold wazuh-indexer wazuh-manager wazuh-dashboard
apt-mark showhold
sudo systemctl is-active wazuh-indexer wazuh-manager wazuh-dashboard
```

![Hoàn tất cài đặt Wazuh 5.0.0 All-in-One, cấu hình JVM Heap 2g và khóa gói apt-mark hold](../assets/images/03-wazuh/03-wazuh-install-complete.png)

5. Đăng nhập giao diện Wazuh Dashboard từ Host PC:
   - Trên Host PC (192.168.100.2), mở trình duyệt truy cập https://192.168.100.10 (chấp nhận cảnh báo chứng chỉ tự ký nội bộ).
   - Đăng nhập bằng Username là admin và mật khẩu đã lưu ở mục trên để vào trang tổng quan Wazuh 5.0.0 Dashboard.

![Giao diện trang chủ Wazuh 5.0.0 Dashboard sau khi đăng nhập](../assets/images/03-wazuh/03-wazuh-dashboard-home.png)

### Bước 2: Cấu hình Chính sách ISM Lưu trữ 21 ngày cho Data Streams wazuh-events-v5-*

Trên Wazuh 5.0.0, sự kiện không còn lưu thành từng chỉ mục ngày kiểu cũ mà ghi vào hệ thống OpenSearch Data Streams mang tiền tố wazuh-events-v5-* (với các chỉ mục nền .ds-wazuh-events-v5-*) gắn sẵn chính sách stream-events-policy. Vì OpenSearch không cho phép xóa chỉ mục nền đang ở trạng thái ghi (active write index), chính sách mẫu tại [configs/wazuh/ism-retention-policy.json](../configs/wazuh/ism-retention-policy.json) thiết lập xoay vòng (rollover) mỗi 1 ngày (min_index_age: 1d) và tự động xóa sau 20 ngày kể từ lúc xoay vòng (min_rollover_age: 20d), đảm bảo tổng vòng đời lưu trữ đúng 21 ngày và giữ ổ cứng 60 GB luôn an toàn.

1. Bật cờ bảo toàn cấu hình tùy chỉnh trên Wazuh-SIEM để dịch vụ wazuh-indexer không ghi đè lại chính sách mặc định sau mỗi lần khởi động lại (nếu tệp /etc/wazuh-indexer/wazuh-indexer-setup/setup.yml có mục stream-events-policy, đổi thuộc tính custom sang true):

```bash
sudo sed -i '/stream-events-policy:/,/custom:/ s/custom: false/custom: true/' /etc/wazuh-indexer/wazuh-indexer-setup/setup.yml
```

2. Cập nhật chính sách trên giao diện Wazuh Dashboard:
   - Mở Menu (☰) ở góc trên bên trái → chọn Indexer management → Index Management → chọn State management policies.
   - Nhấn vào chính sách stream-events-policy → chọn Edit → chọn JSON editor.
   - Mở tệp [configs/wazuh/ism-retention-policy.json](../configs/wazuh/ism-retention-policy.json), sao chép toàn bộ policy trong tệp và thay thế toàn bộ policy gốc → nhấn Update.

![Chính sách ISM stream-events-policy lưu trữ 21 ngày trên Wazuh Dashboard](../assets/images/03-wazuh/03-wazuh-ism-policy-21d.png)

3. Áp dụng ngay cho các chỉ mục nền hiện hữu:
   - Chuyển sang mục Policy managed indexes (bật công tắc Show data stream indexes ở bên phải ô tìm kiếm nếu muốn quan sát danh sách chỉ mục), sau đó nhấn nút Change policy ở góc trên bên phải:
     - Ô Managed indices: nhập .ds-wazuh-events-v5-* rồi nhấn Enter để tạo thẻ wildcard (không áp dụng cho các chỉ mục khác như findings, metrics hay raw-events).
     - Ô State filters: để trống.
     - Mục New policy: chọn stream-events-policy và giữ tùy chọn Keep indices in their current state after the policy takes effect → nhấn Change.

![Áp dụng chính sách stream-events-policy cho chỉ mục .ds-wazuh-events-v5-*](../assets/images/03-wazuh/03-wazuh-ism-apply-indices.png)

## Phần B: Triển khai Wazuh Agent 5.0.0 trên AD-Server & Win11-Endpoint

### Bước 3: Khởi tạo Enrollment Token và Cài đặt Wazuh Agent 5.0.0 qua cổng 1517/TCP

1. Trên giao diện Wazuh Dashboard (từ Host PC), vào Menu (☰) → Agents management → Summary → nhấn Deploy new agent để tạo khóa đăng ký cho từng máy Windows:
   - Bước chọn hệ điều hành: chọn Windows (MSI 64-bit).
   - Mục Server address: nhập 192.168.100.10, giữ nguyên cổng mặc định 1517 (HTTPS/TCP) và path prefix /wazuh-manager/.
   - Mục Enrollment token: nhấn Generate new token (giữ mặc định phần Advanced options, không cần chỉnh thêm).
   - Mục Agent name: nhập AD-Server (lặp lại quy trình tương tự để tạo token riêng cho Win11-Endpoint). Dashboard sẽ hiển thị sẵn lệnh PowerShell kèm chuỗi WAZUH_ENROLLMENT_TOKEN thực tế để sao chép chạy trực tiếp, hoặc sao chép chuỗi token thay vào vị trí xxxx... trong lệnh mẫu bên dưới.
2. Trên máy ảo AD-Server (192.168.10.10), mở Windows PowerShell (Run as Administrator) và chạy lệnh tải bộ cài Wazuh Agent 5.0.0 kèm Enrollment Token đã chọn nút Show để xem (thay xxxx... bằng token thực tế):

```powershell
Invoke-WebRequest -Uri https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi -OutFile $env:tmp\wazuh-agent-5.0.0.msi; msiexec.exe /i $env:tmp\wazuh-agent-5.0.0.msi /q WAZUH_ENROLLMENT_TOKEN='xxxx...' WAZUH_AGENT_NAME='AD-Server' | Out-Null; if ($LASTEXITCODE -ne 0) { Write-Error "The installation failed with exit code $LASTEXITCODE." }
NET START Wazuh
```

![Dịch vụ Wazuh Agent 5.0.0 hoạt động trên AD-Server](../assets/images/03-wazuh/03-ad-server-agent-running.png)

3. Trên máy ảo Win11-Endpoint (192.168.10.20), mở Windows PowerShell (Run as Administrator) và thực hiện tương tự với tên Win11-Endpoint (thay xxxx... bằng chuỗi Enrollment Token lấy từ Dashboard):

```powershell
Invoke-WebRequest -Uri https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi -OutFile $env:tmp\wazuh-agent-5.0.0.msi; msiexec.exe /i $env:tmp\wazuh-agent-5.0.0.msi /q WAZUH_ENROLLMENT_TOKEN='xxxx...' WAZUH_AGENT_NAME='Win11-Endpoint' | Out-Null; if ($LASTEXITCODE -ne 0) { Write-Error "The installation failed with exit code $LASTEXITCODE." }
NET START Wazuh
```

![Cài đặt và khởi chạy dịch vụ Wazuh Agent 5.0.0 trên Win11-Endpoint](../assets/images/03-wazuh/03-win11-endpoint-agent-running.png)

### Bước 4: Cấu hình Tập trung Kênh Log Mở rộng, FIM & Registry Run/RunOnce qua Wazuh Dashboard

Thay vì mở Notepad chỉnh tay tệp ossec.conf trên từng máy Windows, ta quản lý tập trung bằng tính năng Agent Groups (agent.conf) ngay trên Wazuh Dashboard. Mặc định mỗi Windows Agent đã thu thập sẵn 3 kênh Application, Security (kèm bộ lọc loại nhiễu không chặn các Event ID mục tiêu 4698, 4769, 4662) và System trong ossec.conf cục bộ; tệp agent.conf của nhóm sẽ được tự động gộp thêm vào mà không khai báo trùng kênh Security, đồng thời Wazuh Manager tự đẩy cấu hình và tự khởi động lại dịch vụ Agent (nhờ tùy chọn auto_restart mặc định là yes). Bản tham chiếu đầy đủ được lưu tại [configs/wazuh/ossec-sanitized.conf](../configs/wazuh/ossec-sanitized.conf).

1. Tạo nhóm cấu hình chung cho các máy Windows (windows-endpoints):
   - Trên Wazuh Dashboard, mở Menu (☰) → Agents management → Groups → nhấn Add new group.
   - Nhập tên nhóm là windows-endpoints → nhấn Save new group.
   - Mở nhóm windows-endpoints → chuyển sang tab Files → nhấn Edit group configuration (biểu tượng bút chì bên cạnh agent.conf).
   - Dán khối cấu hình bổ sung 3 kênh nhật ký Sysmon, PowerShell, Windows Defender cùng giám sát toàn vẹn tệp tin (FIM) thời gian thực và nhánh Registry Run / RunOnce bên dưới → nhấn Save:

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

  <syscheck>
    <disabled>no</disabled>
    <directories check_all="yes" realtime="yes">C:\Users\Public</directories>
    <directories check_all="yes" realtime="yes">C:\Windows\Temp</directories>
    <directories check_all="yes" realtime="yes">C:\Windows\Tasks</directories>
    <directories check_all="yes" realtime="yes">C:\Windows\System32\Tasks</directories>
    <windows_registry arch="both">HKEY_LOCAL_MACHINE\Software\Microsoft\Windows\CurrentVersion\Run</windows_registry>
    <windows_registry arch="both">HKEY_LOCAL_MACHINE\Software\Microsoft\Windows\CurrentVersion\RunOnce</windows_registry>
    <windows_registry arch="both">HKEY_USERS\*\Software\Microsoft\Windows\CurrentVersion\Run</windows_registry>
    <windows_registry arch="both">HKEY_USERS\*\Software\Microsoft\Windows\CurrentVersion\RunOnce</windows_registry>
  </syscheck>
</agent_config>
```

![Cấu hình tập trung agent.conf của nhóm windows-endpoints](../assets/images/03-wazuh/03-wazuh-group-windows-endpoints-conf.png)

   - Chuyển sang tab Agents của nhóm windows-endpoints → nhấn Manage agents → chọn cả hai máy AD-Server và Win11-Endpoint → nhấn Apply changes.

![Gán AD-Server và Win11-Endpoint vào nhóm windows-endpoints](../assets/images/03-wazuh/03-wazuh-group-windows-endpoints-agents.png)

2. Tạo nhóm cấu hình bổ sung riêng cho Domain Controller (ad-dc):
   - Quay lại Menu (☰) → Agents management → Groups → nhấn Add new group → nhập tên ad-dc → nhấn Save new group.
   - Mở nhóm ad-dc → tab Files → nhấn Edit group configuration và dán khối thu thập kênh Directory Service bên dưới → nhấn Save:

```xml
<agent_config os="Windows">
  <localfile>
    <location>Directory Service</location>
    <log_format>eventchannel</log_format>
  </localfile>
</agent_config>
```

![Cấu hình tập trung agent.conf thu thập kênh Directory Service của nhóm ad-dc](../assets/images/03-wazuh/03-wazuh-group-ad-dc-conf.png)

   - Chuyển sang tab Agents của nhóm ad-dc → nhấn Manage agents → chọn riêng máy AD-Server → nhấn Apply changes (Wazuh hỗ trợ một Agent thuộc nhiều nhóm cùng lúc và tự động gộp cấu hình).

![Gán riêng AD-Server vào nhóm ad-dc](../assets/images/03-wazuh/03-wazuh-group-ad-dc-agents.png)

3. Kiểm tra đồng bộ cấu hình và luồng dữ liệu trên Wazuh Dashboard:
   - Vào Menu (☰) → Agents management → Summary: chờ khoảng 1 phút để xác nhận cả AD-Server và Win11-Endpoint ở trạng thái Active và hiển thị đúng nhóm đã gán.

![Hai máy Windows AD-Server và Win11-Endpoint ở trạng thái Active đúng nhóm đã gán](../assets/images/03-wazuh/03-wazuh-windows-agents-active.png)

   - Vào Menu (☰) → Explore → Discover, chọn nguồn dữ liệu wazuh-events-v5-system-activity*, bấm dấu + thêm các cột wazuh.agent.name, event.code, process.command_line ở danh sách trường bên trái và lọc thử trên thanh DQL để xác nhận đầy đủ các nhóm sự kiện Sysmon (1, 3, 10, 11), PowerShell (4104) và Windows Security (4624, 4688, 4662, 4698, 4769) đều hội tụ về đúng luồng dữ liệu mà Detector giám sát:

```text
event.code : ("1" or "3" or "10" or "11" or "4104" or "4624" or "4662" or "4688" or "4698" or "4769")
```

![Nhật ký Sysmon, Windows Security và FIM từ máy Windows đổ về Explore → Discover](../assets/images/03-wazuh/03-wazuh-windows-events-discover.png)

## Phần C: Tiếp nhận Syslog Tường lửa pfSense (UDP 514) qua rsyslog & Local Agent

Do Wazuh Manager 5.0.0 đã gỡ bỏ hoàn toàn cơ chế lắng nghe Remote Syslog trực tiếp và cơ chế tự giám sát nội bộ (agent 000), nhật ký Firewall Events từ pfSense (192.168.100.1) đẩy qua UDP 514 được dịch vụ rsyslog trên Ubuntu tiếp nhận vào tệp /var/log/pfsense.log (chỉ cho phép duy nhất IP nguồn 192.168.100.1) và chuyển tiếp vào Manager bằng gói wazuh-agent cài đặt nội bộ trên chính máy chủ Wazuh-SIEM.

### Bước 5: Cấu hình rsyslog Chỉ Nhận UDP 514 từ pfSense (192.168.100.1)

1. Trên máy chủ Wazuh-SIEM (192.168.100.10), tạo sẵn tệp nhật ký /var/log/pfsense.log cấp quyền cho dịch vụ rsyslog (syslog:adm) và thiết lập xoay vòng tệp bằng logrotate để tránh đầy ổ cứng:

```bash
sudo touch /var/log/pfsense.log
sudo chown syslog:adm /var/log/pfsense.log
sudo chmod 640 /var/log/pfsense.log
```

```bash
sudo tee /etc/logrotate.d/pfsense > /dev/null << 'EOF'
/var/log/pfsense.log {
    daily
    rotate 21
    compress
    delaycompress
    missingok
    notifempty
    create 0640 syslog adm
    postrotate
        /usr/lib/rsyslog/rsyslog-rotate
    endscript
}
EOF
```

2. Tạo tệp cấu hình /etc/rsyslog.d/10-pfsense.conf theo đúng mẫu tại [configs/wazuh/rsyslog-pfsense.conf](../configs/wazuh/rsyslog-pfsense.conf) (mở cổng UDP 514 trên địa chỉ 192.168.100.10 vào một ruleset tách biệt, chỉ ghi ra /var/log/pfsense.log nếu địa chỉ nguồn là 192.168.100.1 và loại bỏ mọi gói tin từ IP khác), sau đó khởi động lại rsyslog:

```bash
sudo tee /etc/rsyslog.d/10-pfsense.conf > /dev/null << 'EOF'
module(load="imudp")

ruleset(name="pfsense_udp") {
    if ($fromhost-ip == "192.168.100.1") then {
        action(type="omfile" file="/var/log/pfsense.log" template="RSYSLOG_TraditionalFileFormat")
    }
    stop
}

input(type="imudp" address="192.168.100.10" port="514" ruleset="pfsense_udp")
EOF
sudo systemctl restart rsyslog
sudo ss -ulpn | grep ':514 '
```

![Cấu hình rsyslog lắng nghe cổng UDP 514 trên địa chỉ 192.168.100.10](../assets/images/03-wazuh/03-wazuh-rsyslog-udp514.png)

### Bước 6: Cài đặt Wazuh Agent Nội bộ trên Wazuh-SIEM & Cấu hình Đọc /var/log/pfsense.log qua Dashboard

1. Trên Wazuh Dashboard, vào Menu (☰) → Agents management → Summary → nhấn Deploy new agent: chọn Linux (DEB amd64), nhập Server address 192.168.100.10, nhấn Generate new token, đặt Agent name là Wazuh-SIEM và sao chép lệnh cài đặt (hoặc chuỗi WAZUH_ENROLLMENT_TOKEN).
2. Trên cửa sổ dòng lệnh của Wazuh-SIEM, chạy lệnh cài đặt gói wazuh-agent 5.0.0 theo đúng mẫu sinh từ Dashboard (thay xxxx... bằng token thực tế), bật dịch vụ và khóa cứng phiên bản gói bằng apt-mark hold:

```bash
sudo wget -qO /usr/share/keyrings/wazuh.asc https://packages.wazuh.com/key/GPG-KEY-WAZUH && sudo chmod 644 /usr/share/keyrings/wazuh.asc && wget https://packages.wazuh.com/production/5.x/apt/pool/main/w/wazuh-agent/wazuh-agent_5.0.0_amd64.deb && d=$(mktemp -d) && chmod 755 $d && echo "deb [signed-by=/usr/share/keyrings/wazuh.asc] https://packages.wazuh.com/production/5.x/apt stable main" > $d/wazuh.list && echo "Dir::Etc::SourceList \"$d/wazuh.list\"; Dir::Etc::SourceParts \"$d/lists\"; Dir::State::Lists \"$d/lists\"; Dir::Cache \"$d\";" > $d/apt.conf && sudo mkdir -m 755 $d/lists $d/lists/partial && sudo apt-get update -qq -c $d/apt.conf && echo "$(sudo apt-cache -c $d/apt.conf show wazuh-agent | awk -v f=/wazuh-agent_5.0.0_amd64.deb '/^Filename:/{x=substr($2,length($2)-length(f)+1)==f} /^$/{x=0} x&&/^SHA256:/{print $2}')  wazuh-agent_5.0.0_amd64.deb" | sha256sum -c --quiet && sudo rm -rf $d && sudo WAZUH_ENROLLMENT_TOKEN='xxxx...' WAZUH_AGENT_NAME='Wazuh-SIEM' dpkg -i ./wazuh-agent_5.0.0_amd64.deb
sudo systemctl daemon-reload
sudo systemctl enable wazuh-agent
sudo systemctl start wazuh-agent
sudo apt-mark hold wazuh-agent
rm -f ./wazuh-agent_5.0.0_amd64.deb
```

![Cài đặt và khóa phiên bản gói wazuh-agent nội bộ trên Wazuh-SIEM](../assets/images/03-wazuh/03-wazuh-local-agent-install.png)

3. Cấu hình đọc tệp /var/log/pfsense.log tập trung trực tiếp trên Wazuh Dashboard (không cần sửa thủ công /var/ossec/etc/ossec.conf):
   - Vào Menu (☰) → Agents management → Groups → nhấn Add new group → nhập tên nhóm pfsense-syslog → nhấn Save new group.
   - Mở nhóm pfsense-syslog → chuyển sang tab Files → nhấn Edit group configuration (biểu tượng bút chì bên cạnh agent.conf) và dán khối XML bên dưới → nhấn Save:

```xml
<agent_config os="Linux">
  <localfile>
    <log_format>syslog</log_format>
    <location>/var/log/pfsense.log</location>
  </localfile>
</agent_config>
```

![Cấu hình tập trung agent.conf đọc /var/log/pfsense.log của nhóm pfsense-syslog](../assets/images/03-wazuh/03-wazuh-group-pfsense-syslog-conf.png)

   - Chuyển sang tab Agents → nhấn Manage agents → chọn máy Wazuh-SIEM → nhấn Apply changes (Agent sẽ tự đồng bộ cấu hình và tự khởi động lại).

![Gán máy chủ Wazuh-SIEM vào nhóm pfsense-syslog](../assets/images/03-wazuh/03-wazuh-group-pfsense-syslog-agents.png)

4. Bật lưu trữ sự kiện chưa phân loại (Index unclassified events) cho log pfSense filterlog trên Wazuh Dashboard:
   - Mặc định Wazuh 5.0.0 tự động loại bỏ các dòng nhật ký chưa có bộ giải mã Integration tích hợp sẵn (như pfSense filterlog). Để thu nhận đầy đủ vào luồng wazuh-events-v5-unclassified:
   - Mở Menu (☰) → Ruleset management → Overview.
   - Đảm bảo bộ chọn Space ở góc trên là Standard → nhấn Space actions → chọn Edit.
   - Bật công tắc Index unclassified events → nhấn Save.

![Bật tùy chọn Index unclassified events trên Space Standard](../assets/images/03-wazuh/03-wazuh-index-unclassified-events.png)

5. Kiểm tra kết quả trên giao diện Wazuh Dashboard:
   - Mở Menu (☰) → Agents management → Summary: xác nhận cả 3 Agent (AD-Server, Win11-Endpoint, Wazuh-SIEM) đều hiển thị trạng thái Active.

![Cả 3 Agent AD-Server, Win11-Endpoint và Wazuh-SIEM hoạt động ở trạng thái Active](../assets/images/03-wazuh/03-wazuh-agents-active.png)

   - Mở Menu (☰) → Explore → Discover, chọn nguồn dữ liệu wazuh-events-v5* (hoặc wazuh-events-v5-unclassified*) và nhập truy vấn lọc theo đường dẫn tệp trên thanh DQL để xác nhận nhật ký chặn/cho phép từ tường lửa pfSense (192.168.100.1) đã được thu thập thành công (lưu ý trên luồng unclassified, trường event.original chỉ lưu hiển thị chứ không đánh chỉ mục tìm toàn văn theo từ khóa filterlog):

```text
wazuh.protocol.location : "/var/log/pfsense.log"
```

![Nhật ký tường lửa pfSense filterlog hiển thị trên Explore → Discover](../assets/images/03-wazuh/03-wazuh-pfsense-syslog-discover.png)

## Phần D: Xác minh FIM, Vulnerability Detection & CIS SCA trên Dashboard

Trong Wazuh 5.0.0, module Vulnerability Detection đã được bật mặc định trong /etc/wazuh-manager/wazuh-manager.conf và tự động đối chiếu danh mục phần mềm, bản vá (syscollector) do các Agent gửi về.

### Bước 7: Kiểm tra FIM, Vulnerability Detection và CIS SCA

1. Kiểm tra giám sát toàn vẹn tệp tin và Registry (FIM):
   - Trên Wazuh Dashboard, mở Menu (☰) → Endpoint security → File Integrity Monitoring.
   - Chọn Agent Win11-Endpoint (hoặc AD-Server) → chuyển sang tab Inventory lọc path để xác nhận lập chỉ mục cho C:\Users\Public, C:\Windows\Temp, C:\Windows\Tasks, C:\Windows\System32\Tasks cùng các nhánh Registry Run và RunOnce (cả HKEY_LOCAL_MACHINE lẫn HKEY_USERS\*).

![Giao diện File Integrity Monitoring ghi nhận giám sát C:\Users\Public, C:\Windows\Tasks và C:\Windows\Temp](../assets/images/03-wazuh/03-wazuh-fim-inventory.png)

2. Kiểm tra phát hiện lỗ hổng phần mềm và hệ điều hành (Vulnerability Detection):
   - Mở Menu (☰) → Threat intelligence → Vulnerability Detection.
   - Lọc theo Agent AD-Server (hoặc Win11-Endpoint) để kiểm tra bảng tổng hợp mức độ nghiêm trọng (Critical, High, Medium, Low) và danh sách mã CVE được phát hiện trên từng máy.

![Giao diện Vulnerability Detection hiển thị danh mục lỗ hổng CVE trên AD-Server](../assets/images/03-wazuh/03-wazuh-vulnerability-detection.png)

3. Kiểm tra đánh giá tuân thủ cấu hình an toàn (CIS SCA):
   - Mở Menu (☰) → Endpoint security → Configuration Assessment.
   - Chọn AD-Server để xem báo cáo CIS Microsoft Windows Server 2022 Benchmark, hoặc Win11-Endpoint để xem báo cáo CIS Microsoft Windows 11 Enterprise Benchmark (tỷ lệ Pass / Fail / Score).

![Giao diện Configuration Assessment hiển thị kết quả quét CIS Microsoft Windows Server 2022 Benchmark v2.0.0](../assets/images/03-wazuh/03-wazuh-sca-benchmark.png)

## Phần E: Thiết lập 7 Custom Sigma Rules & Security Analytics Detector

Trên Wazuh 5.0.0, các luật phát hiện tùy chỉnh được xây dựng theo chuẩn YAML Sigma ánh xạ trực tiếp vào trường Wazuh Common Schema (WCS) trong phân hệ Ruleset management và gắn vào Detector quét trên luồng dữ liệu wazuh-events-v5-system-activity (nơi hội tụ toàn bộ nhật ký Windows Security, Sysmon và PowerShell).

### Danh mục 7 Luật Sigma trong kho cấu hình

| Tệp cấu hình trong configs/wazuh/sigma-rules/ | MITRE ID | Kỹ thuật phát hiện | Logic WCS, Điều kiện lọc nhiễu & Lưu ý phạm vi |
|---|---|---|---|
| [t1059-001-powershell.yml](../configs/wazuh/sigma-rules/t1059-001-powershell.yml) | T1059.001 | PowerShell | Bắt PowerShell ScriptBlock (event.code 4104) hoặc tiến trình powershell.exe/pwsh.exe (Sysmon event.code 1) chứa cờ mã hóa tách khoảng trắng (-e , -ec , -enc , -EncodedCommand ) tránh khớp nhầm -Encoding, kèm từ khóa tải/thực thi ẩn (\|iex, DownloadString). Các lệnh làm rối sâu lọt qua dòng lệnh vẫn được lớp 4104 bổ trợ |
| [t1105-ingress-tool-transfer.yml](../configs/wazuh/sigma-rules/t1105-ingress-tool-transfer.yml) | T1105 | Ingress Tool Transfer | Kết hợp Sysmon event.code 1 (certutil urlcache, bitsadmin, Start-BitsTransfer, Invoke-WebRequest/iwr, curl), event.code 3 (kết nối mạng từ certutil.exe, mshta.exe) và event.code 11 (tạo tệp tại Public/Temp, tách riêng thư mục người dùng của PowerShell và loại trừ __PSScriptPolicyTest_ để tránh nhiễu nạp module) |
| [t1003-001-lsass-memory.yml](../configs/wazuh/sigma-rules/t1003-001-lsass-memory.yml) | T1003.001 | LSASS Memory | Bắt Sysmon event.code 10 nhắm đích danh TargetImage lsass.exe kèm danh sách quyền đọc bộ nhớ nhạy cảm (GrantedAccess 0x1010, 0x1410, 0x1438, 0x143a, 0x1fffff, 0x1f0fff, 0x1f1fff) và chỉ loại trừ đúng đường dẫn gốc của Windows Defender MsMpEng.exe |
| [t1053-005-scheduled-task.yml](../configs/wazuh/sigma-rules/t1053-005-scheduled-task.yml) | T1053.005 | Scheduled Task (Security) | Bắt sự kiện tạo tác vụ lập lịch qua Windows Security event.code 4698 (mức medium), bao phủ cả trường hợp tạo tác vụ trực tiếp qua COM/RPC không gọi tiện ích dòng lệnh |
| [t1053-005-scheduled-task-sysmon.yml](../configs/wazuh/sigma-rules/t1053-005-scheduled-task-sysmon.yml) | T1053.005 | Scheduled Task (Sysmon) | Bắt trực tiếp tiến trình tạo tác vụ lập lịch qua Sysmon event.code 1 (mức high) khi thực thi schtasks.exe /create hoặc cmdlet PowerShell Register-ScheduledTask / New-ScheduledTaskAction |
| [t1558-003-kerberoasting.yml](../configs/wazuh/sigma-rules/t1558-003-kerberoasting.yml) | T1558.003 | Kerberoasting | Bắt yêu cầu vé Kerberos TGS cấp thành công (event.code 4769, Failure Code 0x0) trên AD-Server có Ticket Encryption Type dùng RC4 yếu (0x17, 0x18), loại trừ dịch vụ krbtgt và SPN tài khoản máy ($). Không bao phủ biến thể Kerberoasting ép dùng vé AES |
| [t1003-006-dcsync.yml](../configs/wazuh/sigma-rules/t1003-006-dcsync.yml) | T1003.006 | DCSync | Bắt Security event.code 4662 trên AD-Server truy xuất 1 trong 3 GUID quyền đồng bộ mở rộng AD (1131f6aa-..., 1131f6ad-..., 89e95b76-...), chỉ loại trừ đích danh tài khoản máy Domain Controller (AD-Server$) và SYSTEM để không bỏ lọt hành vi DCSync từ tài khoản máy trạm khác |

### Bước 8: Tạo Integration, Nhập 7 Sigma Rules và Kích hoạt Detector trên Dashboard

1. Tạo Integration tùy chỉnh trong không gian Draft:
   - Trên Wazuh Dashboard, mở Menu (☰) → Ruleset management → Overview.
   - Bộ chọn Space chuyển về trạng thái Draft.
   - Ở tab Integrations, nhấn nút Actions ở bên phải thanh tìm kiếm → chọn Create:
     - Title: nhập windows-soc (trùng khớp với giá trị logsource.product trong 7 tệp YAML).
     - Category: chọn System Activity.
     - Author: nhập SOC Home Lab.
     - Giữ bật công tắc Enabled → nhấn Create integration ở góc dưới bên phải.
2. Nhập 7 tệp luật Sigma vào hệ thống:
   - Vào Menu (☰) → Ruleset management → Rules (trong không gian Draft).
   - Nhấn Actions → chọn Create, sau đó mở trình soạn thảo YAML.
   - Chọn Integration: windows-soc, lần lượt mở từng tệp trong thư mục configs/wazuh/sigma-rules/ (t1059-001-powershell.yml, t1105-ingress-tool-transfer.yml, t1003-001-lsass-memory.yml, t1053-005-scheduled-task.yml, t1053-005-scheduled-task-sysmon.yml, t1558-003-kerberoasting.yml, t1003-006-dcsync.yml), sao chép nguyên nội dung YAML dán vào khung soạn thảo và nhấn Save cho đến khi đủ cả 7 luật.
3. Đưa bộ luật từ Draft lên không gian vận hành Custom:
   - Quay lại Menu (☰) → Ruleset management → Overview (đang ở Space: Draft).
   - Nhấn Space actions → chọn Promote to → chọn chuyển Integration windows-soc kèm 7 luật sang không gian Test và xác nhận.
   - Đổi bộ chọn Space ở góc trên sang Test → nhấn Space actions → chọn Promote to → chuyển tiếp lên không gian Custom và xác nhận.
   - Đổi bộ chọn Space sang Custom và mở tab Rules để kiểm tra cả 7 luật đã hiện diện đầy đủ ở trạng thái Enabled.

![Danh sách 7 Custom Sigma Rules thuộc Integration windows-soc ở trạng thái Enabled trong không gian Custom](../assets/images/03-wazuh/03-wazuh-sigma-rules-custom.png)

4. Khởi tạo và kích hoạt Detector quét luồng sự kiện:
   - Mở Menu (☰) → Ruleset management → Detectors → nhấn Create detector:
     - Name: nhập windows-soc-detector.
     - Data source / Index pattern: chọn wazuh-events-v5-system-activity.
     - Space: chọn Custom → Integration: chọn windows-soc.
     - Tích chọn toàn bộ 7 luật Sigma của dự án và bật trạng thái kích hoạt (Enabled), thiết lập chu kỳ quét 1 phút → nhấn Create.
   - Kiểm tra danh sách tại Ruleset management → Detectors để xác nhận windows-soc-detector đang ở trạng thái Active (mọi cảnh báo phát hiện khi chạy giả lập tấn công ở Phần 4 sẽ tự động ghi vào luồng wazuh-findings-v5-system-activity và hiển thị trực quan tại Menu (☰) → Threat intelligence → Threat Hunting).

![Detector windows-soc-detector gắn với wazuh-events-v5-system-activity kích hoạt đủ 7 luật phát hiện](../assets/images/03-wazuh/03-wazuh-detector-active.png)
