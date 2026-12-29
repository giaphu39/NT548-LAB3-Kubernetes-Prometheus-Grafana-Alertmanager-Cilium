# Hướng dẫn chạy thủ công NT548 Lab 3

Thực hiện từ thư mục LAB3 bằng Windows PowerShell. Tất cả lệnh triển khai phải dùng context kind-lab3. Dừng nếu lệnh kiểm tra thất bại.

1. [Chuẩn bị Docker, Kind, Cilium](0_HUONG-DAN-CAI-CONG-CU.md).
2. [Câu 1: Monitoring Stack qua Helm](1_MONITORING-STACK.md).
3. [Câu 2: HTTPS/Cilium Ingress](2_TLS-CILIUM-INGRESS.md).
4. [Câu 3: ứng dụng và ServiceMonitor](3_APPLICATION-SERVICEMONITOR.md).
5. [Câu 4: cảnh báo Slack + Email](4_ALERT-RULES-NOTIFICATION.md).
6. [Câu 5: hai dashboard Grafana](5_GRAFANA-DASHBOARDS.md).

Câu 2 có thể song song với Câu 3; Câu 4/5 cần metrics Câu 3. Chạy traffic normal trước khi chụp dashboard, lỗi khi kiểm thử cảnh báo, sau đó khôi phục.

## Dọn dẹp

Dừng tất cả cửa sổ port-forward/traffic bằng Ctrl+C. Khi đã lưu đủ ảnh/log và không cần môi trường nữa:

```powershell
kind get clusters
kind delete cluster --name lab3
kind get clusters
docker ps
```

Chỉ xóa cluster lab3; lệnh không xóa cluster khác. Dữ liệu Prometheus/Grafana trong cluster là tạm thời. Xóa đúng ba dòng hosts do Lab3 thêm nếu không dùng nữa. Nếu đã dùng webhook/app password riêng cho bài lab, có thể thu hồi từ trang quản lý tài khoản khi kết thúc. Không gửi ảnh password, không upload tệp notification.local.yaml.

Xem [kịch bản demo](HUONG-DAN-DEMO.md) và [khung báo cáo](../BAO-CAO-LAB3.md).

