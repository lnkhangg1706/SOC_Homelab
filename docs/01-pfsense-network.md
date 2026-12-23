# Bước 01: Hạ tầng mạng VMware, Base OS 4 VM & pfSense CE 2.9.2

## Mục tiêu

- Thiết lập 3 vùng mạng (WAN, LAN, SOC) trên VMware Workstation và dựng hệ điều hành nền (Base OS) cho 4 máy ảo.
- Cấu hình pfSense CE 2.9.2 cấp Internet cho Lab, cô lập lưu lượng giữa vùng LAN và SOC (chỉ mở cổng TCP 1514–1515 về Wazuh-SIEM), khóa trang quản trị WebGUI chỉ cho Host PC (192.168.100.2) và đẩy nhật ký tường lửa qua Remote Syslog (UDP 514).
- Máy và IP liên quan:
  - Host PC: Card VMnet1 (192.168.100.2/24, để trống Default Gateway).
  - pfSense (pfSense CE 2.9.2): WAN nhận DHCP (VMnet8), LAN 192.168.10.1/24 (LAN Segment Endpoint), SOC 192.168.100.1/24 (VMnet1).
  - AD-Server (Windows Server 2022 Standard Eval): 192.168.10.10/24, Gateway 192.168.10.1.
  - Win11-Endpoint (Windows 11 IoT Enterprise LTSC Eval): 192.168.10.20/24, Gateway 192.168.10.1.
  - Wazuh-SIEM (Ubuntu Server 24.04.5 LTS): 192.168.100.10/24, Gateway 192.168.100.1.

## Phần A: Thiết lập Mạng ảo VMware & Dựng Base OS 4 VM

### Bước 1: Cấu hình Virtual Network Editor & Đặt IP tĩnh trên Host PC

1. Trên VMware Workstation, vào Edit → Virtual Network Editor... → Change Settings:
   - Kiểm tra VMnet8 đang ở chế độ NAT (dùng làm đường WAN).
   - Chọn card VMnet1 (chế độ Host-only):
     - Tích chọn Connect a host virtual adapter to this network.
     - Bỏ tích Use local DHCP service to distribute IP address to VMs.
     - Đặt Subnet IP: 192.168.100.0 | Subnet mask: 255.255.255.0 → nhấn OK.
2. Trên Host PC, nhấn Win + R → gõ ncpa.cpl → chuột phải vào VMware Network Adapter VMnet1 → Properties → Internet Protocol Version 4 (TCP/IPv4):
   - IP address: 192.168.100.2
   - Subnet mask: 255.255.255.0
   - Default gateway và DNS server: để trống (tránh làm lệch đường ra Internet thật của máy chủ Host) → nhấn OK.

### Bước 2: Tạo & Cài đặt máy ảo pfSense (pfSense CE 2.9.2)

1. Chọn File → New Virtual Machine → Typical:
   - Chọn file ISO pfSense CE 2.9.2 (hoặc chọn I will install the operating system later → Other / FreeBSD 64-bit).
   - Virtual machine name: pfSense | Disk size: 20 GB.
2. Nhấn Customize Hardware... thiết lập phần cứng và 3 Network Adapter:
   - Memory: 1024 MB (1 GB) | Processors: 1.
   - Network Adapter 1 (WAN): chọn NAT (VMnet8).
   - Network Adapter 2 (LAN): nhấn Add... → Network Adapter → chọn LAN Segment → bấm LAN Segments... tạo mới tên Endpoint → chọn Endpoint.
   - Network Adapter 3 (SOC): nhấn Add... → Network Adapter → chọn Host-only (hoặc Custom: VMnet1).
   - Mẹo tránh nhầm thứ tự card: nhấn Advanced... ở từng Network Adapter để xem trước địa chỉ MAC Address của 3 card.
3. Khởi động VM để cài đặt pfSense:
   - Chọn Accept → Install → WAN interface: em0 → LAN interface: em1 (DHCP enabled = false) → Chọn card WAN để tải pfSense → Install CE → Auto (ZFS) → chọn ổ cứng ảo (nhấn phím Space đánh dấu [*]) → xác nhận YES.
   - Cài xong chọn Reboot, đồng thời vào VM → Settings → CD/DVD bỏ tích Connected và Connect at power on để không boot lại vào ISO.

![Màn hình khởi động hoàn tất pfSense CE 2.9.2](../assets/images/01-pfsense/01-pfsense-console-boot.png)

### Bước 3: Gán 3 Interface & Đặt IP tĩnh trên Console pfSense

