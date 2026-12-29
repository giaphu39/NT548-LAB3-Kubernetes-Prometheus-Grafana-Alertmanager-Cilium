# Câu 4 (2 điểm) - PrometheusRule + Slack + Email

## 4.1. Chuẩn bị tài khoản

- Slack: workspace có quyền tạo Incoming Webhook cho channel lab3-alerts. Tạo webhook tại https://api.slack.com/messaging/webhooks; nếu không có quyền thì nhờ quản trị. Chỉ gửi vào channel kiểm thử được phép.
- Email: ví dụ Gmail với SMTP smtp.gmail.com:587, STARTTLS; dùng App Password nếu tài khoản/chính sách hỗ trợ. Có thể thay bằng SMTP provider hợp lệ khác. Không dùng mật khẩu tài khoản thường, không ghi credential vào file. Người nhận đồng ý nhận thông báo.

Tạo Secret trước khi apply AlertmanagerConfig.
```powershell
kubectl config current-context
pwsh -File ops/New-NotificationSecret.ps1
kubectl -n monitoring get secret lab3-notify
Copy-Item monitoring/alerts/notification.example.yaml monitoring/alerts/notification.local.yaml
notepad monitoring/alerts/notification.local.yaml
```
Nếu dùng PowerShell 5, thay pwsh bằng powershell.exe. Script nhập ẩn webhook và SMTP app password, gửi JSON qua stdin; không ghi plaintext vào file hay argv. Secret Kubernetes không phải vault mã hóa mặc định; giới hạn quyền cluster. Chỉ chụp tên Secret, KHÔNG dùng get secret -o yaml hoặc chụp giá trị.

Sửa recipient@example.com, sender@example.com (from và authUsername), channel theo tài khoản thật; nếu SMTP khác thì sửa smarthost phù hợp. Chỉ điền metadata không bí mật vào notification.local.yaml. Webhook/password lấy qua SecretKeySelector. File local được gitignore.

```powershell
kubectl apply -f monitoring/alerts/notification.local.yaml
kubectl apply -f monitoring/alerts/rules.yaml
kubectl -n monitoring get alertmanagerconfig,prometheusrule
kubectl -n monitoring get alertmanager -o yaml
```

Cấu hình Alertmanager chọn AlertmanagerConfig release=lab3 ở monitoring. Operator mặc định thêm namespace matcher; ba rule có label namespace=monitoring để khớp route, lab=nt548-lab3 để chỉ gửi alert tùy chỉnh. Không gửi các rule hệ thống của chart. Một receiver gồm cả Slack và Email. Mở Alertmanager Status kiểm tra config đã reload nhưng không chụp bất kỳ credential (nếu hiện).

**C4-01:** Chụp ba rule tại Prometheus -> Alerts (lab3.custom), expr/for/severity/summary/description trong YAML.  
**C4-02:** Chụp get alertmanagerconfig và tên Secret (không giá trị).

## 4.2. Kịch bản lỗi HTTP 503 (chính)

Giữ terminal A port-forward gateway. Terminal khác:
```powershell
pwsh -File ops/Traffic.ps1 -Mode normal -Seconds 90
pwsh -File ops/Traffic.ps1 -Mode error -Seconds 150
```
Lệnh normal tạo baseline, error gửi ~2 request 503/s. Rule Lab3GatewayHighErrorRate dùng cửa sổ 1 phút, tỷ lệ 5xx >25%, tải >0.1 req/s, giữ 30 giây. Đợi qua scrape/evaluation, trạng thái Inactive -> Pending -> Firing. Alertmanager group_wait 10 giây. Nếu quan sát chưa kịp, chạy mode error thêm 120s. Không gửi kéo dài ngoài mục đích demo.

**C4-03:** Chụp Prometheus query tỷ lệ lỗi và rule Firing.  
**C4-04:** Chụp Alertmanager alert đang active.  
**C4-05:** Chụp Slack notification thật có alertname, Firing, thời gian.  
**C4-06:** Chụp Email thật có alertname; che địa chỉ cá nhân nếu cần.

## 4.3. Kịch bản phụ: Gateway unavailable

Chỉ làm nếu muốn minh chứng rule thứ hai. Dừng terminal port-forward khi scale:
```powershell
kubectl -n lab3-app scale deployment/gateway --replicas=0
kubectl -n lab3-app get pods
```
Chờ khoảng 1–2 phút đến Firing (absent(up ... == 1)); khi xác nhận xong, khôi phục:
```powershell
kubectl -n lab3-app scale deployment/gateway --replicas=1
kubectl -n lab3-app rollout status deployment/gateway --timeout=180s
kubectl -n lab3-app port-forward svc/gateway 18080:8080
```
Mở terminal mới chạy mode normal 90s. Rule node CPU dùng Node Exporter, ngưỡng 80% trong 1 phút; chỉ cần minh chứng rule đã được load, không cố tải CPU máy thật. Đề yêu cầu tối thiểu một alert cho ứng dụng và minh chứng kích hoạt; kịch bản 503 chứng minh điều đó.

**C4-07:** Chụp trạng thái resolved/inactive sau khi dừng error traffic (chờ cửa sổ 1 phút), nếu gửi resolved thì chụp thêm thông báo.

## 4.4. Xử lý lỗi

- Rule không tìm thấy: kiểm tra label release=lab3, ruleSelector, YAML, Prometheus Rules/Alerts.
- Alert vẫn Pending: kiểm tra biểu thức và thời gian for, traffic liên tục.
- Prometheus Firing nhưng Alertmanager không có: kiểm tra Alertmanager endpoints, alertmanager config selection và label namespace/lab.
- Alertmanager có nhưng không gửi: kubectl -n monitoring get pods, dùng logs pod Alertmanager container alertmanager, operator logs để xem lỗi auth/SMTP/route. Không sao chép log chứa URL bí mật. Kiểm tra webhook đúng workspace, Secret tên/key, SMTP App Password, TLS, DNS/egress.
- Không có credential thật thì chỉ hoàn thành rule và test Firing; ghi Slack/Email chưa đạt, không giả thông báo.

**Word:** Tả ba rule, tiêu chí kích hoạt, đường đi alert, cách lưu Secret. Gắn C4-01..07.

Tham khảo https://prometheus.io/docs/alerting/latest/configuration/ và https://prometheus-operator.dev/docs/api-reference/api/.

