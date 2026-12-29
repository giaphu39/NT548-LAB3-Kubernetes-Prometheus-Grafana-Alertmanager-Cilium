# Câu 4: Kiến trúc Alerting, Slack Incoming Webhook, Gmail App Password & Kubernetes Secret

## 1. Luồng cảnh báo từ đầu tới cuối
```text
Traffic lỗi 503 ──► gateway (/metrics)
                         │ (Prometheus scrape mỗi 15s)
                         ▼
                 [ Prometheus ] đánh giá 3 rule trong PrometheusRule
                   Inactive ──► Pending (chờ đủ `for: 30s`) ──► Firing
                                                                   │
                                                                   ▼
                                                           [ Alertmanager ]
                                                    đọc AlertmanagerConfig
                                                    (match label: lab=nt548-lab3)
                                                    lấy credential từ Secret lab3-notify
                                                       ├──► HTTP POST ──► Slack Webhook (#lab3-alerts)
                                                       └──► SMTP TLS  ──► Gmail (amalkin3920@gmail.com)
```

## 2. Cấu trúc `PrometheusRule` (`monitoring/alerts/rules.yaml`)
Tài nguyên `PrometheusRule` tên `lab3-custom-rules` (nhãn `release: lab3`, nhóm `lab3.custom`) định nghĩa 3 luật độc lập, không trùng rule mặc định của chart:

| Rule | Ý nghĩa | Biểu thức (`expr`) | `for` | `severity` |
|---|---|---|---|---|
| `Lab3GatewayUnavailable` | Pod gateway sập / mất scrape | `absent(up{namespace="lab3-app",service="gateway"} == 1)` | `30s` | `critical` |
| `Lab3GatewayHighErrorRate` | Tỷ lệ lỗi HTTP 5xx > 25% khi có tải (> 0.1 req/s) | `(sum(rate(...status=~"5.."[1m])) / clamp_min(sum(rate(...[1m])), 0.001)) > 0.25 and sum(rate(...[1m])) > 0.1` | `30s` | `warning` |
| `Lab3NodeCPUHigh` | CPU node vượt 80% trong 5 phút | `(1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))) > 0.8` | `1m` | `warning` |

- **Tại sao cần trường `for`?** Để chống báo động giả (flapping). Khi biểu thức vừa đúng, alert ở trạng thái **`Pending`**; chỉ khi lỗi kéo dài liên tục đủ `for` (`30s`) thì mới chuyển sang **`Firing`** và gửi sang Alertmanager.
- **Nhãn `lab: nt548-lab3` và `namespace: monitoring`:** Giúp Alertmanager chỉ định tuyến đúng 3 rule của nhóm tới Slack/Email, không gửi spam hàng chục rule hệ thống mặc định của chart.
- **`annotations` (`summary`, `description`):** Chứa nội dung mô tả dễ hiểu cho con người, được chèn vào tin nhắn Slack và nội dung Email.

## 3. Slack Incoming Webhook là gì?
- **Webhook** là một đường dẫn URL đặc biệt (API endpoint một chiều) cho phép hệ thống ngoài **gửi dữ liệu (HTTP POST JSON)** trực tiếp vào ứng dụng mà không cần đăng nhập bằng tài khoản/mật khẩu phức tạp.
- **Slack Incoming Webhook** có dạng `https://hooks.slack.com/services/T.../B.../xxx`, được tạo từ Slack App gắn cố định với một channel cụ thể (`#lab3-alerts`).
- Khi alert nổ, Alertmanager chỉ cần gửi một request `POST` chứa tiêu đề (`FIRING - Lab3GatewayHighErrorRate`) và nội dung (`summary` + `description`) tới URL này → Slack App lập tức đăng tin nhắn vào `#lab3-alerts`.
- **Lưu ý bảo mật:** Bất kỳ ai có đường link Webhook này đều có thể gửi tin nhắn vào channel `#lab3-alerts`, nên URL Webhook được xem là **bí mật (credential)** — tuyệt đối không commit lên Git hay chụp vào ảnh báo cáo.

## 4. Gmail SMTP và Gmail App Password (16 ký tự) là gì?
- **SMTP (Simple Mail Transfer Protocol):** Giao thức tiêu chuẩn để gửi email. Với Gmail, máy chủ SMTP là `smtp.gmail.com`, cổng **`587`** sử dụng mã hóa **STARTTLS** (`requireTLS: true`).
- **Tại sao dùng mật khẩu Gmail thường bị lỗi `535 5.7.8 Username and Password not accepted`?**
  - Vì lý do bảo mật, Google đã chặn các ứng dụng bên thứ ba đăng nhập SMTP bằng mật khẩu tài khoản Google thông thường.
- **Gmail App Password là gì?**
  - Là một **mật khẩu riêng 16 ký tự** được tạo sau khi bật **Xác minh 2 bước (2-Step Verification)** trên Google Account (`myaccount.google.com/apppasswords`).
  - Nó chỉ cấp quyền đăng nhập cho đúng 1 ứng dụng (ở đây là Alertmanager), **không cần nhập OTP 2FA mỗi lần gửi mail**, và có thể **thu hồi (revoke) độc lập** sau khi làm xong bài lab mà không cần đổi mật khẩu Gmail chính.

## 5. Kubernetes Secret & `SecretKeySelector` bảo mật ra sao?
- Thay vì viết thẳng Webhook URL và App Password vào `values.yaml` hay `AlertmanagerConfig` (dễ lộ khi push GitHub), ta chạy script `ops/New-NotificationSecret.ps1`:
  - Script dùng `Read-Host -AsSecureString` để người dùng dán ẩn 2 bí mật, không in ra màn hình, không lưu ra file.
  - Tạo đối tượng **Kubernetes Secret** tên `lab3-notify` (namespace `monitoring`) chứa 2 key: `slack-webhook` và `smtp-password`.
- Trong `AlertmanagerConfig` (`lab3-notifications`), ta chỉ khai báo **tham chiếu gián tiếp (`SecretKeySelector`)**:
  - `slackConfigs[0].apiURL`: `{ name: lab3-notify, key: slack-webhook }`
  - `emailConfigs[0].authPassword`: `{ name: lab3-notify, key: smtp-password }`
- File `monitoring/alerts/notification.local.yaml` (chứa địa chỉ email thật) được đưa vào `.gitignore`; repo Git chỉ lưu file mẫu `notification.example.yaml`.

## 6. Cơ chế gom nhóm và hồi phục của Alertmanager
- `groupBy: [alertname]`: Gom các alert cùng tên thành 1 thông báo thay vì bắn lẻ tẻ.
- `groupWait: 10s`: Chờ 10 giây kể từ khi nhận alert đầu tiên để gom thêm nếu có, rồi mới gửi.
- `groupInterval: 30s` / `repeatInterval: 4h`: Khoảng chờ gửi cập nhật nhóm mới và nhắc lại nếu lỗi kéo dài.
- `sendResolved: true`: Khi dừng `Traffic.ps1 -Mode error` và chạy lại `normal`, Prometheus hạ alert về `Inactive` → Alertmanager tự động gửi tiếp thông báo **`RESOLVED`** qua cả Slack và Gmail.