1. Tại menu số Console của pfSense, nhập 1 (Assign Interfaces) + Enter:
   - Hỏi cấu hình VLAN (Should VLANs be set up now) → nhập n.
   - Đối chiếu địa chỉ MAC trên màn hình để nhập đúng tên card mạng cho từng vùng:
     - WAN interface: em0 (card NAT).
     - LAN interface: em1 (card LAN Segment Endpoint).
     - Optional 1 interface: em2 (card VMnet1).
   - Nhấn Enter bỏ qua Optional 2 → nhập y để lưu.

![Gán 3 interface WAN, LAN, OPT1 trên Console pfSense](../assets/images/01-pfsense/01-pfsense-assign-interfaces.png)

2. Đặt IP tĩnh và tắt DHCP cho LAN:
   - Nhập 2 (Set interface(s) IP address) → chọn 2 (LAN):
     - Configure IPv4 via DHCP: n
     - IPv4 address: 192.168.10.1 | Subnet bit count: 24
     - Upstream gateway: nhấn Enter (bỏ trống)
     - Configure IPv6 / IPv6 address: n / nhấn Enter (bỏ trống)
     - Enable DHCP server on LAN: n
     - Revert to HTTP as the webConfigurator protocol: n (giữ HTTPS).
3. Đặt IP tĩnh và tắt DHCP cho OPT1 (vùng SOC):
   - Nhập 2 lần nữa → chọn 3 (OPT1):
     - Configure IPv4 via DHCP: n
     - IPv4 address: 192.168.100.1 | Subnet bit count: 24
     - Các câu hỏi tiếp theo nhấn Enter / n tương tự LAN (tắt DHCP trên OPT1).

![Thiết lập địa chỉ IP tĩnh cho LAN và OPT1 trên pfSense](../assets/images/01-pfsense/01-pfsense-set-interfaces-ip.png)

### Bước 4: Cài đặt Base OS sạch cho AD-Server, Win11-Endpoint & Wazuh-SIEM

1. Máy ảo AD-Server (Windows Server 2022):
   - Tạo VM: 2 vCPU | 4 GB RAM | 50 GB Disk | 1 Network Adapter gắn LAN Segment Endpoint.
   - Cài đặt bản Windows Server 2022 Standard Evaluation (Desktop Experience) và cài VMware Tools (VM → Install VMware Tools).
   - Mở Win + R → gõ ncpa.cpl → đặt IPv4 tĩnh:
     - IP address: 192.168.10.10 | Subnet mask: 255.255.255.0 | Default gateway: 192.168.10.1 | Preferred DNS: 8.8.8.8 (tạm dùng ở Phần 1).

![Đặt IP tĩnh cho AD-Server](../assets/images/01-pfsense/01-ad-server-static-ip.png)

2. Máy ảo Win11-Endpoint (Windows 11 IoT Enterprise LTSC):
   - Tạo VM: 2 vCPU | 4 GB RAM | 50 GB Disk | 1 Network Adapter gắn LAN Segment Endpoint.
   - Cài đặt hệ điều hành, tạo tài khoản Local Admin và cài VMware Tools.
   - Mở Win + R → gõ ncpa.cpl → đặt IPv4 tĩnh:
     - IP address: 192.168.10.20 | Subnet mask: 255.255.255.0 | Default gateway: 192.168.10.1 | Preferred DNS: 8.8.8.8 (sang Phần 2 sẽ đổi về 192.168.10.10).

![Đặt IP tĩnh cho Win11-Endpoint](../assets/images/01-pfsense/01-win11-endpoint-static-ip.png)

3. Máy ảo Wazuh-SIEM (Ubuntu Server 24.04.5 LTS):
   - Tạo VM: 4 vCPU | 8 GB RAM | 60 GB Disk | 1 Network Adapter gắn Custom: VMnet1 (Host-only).
   - Trong giao diện cài đặt Ubuntu Server:
     - Tại bước Network connections: bỏ qua chưa thiết lập IP lúc cài, chọn Continue without network để cài đặt offline nhanh trực tiếp từ file ISO (tránh việc trình cài đặt chờ kết nối Internet khi chưa cấu hình xong pfSense).
     - Tại bước Guided storage configuration: chỉnh phân vùng ubuntu-lv sử dụng tối đa toàn bộ dung lượng trống (~58 GB cho /) thay vì mức mặc định một nửa ổ đĩa.
     - Tại bước SSH Setup: tích chọn Install OpenSSH server.

## Phần B: Cấu hình Phân vùng Mạng & Firewall Rules trên WebGUI pfSense

### Bước 5: Chạy Setup Wizard & Bật Interface SOC

