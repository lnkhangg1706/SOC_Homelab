# Bước 03: Triển khai Wazuh 5.0.0 SIEM, ISM Retention, Agents, rsyslog & 6 Sigma Detectors

## Mục tiêu

- Triển khai Wazuh 5.0.0 All-in-One (Wazuh Indexer, Wazuh Manager, Wazuh Dashboard) trên máy chủ Wazuh-SIEM (192.168.100.10), tối ưu bộ nhớ JVM Heap phù hợp cấu hình 8 GB RAM và khóa phiên bản gói bằng apt-mark hold.
- Thiết lập chính sách vòng đời dữ liệu OpenSearch ISM tự động xoay vòng và xóa dữ liệu sau 21 ngày cho hệ thống Data Streams wazuh-events-v5-* của Wazuh 5.0.0.
- Triển khai Wazuh Agent 5.0.0 kết nối qua cổng HTTPS/TCP 1517 trên AD-Server (192.168.10.10) và Win11-Endpoint (192.168.10.20), thu thập đầy đủ Sysmon, PowerShell, Windows Defender, Directory Service (riêng AD-Server), giám sát toàn vẹn tệp tin (FIM) và khóa Registry Run/RunOnce mà không khai báo trùng kênh Security.
- Tiếp nhận nhật ký tường lửa pfSense (Syslog UDP 514) vào Wazuh-SIEM thông qua dịch vụ rsyslog (chỉ chấp nhận gói tin từ 192.168.100.1) kết hợp Wazuh Agent nội bộ trên máy chủ.
- Xác minh hoạt động của Vulnerability Detection, CIS Configuration Assessment (SCA) và xây dựng 6 Custom Sigma Rules gắn vào Detector trên Wazuh Dashboard phủ 6 kỹ thuật MITRE ATT&CK mục tiêu.
- Máy và IP liên quan:
  - Wazuh-SIEM (Ubuntu Server 24.04.5 LTS, 4 vCPU, 8 GB RAM, 60 GB Disk): 192.168.100.10/24, Gateway 192.168.100.1.
  - Host PC (SOC Analyst Console): 192.168.100.2/24 (VMnet1, truy cập Wazuh Dashboard qua https://192.168.100.10).
  - pfSense (Firewall): giao diện SOC 192.168.100.1/24 (đẩy Syslog UDP 514 về 192.168.100.10, mở Pass TCP 1517 từ LAN sang 192.168.100.10).
  - AD-Server (Domain Controller soc.local): 192.168.10.10/24.
  - Win11-Endpoint (Domain Workstation): 192.168.10.20/24.

## Phần A: Cài đặt Wazuh 5.0.0 All-in-One & Thiết lập ISM Retention 21 ngày

### Bước 1: Cài đặt Wazuh 5.0.0 All-in-One, Tối ưu JVM Heap & Khóa phiên bản gói

1. Đăng nhập SSH hoặc mở cửa sổ dòng lệnh của máy ảo Wazuh-SIEM (192.168.100.10) bằng tài khoản quản trị Ubuntu, tải trình cài đặt chính thức của Wazuh 5.0.0 và thực thi cài đặt chế độ All-in-One:

```bash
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

<!-- ẢNH CẦN CHỤP: Kết quả kiểm tra JVM Heap 2g, apt-mark showhold và 3 dịch vụ Wazuh 5.0.0 active trên Wazuh-SIEM (assets/images/03-wazuh/03-wazuh-install-complete.png) -->

5. Đăng nhập giao diện Wazuh Dashboard từ Host PC:
   - Trên Host PC (192.168.100.2), mở trình duyệt truy cập https://192.168.100.10 (chấp nhận cảnh báo chứng chỉ tự ký nội bộ).
   - Đăng nhập bằng Username là admin và mật khẩu đã lưu ở mục trên để vào trang tổng quan Wazuh 5.0.0 Dashboard.

<!-- ẢNH CẦN CHỤP: Giao diện trang chủ Wazuh 5.0.0 Dashboard đăng nhập thành công trên https://192.168.100.10 (assets/images/03-wazuh/03-wazuh-dashboard-home.png) -->

### Bước 2: Cấu hình Chính sách ISM Lưu trữ 21 ngày cho Data Streams wazuh-events-v5-*

Trên Wazuh 5.0.0, sự kiện không còn lưu thành từng chỉ mục ngày kiểu cũ mà ghi vào hệ thống OpenSearch Data Streams mang tiền tố wazuh-events-v5-* (với các chỉ mục nền .ds-wazuh-events-v5-*) gắn sẵn chính sách stream-events-policy. Vì OpenSearch không cho phép xóa chỉ mục nền đang ở trạng thái ghi (active write index), chính sách mẫu tại [configs/wazuh/ism-retention-policy.json](../configs/wazuh/ism-retention-policy.json) thiết lập xoay vòng (rollover) mỗi 1 ngày (min_index_age: 1d) và tự động xóa sau 20 ngày kể từ lúc xoay vòng (min_rollover_age: 20d), đảm bảo tổng vòng đời lưu trữ đúng 21 ngày và giữ ổ cứng 60 GB luôn an toàn.

1. Bật cờ bảo toàn cấu hình tùy chỉnh trên Wazuh-SIEM để dịch vụ wazuh-indexer không ghi đè lại chính sách mặc định sau mỗi lần khởi động lại (nếu tệp /etc/wazuh-indexer/wazuh-indexer-setup/setup.yml có mục stream-events-policy, đổi thuộc tính custom sang true):

```bash
sudo sed -i '/stream-events-policy:/,/custom:/ s/custom: false/custom: true/' /etc/wazuh-indexer/wazuh-indexer-setup/setup.yml
```

2. Cập nhật chính sách trên giao diện Wazuh Dashboard:
   - Mở Menu (☰) ở góc trên bên trái → chọn Indexer management → Index Management → chọn State management policies.
   - Nhấn vào chính sách stream-events-policy → chọn Edit → chọn JSON editor.
   - Mở tệp [configs/wazuh/ism-retention-policy.json](../configs/wazuh/ism-retention-policy.json), sao chép phần cấu hình trạng thái hot (rollover min_index_age: 1d, chuyển tiếp sang delete với min_rollover_age: 20d) và trạng thái delete cập nhật vào nội dung policy → nhấn Update.
3. Áp dụng ngay cho các chỉ mục nền hiện hữu:
   - Chuyển sang mục Policy managed indexes (ở cột menu bên trái, ngay dưới State management policies) và bật công tắc Show data stream indexes ở góc phải ô tìm kiếm để kiểm tra danh sách chỉ mục.
   - Nhấn nút Change policy ở góc trên bên phải:
     - Ô Managed indices: nhập .ds-wazuh-events-v5-* rồi nhấn Enter để tạo thẻ wildcard (không áp dụng cho các chỉ mục khác như findings, metrics hay raw-events).
     - Ô State filters: để trống.
     - Mục New policy: chọn stream-events-policy và giữ tùy chọn Keep indices in their current state after the policy takes effect → nhấn Change.

<!-- ẢNH CẦN CHỤP: Chính sách ISM stream-events-policy hiển thị chu kỳ 1d rollover + 20d delete (tổng 21 ngày) trên Wazuh Dashboard (assets/images/03-wazuh/03-wazuh-ism-policy-21d.png) -->

## Phần B: Triển khai Wazuh Agent 5.0.0 trên AD-Server & Win11-Endpoint

### Bước 3: Khởi tạo Enrollment Token và Cài đặt Wazuh Agent 5.0.0 qua cổng 1517/TCP

1. Trên giao diện Wazuh Dashboard (từ Host PC), vào Menu (☰) → Agents management → Summary → nhấn Deploy new agent:
   - Bước chọn hệ điều hành: chọn Windows (MSI 64-bit).
   - Server address: nhập 192.168.100.10 (giao thức kết nối và đăng ký đều đi qua cổng hợp nhất HTTPS/TCP 1517 đã mở trên pfSense).
   - Đặt Agent name lần lượt là AD-Server (cho máy chủ Domain Controller) và Win11-Endpoint (cho máy trạm Windows 11).
   - Sao chép chuỗi khóa đăng ký WAZUH_ENROLLMENT_TOKEN hiển thị trên màn hình (trong khối lệnh mẫu bên dưới ký hiệu là CHANGE_ME).
2. Trên máy ảo AD-Server (192.168.10.10), mở Windows PowerShell (Run as Administrator), tải bộ cài Wazuh Agent 5.0.0 chính thức và cài đặt tự động (thay CHANGE_ME bằng chuỗi Enrollment Token lấy từ Dashboard):

```powershell
Invoke-WebRequest -Uri "https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi" -OutFile "$env:TEMP\wazuh-agent-5.0.0.msi"
Start-Process -FilePath "msiexec.exe" -ArgumentList '/i', "$env:TEMP\wazuh-agent-5.0.0.msi", '/q', 'WAZUH_ENROLLMENT_TOKEN="CHANGE_ME"', 'WAZUH_AGENT_NAME="AD-Server"' -Wait
Start-Service -Name WazuhSvc
```

3. Trên máy ảo Win11-Endpoint (192.168.10.20), mở Windows PowerShell (Run as Administrator) và thực hiện tương tự với tên Win11-Endpoint (thay CHANGE_ME bằng chuỗi Enrollment Token lấy từ Dashboard):

```powershell
Invoke-WebRequest -Uri "https://packages.wazuh.com/production/5.x/windows/wazuh-agent-5.0.0.msi" -OutFile "$env:TEMP\wazuh-agent-5.0.0.msi"
Start-Process -FilePath "msiexec.exe" -ArgumentList '/i', "$env:TEMP\wazuh-agent-5.0.0.msi", '/q', 'WAZUH_ENROLLMENT_TOKEN="CHANGE_ME"', 'WAZUH_AGENT_NAME="Win11-Endpoint"' -Wait
Start-Service -Name WazuhSvc
```

### Bước 4: Cấu hình Thu thập Kênh Log Mở rộng, FIM & Registry Run/RunOnce

Mặc định sau khi cài đặt, tệp cấu hình C:\Program Files (x86)\ossec-agent\ossec.conf trên Windows đã khai báo sẵn 3 kênh Application, Security (kèm bộ lọc loại nhiễu không chặn các Event ID mục tiêu 4698, 4769, 4662) và System. Không khai báo lặp lại kênh Security để tránh nhân đôi sự kiện. Bản cấu hình chuẩn đã làm sạch khóa đăng ký được lưu tham chiếu tại [configs/wazuh/ossec-sanitized.conf](../configs/wazuh/ossec-sanitized.conf).

1. Cấu hình trên cả hai máy AD-Server và Win11-Endpoint:
   - Mở Start → tìm Notepad → chuột phải chọn Run as administrator.
   - Chọn File → Open... → chuyển bộ lọc tệp sang All Files (*.*) và mở tệp C:\Program Files (x86)\ossec-agent\ossec.conf.
   - Tìm xuống ngay bên dưới các khối localfile mặc định (Application, Security, System) và chèn bổ sung 3 kênh nhật ký Sysmon, PowerShell cùng Windows Defender:

```xml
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
```

2. Cấu hình bổ sung riêng trên máy chủ AD-Server:
   - Ngay bên dưới 3 khối vừa thêm trong tệp C:\Program Files (x86)\ossec-agent\ossec.conf của AD-Server, chèn thêm khối thu thập kênh Directory Service của Domain Controller:

```xml
  <localfile>
    <location>Directory Service</location>
    <log_format>eventchannel</log_format>
  </localfile>
```

3. Cấu hình giám sát toàn vẹn tệp tin (FIM) thời gian thực và khóa Registry khởi động tự động (Run / RunOnce) trên cả AD-Server và Win11-Endpoint:
   - Vẫn trong tệp C:\Program Files (x86)\ossec-agent\ossec.conf, tìm đến thẻ syscheck, đảm bảo thẻ disabled đặt là no và bổ sung giám sát thời gian thực cho các thư mục hay bị lợi dụng thả công cụ (C:\Users\Public, C:\Windows\Temp, C:\Windows\Tasks) cùng hai nhánh Registry Run và RunOnce:

```xml
    <directories check_all="yes" realtime="yes">C:\Users\Public</directories>
    <directories check_all="yes" realtime="yes">C:\Windows\Temp</directories>
    <directories check_all="yes" realtime="yes">C:\Windows\Tasks</directories>
    <windows_registry arch="both">HKEY_LOCAL_MACHINE\Software\Microsoft\Windows\CurrentVersion\Run</windows_registry>
    <windows_registry arch="both">HKEY_LOCAL_MACHINE\Software\Microsoft\Windows\CurrentVersion\RunOnce</windows_registry>
```

4. Lưu tệp và khởi động lại dịch vụ Wazuh Agent trên giao diện Windows:
   - Trong Notepad nhấn File → Save.
   - Nhấn tổ hợp Win + R → gõ services.msc → nhấn Enter.
   - Tìm dịch vụ Wazuh trong danh sách → chuột phải chọn Restart trên cả hai máy AD-Server và Win11-Endpoint.
5. Kiểm tra kết nối và luồng dữ liệu trên Wazuh Dashboard:
   - Quay lại trình duyệt trên Host PC, mở Menu (☰) → Agents management → Summary để xác nhận cả hai máy AD-Server và Win11-Endpoint chuyển sang trạng thái Active.
   - Vào Menu (☰) → Explore → Discover, chọn nguồn dữ liệu wazuh-events-v5-system-activity để xác nhận các sự kiện Windows Security, Sysmon và PowerShell từ cả hai máy đang đổ về thời gian thực.

<!-- ẢNH CẦN CHỤP: Các sự kiện Sysmon và Windows Event từ AD-Server và Win11-Endpoint hiển thị trên Explore → Discover (assets/images/03-wazuh/03-wazuh-windows-events-discover.png) -->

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
        action(type="omfile" file="/var/log/pfsense.log")
    }
    stop
}

input(type="imudp" address="192.168.100.10" port="514" ruleset="pfsense_udp")
EOF
sudo systemctl restart rsyslog
sudo ss -ulpn | grep ':514 '
```

### Bước 6: Cài đặt Wazuh Agent Nội bộ trên Wazuh-SIEM để Đọc /var/log/pfsense.log

1. Trên Wazuh Dashboard, vào Menu (☰) → Agents management → Summary → nhấn Deploy new agent: chọn Linux (DEB amd64), Server address là 192.168.100.10, Agent name là Wazuh-SIEM và sao chép chuỗi khóa WAZUH_ENROLLMENT_TOKEN.
2. Trên cửa sổ dòng lệnh của Wazuh-SIEM, đảm bảo kho gói chính thức nhánh 5.x sẵn sàng, cài đặt wazuh-agent (thay CHANGE_ME bằng chuỗi Enrollment Token vừa lấy) và khóa cứng phiên bản gói bằng apt-mark hold:

```bash
curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | sudo gpg --dearmor -o /usr/share/keyrings/wazuh.gpg --yes
echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/production/5.x/apt/ stable main" | sudo tee /etc/apt/sources.list.d/wazuh.list > /dev/null
sudo apt-get update
sudo WAZUH_ENROLLMENT_TOKEN='CHANGE_ME' WAZUH_AGENT_NAME='Wazuh-SIEM' apt-get install -y wazuh-agent
sudo apt-mark hold wazuh-agent
```

3. Bổ sung cấu hình đọc tệp /var/log/pfsense.log ở định dạng syslog vào tệp /var/ossec/etc/ossec.conf của Agent nội bộ rồi kích hoạt dịch vụ:

```bash
sudo sed -i '/<\/ossec_config>/i \  <localfile>\n    <log_format>syslog</log_format>\n    <location>/var/log/pfsense.log</location>\n  </localfile>' /var/ossec/etc/ossec.conf
sudo systemctl enable --now wazuh-agent
sudo systemctl restart wazuh-agent
```

4. Kiểm tra kết quả trên giao diện Wazuh Dashboard:
   - Mở Menu (☰) → Agents management → Summary: xác nhận cả 3 Agent (AD-Server, Win11-Endpoint, Wazuh-SIEM) đều hiển thị trạng thái Active.

<!-- ẢNH CẦN CHỤP: Cả 3 Agent (AD-Server, Win11-Endpoint, Wazuh-SIEM) ở trạng thái Active trên Agents management → Summary (assets/images/03-wazuh/03-wazuh-agents-active.png) -->

   - Mở Menu (☰) → Explore → Discover, chọn nguồn dữ liệu wazuh-events-v5-* và nhập từ khóa tìm kiếm filterlog trên thanh truy vấn DQL để xác nhận nhật ký chặn/cho phép từ tường lửa pfSense (192.168.100.1) đã được thu thập thành công.

<!-- ẢNH CẦN CHỤP: Nhật ký tường lửa pfSense filterlog hiển thị trên Explore → Discover của Wazuh Dashboard (assets/images/03-wazuh/03-wazuh-pfsense-syslog-discover.png) -->

## Phần D: Xác minh FIM, Vulnerability Detection & CIS SCA trên Dashboard

Trong Wazuh 5.0.0, module Vulnerability Detection đã được bật mặc định trong /etc/wazuh-manager/wazuh-manager.conf và tự động đối chiếu danh mục phần mềm, bản vá (syscollector) do các Agent gửi về.

### Bước 7: Kiểm tra FIM, Vulnerability Detection và CIS SCA

1. Kiểm tra giám sát toàn vẹn tệp tin và Registry (FIM):
   - Trên Wazuh Dashboard, mở Menu (☰) → Endpoint security → File Integrity Monitoring.
   - Chọn Agent Win11-Endpoint (hoặc AD-Server) → chuyển sang tab Inventory để xác nhận hệ thống đã lập chỉ mục giám sát cho C:\Users\Public, C:\Windows\Temp, C:\Windows\Tasks cùng các nhánh Registry Run và RunOnce.

<!-- ẢNH CẦN CHỤP: Giao diện File Integrity Monitoring hiển thị Inventory các thư mục và khóa Registry Run/RunOnce (assets/images/03-wazuh/03-wazuh-fim-inventory.png) -->

2. Kiểm tra phát hiện lỗ hổng phần mềm và hệ điều hành (Vulnerability Detection):
   - Mở Menu (☰) → Threat intelligence → Vulnerability Detection.
   - Lần lượt lọc theo Agent AD-Server và Win11-Endpoint để kiểm tra bảng tổng hợp mức độ nghiêm trọng (Critical, High, Medium, Low) và danh sách mã CVE được phát hiện trên từng máy.

<!-- ẢNH CẦN CHỤP: Giao diện Threat intelligence → Vulnerability Detection hiển thị danh mục lỗ hổng trên Agent Windows (assets/images/03-wazuh/03-wazuh-vulnerability-detection.png) -->

3. Kiểm tra đánh giá tuân thủ cấu hình an toàn (CIS SCA):
   - Mở Menu (☰) → Endpoint security → Configuration Assessment.
   - Chọn AD-Server để xem báo cáo CIS Microsoft Windows Server 2022 Benchmark, sau đó chọn Win11-Endpoint để xem báo cáo CIS Microsoft Windows 11 Enterprise Benchmark (tỷ lệ Pass / Fail / Score).

<!-- ẢNH CẦN CHỤP: Giao diện Endpoint security → Configuration Assessment hiển thị kết quả quét CIS Benchmark (assets/images/03-wazuh/03-wazuh-sca-benchmark.png) -->

## Phần E: Thiết lập 6 Custom Sigma Rules & Security Analytics Detector

Trên Wazuh 5.0.0, các luật phát hiện tùy chỉnh được xây dựng theo chuẩn YAML Sigma ánh xạ trực tiếp vào trường Wazuh Common Schema (WCS) trong phân hệ Ruleset management và gắn vào Detector quét trên luồng dữ liệu wazuh-events-v5-system-activity (nơi hội tụ toàn bộ nhật ký Windows Security, Sysmon và PowerShell).

### Danh mục 6 Luật Sigma trong kho cấu hình

| Tệp cấu hình trong configs/wazuh/sigma-rules/ | MITRE ID | Kỹ thuật phát hiện | Logic WCS & Điều kiện lọc nhiễu |
|---|---|---|---|
| [t1059-001-powershell.yml](../configs/wazuh/sigma-rules/t1059-001-powershell.yml) | T1059.001 | PowerShell | Bắt PowerShell ScriptBlock (event.code 4104) hoặc tiến trình powershell.exe/pwsh.exe (Sysmon event.code 1) chứa tham số mã hóa Base64, tải tệp hoặc thực thi ẩn |
| [t1105-ingress-tool-transfer.yml](../configs/wazuh/sigma-rules/t1105-ingress-tool-transfer.yml) | T1105 | Ingress Tool Transfer | Kết hợp Sysmon event.code 1 (lệnh tải tệp certutil, bitsadmin, Invoke-WebRequest, curl), event.code 3 (kết nối mạng từ LOLBins) và event.code 11 (tạo tệp tại Public/Temp, loại trừ tệp kiểm tra chính sách __PSScriptPolicyTest_) |
| [t1003-001-lsass-memory.yml](../configs/wazuh/sigma-rules/t1003-001-lsass-memory.yml) | T1003.001 | LSASS Memory | Bắt hành vi truy cập bộ nhớ tiến trình lsass.exe qua Sysmon event.code 10 và loại trừ tường minh tiến trình Windows Defender MsMpEng.exe |
| [t1053-005-scheduled-task.yml](../configs/wazuh/sigma-rules/t1053-005-scheduled-task.yml) | T1053.005 | Scheduled Task | Bắt sự kiện tạo tác vụ lập lịch qua Windows Security event.code 4698 hoặc Sysmon event.code 1 (schtasks.exe /create, Register-ScheduledTask) |
| [t1558-003-kerberoasting.yml](../configs/wazuh/sigma-rules/t1558-003-kerberoasting.yml) | T1558.003 | Kerberoasting | Bắt yêu cầu vé dịch vụ Kerberos TGS (Security event.code 4769) trên AD-Server dùng mã hóa yếu RC4 (0x17), loại trừ krbtgt và tài khoản máy ($) |
| [t1003-006-dcsync.yml](../configs/wazuh/sigma-rules/t1003-006-dcsync.yml) | T1003.006 | DCSync | Bắt Security event.code 4662 trên AD-Server truy xuất 1 trong 3 quyền Extended Rights đồng bộ AD (1131f6aa-9c07-11d1-f79f-00c04fc2dcd2, 1131f6ad-9c07-11d1-f79f-00c04fc2dcd2, 89e95b76-444d-4c62-991a-0facbeda640c), loại trừ tài khoản máy DC ($) và SYSTEM |

### Bước 8: Tạo Integration, Nhập 6 Sigma Rules và Kích hoạt Detector trên Dashboard

1. Tạo Integration tùy chỉnh trong không gian Draft:
   - Trên Wazuh Dashboard, mở Menu (☰) → Ruleset management → Overview.
   - Đảm bảo bộ chọn Space ở góc trên đang ở trạng thái Draft.
   - Chuyển sang mục Integrations → nhấn Create:
     - Title: nhập windows-soc (trùng khớp chính xác với giá trị logsource.product trong 6 tệp YAML).
     - Category: chọn System Activity.
     - Nhấn Save.
2. Nhập 6 tệp luật Sigma vào hệ thống:
   - Vào Menu (☰) → Ruleset management → Rules (trong không gian Draft).
   - Nhấn Actions → chọn Create để mở trình soạn thảo YAML.
   - Lần lượt mở từng tệp trong thư mục configs/wazuh/sigma-rules/ (t1059-001-powershell.yml, t1105-ingress-tool-transfer.yml, t1003-001-lsass-memory.yml, t1053-005-scheduled-task.yml, t1558-003-kerberoasting.yml, t1003-006-dcsync.yml), sao chép nguyên nội dung YAML dán vào khung soạn thảo và nhấn Save cho đến khi đủ cả 6 luật.
3. Đưa bộ luật từ Draft lên không gian vận hành Custom:
   - Quay lại Menu (☰) → Ruleset management → Overview (đang ở Space: Draft).
   - Nhấn Space actions → chọn Promote to → chọn chuyển Integration windows-soc kèm 6 luật sang không gian Test và xác nhận.
   - Đổi bộ chọn Space ở góc trên sang Test → nhấn Space actions → chọn Promote to → chuyển tiếp lên không gian Custom và xác nhận.
   - Đổi bộ chọn Space sang Custom và mở tab Rules để kiểm tra cả 6 luật đã hiện diện đầy đủ ở trạng thái Enabled.

<!-- ẢNH CẦN CHỤP: Danh sách 6 Custom Sigma Rules thuộc Integration windows-soc trong không gian Custom (assets/images/03-wazuh/03-wazuh-sigma-rules-custom.png) -->

4. Khởi tạo và kích hoạt Detector quét luồng sự kiện:
   - Mở Menu (☰) → Ruleset management → Detectors → nhấn Create detector:
     - Name: nhập windows-soc-detector.
     - Data source / Index pattern: chọn wazuh-events-v5-system-activity.
     - Space: chọn Custom → Integration: chọn windows-soc.
     - Tích chọn toàn bộ 6 luật Sigma của dự án và bật trạng thái kích hoạt (Enabled), thiết lập chu kỳ quét 1 phút → nhấn Create / Save.
   - Kiểm tra danh sách tại Ruleset management → Detectors để xác nhận windows-soc-detector đang ở trạng thái Active (mọi cảnh báo phát hiện khi chạy giả lập tấn công ở Phần 4 sẽ tự động ghi vào luồng wazuh-findings-v5-system-activity và hiển thị trực quan tại Menu (☰) → Threat intelligence → Threat Hunting).

<!-- ẢNH CẦN CHỤP: Detector windows-soc-detector gắn với wazuh-events-v5-system-activity ở trạng thái Active (assets/images/03-wazuh/03-wazuh-detector-active.png) -->
