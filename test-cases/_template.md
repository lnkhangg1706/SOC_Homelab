# [Mã MITRE] — [Tên kỹ thuật]

## 1. Tổng quan kỹ thuật

- MITRE ATT&CK.
- Mục tiêu.
- Mô tả hành vi.
- Máy liên quan.

## 2. Kịch bản giả lập (Atomic Red Team) & Kiểm chứng lành tính

- Atomic Test GUID / Tên bài test.
- Executor & Ngữ cảnh thực thi.
- Máy mục tiêu.
- Điều kiện tiên quyết.
- Lệnh thực thi mẫu tấn công (Positive Test).
- Lệnh thực thi mẫu lành tính đối chứng (Benign Check).
- Dọn dẹp sau kiểm thử (Cleanup).

## 3. Phân tích Telemetry & Detection (Wazuh Common Schema)

- Nguồn nhật ký & Event Channel.
- Data Stream trên Wazuh Indexer.
- Event ID (event.code).
- Các trường WCS trọng tâm.
- Truy vấn DQL trên Explore → Discover.
- Kết quả quan sát thực tế.

## 4. Luật Sigma & Cảnh báo (Security Analytics)

- Tệp cấu hình & Sigma Rule UUID.
- Integration & Detector.
- Mức độ nghiêm trọng (Rule Level).
- Ánh xạ MITRE ATT&CK.
- Điều kiện kích hoạt & Lọc nhiễu.
- Kiểm tra cấu trúc tĩnh / Log test.
- Kết quả phát hiện End-to-End trên Threat Hunting (wazuh-findings-v5-*).

## 5. Ghi chú & Tinh chỉnh

- Đánh giá False Positive (kết quả chạy mẫu lành tính).
- Đánh giá False Negative.
- Điều kiện loại trừ đang áp dụng.
- Hướng tinh chỉnh mở rộng.
- Hạn chế phát hiện của luật hiện tại.

## 6. Kết quả kiểm thử

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Atomic Test (Positive) | [CHƯA KIỂM CHỨNG] | |
| Benign Check (Chống cảnh báo giả) | [CHƯA KIỂM CHỨNG] | |
| Telemetry (Explore → Discover) | [CHƯA KIỂM CHỨNG] | |
| Sigma Detector & Threat Hunting Finding | [CHƯA KIỂM CHỨNG] | |