1. Mở trình duyệt trên máy ảo Win11-Endpoint (192.168.10.20), truy cập https://192.168.10.1 (bấm Advanced → Accept Risk / Proceed) và đăng nhập bằng tài khoản mặc định admin / pfsense.
   - Lý do dùng trình duyệt Win11-Endpoint ở lần đầu: khi mới cài, chỉ cổng LAN có sẵn rule mở WebGUI nên vào từ LAN để mở cổng quản trị cho SOC mà không cần dùng lệnh tắt firewall.
2. Đi qua trình Setup Wizard:
   - General Information: Hostname pfSense | Domain soc.local | Primary DNS 8.8.8.8.
   - Time Server Information: Timezone Asia/Ho_Chi_Minh.
   - Configure WAN Interface: giữ DHCP, kéo xuống dưới bỏ tích ô Block RFC1918 Private Networks (bắt buộc vì VMware NAT cấp IP dải riêng cho WAN).
   - Set Admin WebGUI Password: đặt mật khẩu mới → nhấn Reload.

![Giao diện Dashboard pfSense CE 2.9.2 sau khi cấu hình](../assets/images/01-pfsense/01-pfsense-dashboard.png)

3. Vào Interfaces → OPT1:
   - Tích chọn Enable interface.
   - Đổi Description thành SOC.
   - Kiểm tra IPv4 192.168.100.1 / 24, hai ô Reserved Networks ở cuối trang đều bỏ tích → nhấn Save → Apply Changes.

![Bật và đặt tên interface SOC trên pfSense](../assets/images/01-pfsense/01-pfsense-enable-soc-interface.png)

### Bước 6: Tạo Alias RFC1918 & Thiết lập Firewall Rules cho vùng SOC

1. Vào Firewall → Aliases → IP → nhấn + Add:
   - Name: RFC1918 | Type: Network(s).
   - Thêm đủ 3 dải mạng riêng: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 → nhấn Save → Apply Changes.

![Tạo Alias RFC1918 trên pfSense](../assets/images/01-pfsense/01-pfsense-alias-rfc1918.png)

2. Vào Firewall → Rules → SOC, nhấn Add để tạo 3 rule theo đúng thứ tự từ trên xuống dưới:

| Thứ tự | Action | Protocol | Source | Destination | Port | Log | Description |
|---|---|---|---|---|---|---|---|
| 1 | Pass | IPv4 TCP | Address or Alias: 192.168.100.2 | SOC address | HTTPS (443) | Tắt | Allow Host PC to pfSense WebGUI |
| 2 | Block | IPv4 * | SOC subnets | Address or Alias: RFC1918 | * | Tích bật | Block SOC to RFC1918 |
| 3 | Pass | IPv4 * | SOC subnets | Any | * | Tắt | Allow SOC to Internet |

3. Nhấn Save từng rule và bấm Apply Changes.
   - Lưu ý kiến trúc: pfSense chỉ lọc lưu lượng Layer 3 đi qua 192.168.100.1; kết nối trực tiếp giữa Host PC (192.168.100.2) và Wazuh-SIEM (192.168.100.10) đi ở Layer 2 trong cùng VMnet1 nên luôn thông nhau.

![Danh sách Firewall Rules trên interface SOC](../assets/images/01-pfsense/01-pfsense-soc-firewall-rules.png)

### Bước 7: Chuyển quản trị về Host PC, Tắt Anti-Lockout & Thiết lập Firewall Rules cho LAN

1. Trên Host PC (192.168.100.2), mở trình duyệt truy cập https://192.168.100.1 và đăng nhập thành công vào WebGUI pfSense (sau đó đóng trình duyệt bên Win11-Endpoint).
2. Ngay trên WebGUI ở Host PC, vào System → Advanced → Admin Access:
   - Tích chọn Disable webConfigurator anti-lockout rule → nhấn Save (để máy trong vùng LAN không còn lách qua rule mặc định vào WebGUI được nữa).
3. Vào Firewall → Rules → LAN, xóa (hoặc tắt) 2 rule Default allow LAN... mặc định và tạo 4 rule theo đúng thứ tự từ trên xuống dưới:

| Thứ tự | Action | Protocol | Source | Destination | Port | Log | Description |
|---|---|---|---|---|---|---|---|
| 1 | Pass | IPv4 TCP | LAN subnets | Address or Alias: 192.168.100.10 | 1514 | Tắt | Allow Wazuh Agent Events |
| 2 | Pass | IPv4 TCP | LAN subnets | Address or Alias: 192.168.100.10 | 1515 | Tắt | Allow Wazuh Agent Enrollment |
| 3 | Block | IPv4 * | LAN subnets | Address or Alias: RFC1918 | * | Tích bật | Block LAN to RFC1918 |
| 4 | Pass | IPv4 * | LAN subnets | Any | * | Tắt | Allow LAN to Internet |

