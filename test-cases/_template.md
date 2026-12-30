# [Mã MITRE] — [Tên kỹ thuật]

## 1. Tổng quan kỹ thuật

- MITRE ATT&CK.
- Mục tiêu.
- Mô tả hành vi tấn công.
- Máy liên quan.

## 2. Kịch bản giả lập (Atomic Red Team)

- Atomic Test GUID / Tên bài test.
- Ngữ cảnh thực thi & Máy mục tiêu.
- Điều kiện tiên quyết.
- Lệnh thực thi giả lập.
- Dọn dẹp sau kiểm thử (Cleanup).

## 3. Tiếp nhận Cảnh báo Mặc định (Alert Triage — Space Standard)

- Kiểm tra cảnh báo sinh tự động trên Threat intelligence → Threat Hunting (wazuh-findings-v5-*).
- Ghi nhận các cảnh báo liên quan từ bộ luật Standard mặc định (Windows Security, FIM, Registry...) hoặc xác định cần chủ động truy vấn săn tìm trên dữ liệu log gốc.

## 4. Truy vấn & Phân tích Log Chuyên sâu (Explore → Discover)

- Nguồn nhật ký & Data Stream trên Wazuh Indexer (wazuh-events-v5-system-activity*).
- Mã sự kiện trọng tâm (event.code).
- Truy vấn DQL thu hẹp phạm vi điều tra.
- Phân tích chi tiết bằng chứng trong bản ghi log (Wazuh Common Schema):
  - Chủ thể & Máy bị ảnh hưởng (wazuh.agent.name, user.name).
  - Chuỗi tiến trình cha → con & Dòng lệnh thực thi (process.parent.executable, process.executable, process.command_line).
  - Trường dữ liệu đặc thù của kỹ thuật (nội dung ScriptBlock 4104, quyền truy cập bộ nhớ GrantedAccess, mã hóa vé Kerberos 0x17/0x18, GUID quyền đồng bộ AD, tệp tin / kết nối mạng liên quan).
  - Dấu hiệu phân biệt hành vi tấn công (True Positive) với hoạt động nền hợp lệ của hệ thống (False Positive).

## 5. Kết luận Điều tra & Đề xuất Phản ứng (SOC L1 Escalation)

- Phân loại sự cố (True Positive / Mức độ nghiêm trọng).
- Tóm tắt biên bản điều tra chuyển giao lên cấp L2 (Ai, Máy nào, Thời điểm, Hành vi chính, Bằng chứng cốt lõi).
- Hành động ngăn chặn & Khắc phục ban đầu đề xuất.

## 6. Kết quả kiểm thử

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Thực thi giả lập Atomic Red Team | [CHƯA KIỂM CHỨNG] | |
| Kiểm tra cảnh báo mặc định (Threat Hunting) | [CHƯA KIỂM CHỨNG] | |
| Truy vấn & Phân tích Log gốc (Explore → Discover) | [CHƯA KIỂM CHỨNG] | |