4. Nhấn Save → Apply Changes, sau đó vào Diagnostics → States → Reset States → nhấn Reset để xóa các phiên kết nối cũ từ Win11-Endpoint.

![Danh sách Firewall Rules trên interface LAN](../assets/images/01-pfsense/01-pfsense-lan-firewall-rules.png)

### Bước 8: Bật Remote Syslog đẩy Firewall Events sang Wazuh-SIEM

1. Trên WebGUI pfSense, vào Status → System Logs → Settings:
   - Mục Log Message Format: giữ mặc định BSD (RFC 3164, default).
   - Kéo xuống khung Remote Logging Options:
     - Tích chọn Send log messages to remote syslog server.
     - Source Address: chọn SOC.
     - IP Protocol: IPv4.
     - Remote log servers: nhập 192.168.100.10:514.
     - Remote Syslog Contents: tích chọn Firewall Events.
   - Nhấn Save.

## Phần C: Cấu hình Mạng Ubuntu, Kiểm tra Trực quan & Snapshot

### Bước 9: Đặt IP tĩnh cho Wazuh-SIEM sau khi cài xong

1. Sau khi đã mở rule cho vùng SOC trên pfSense, đăng nhập vào máy ảo Wazuh-SIEM và kiểm tra tên card mạng (ens33):

```bash
ip -br link
```

2. Ghi cấu hình IP tĩnh 192.168.100.10/24 (Gateway 192.168.100.1, DNS 8.8.8.8) vào Netplan và áp dụng (nếu tên card khác ens33 thì sửa lại tên card tương ứng):

```bash
sudo rm -f /etc/netplan/*.yaml
sudo tee /etc/netplan/01-netcfg.yaml >/dev/null <<'EOF'
network:
  version: 2
  ethernets:
    ens33:
      dhcp4: false
      addresses:
        - 192.168.100.10/24
      routes:
        - to: default
          via: 192.168.100.1
      nameservers:
        addresses:
          - 8.8.8.8
EOF
sudo chmod 600 /etc/netplan/01-netcfg.yaml
sudo netplan apply
ip -br addr
```

### Bước 10: Kiểm tra thông mạng, cô lập vùng & Xem Firewall Logs

1. Kiểm tra hoạt động hợp lệ:
   - Trên Host PC: truy cập bình thường trang quản trị https://192.168.100.1.
   - Trên Win11-Endpoint: mở trình duyệt vào thử Internet (ví dụ https://wazuh.com) tải trang bình thường.
   - Trên Wazuh-SIEM: kiểm tra ra được Internet qua pfSense và tiến hành cập nhật gói hệ thống:

```bash
sudo apt update && sudo apt upgrade -y
```

2. Kiểm tra chặn truy cập trái phép:
   - Trên Win11-Endpoint: mở trình duyệt vào https://192.168.100.1 → trình duyệt báo lỗi kết nối timed out (đã bị chặn hoàn toàn quyền quản trị tường lửa từ vùng LAN).

![Win11-Endpoint bị chặn truy cập WebGUI pfSense](../assets/images/01-pfsense/01-win11-blocked-webgui.png)

   - Trên Wazuh-SIEM: thử kết nối sang vùng LAN (192.168.10.20) và vào WebGUI pfSense (192.168.100.1) để xác nhận đều bị chặn (100% packet loss / Connection timed out):

```bash
ping -c 2 -W 2 192.168.10.20
curl -k --connect-timeout 3 https://192.168.100.1
```

![Wazuh-SIEM bị chặn kết nối sang mạng LAN và WebGUI pfSense](../assets/images/01-pfsense/01-wazuh-siem-negative-check.png)

3. Kiểm tra nhật ký tường lửa:
   - Trên WebGUI pfSense, vào Status → System Logs → Firewall.
   - Xác nhận bảng log hiển thị rõ các dòng dấu X đỏ chặn lưu lượng từ 192.168.10.20 (LAN) và 192.168.100.10 (SOC).

![Nhật ký Firewall ghi nhận các dòng Block từ vùng LAN và SOC](../assets/images/01-pfsense/01-pfsense-firewall-block-logs.png)

### Bước 11: Xuất Backup cấu hình & Chụp Snapshot P1-ok

1. Trên WebGUI pfSense, vào Diagnostics → Backup & Restore: bỏ tích Backup SSH keys, nhấn Download configuration as XML, làm sạch các trường khóa/mật khẩu nhạy cảm và lưu bản cấu hình chuẩn tại configs/pfsense/config-sanitized.xml.
2. Tắt sạch (Powered Off) đồng bộ cả 4 máy ảo (pfSense, AD-Server, Win11-Endpoint, Wazuh-SIEM), sau đó vào VM → Snapshot → Take Snapshot... và chụp mốc P1-ok trên cả 4 máy.
