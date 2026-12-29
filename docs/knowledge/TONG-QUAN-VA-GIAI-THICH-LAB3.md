# Giải thích dễ hiểu toàn bộ Lab 3 (NT548) — Từng câu một

Tài liệu này tổng hợp kiến trúc và luồng hoạt động của toàn bộ Lab 3 theo từng câu. Để đọc sâu hơn về kiến trúc, khái niệm nền tảng và cách làm chi tiết của từng phần, xem các tệp chuyên đề đi kèm:

- [0. Hạ tầng Kind & Cilium CNI](0_HA-TANG-KIND-CILIUM.md)
- [1. Câu 1 – Monitoring Stack & Helm](1_MONITORING-STACK-HELM.md)
- [2. Câu 2 – TLS, cert-manager & Cilium Ingress](2_TLS-CERT-MANAGER-CILIUM-INGRESS.md)
- [3. Câu 3 – Microservices, HTTP Metrics & ServiceMonitor](3_MICROSERVICES-METRICS-SERVICEMONITOR.md)
- [4. Câu 4 – Alerting, Slack Webhook, Gmail App Password & Secret](4_ALERTING-SLACK-WEBHOOK-GMAIL-SMTP.md)
- [5. Câu 5 – Grafana Dashboards JSON, Kustomize ConfigMap & Sidecar](5_GRAFANA-DASHBOARDS-CONFIGMAP-SIDECAR.md)

---

## 0. Bức tranh tổng thể: Nãy giờ mình vừa xây cái gì?

Hãy tưởng tượng bạn có một hệ thống bán hàng nhỏ chạy trên Kubernetes gồm **3 dịch vụ (microservices)**: `gateway` (cổng nhận request), `catalog` (danh mục sản phẩm) và `orders` (đơn hàng).

Nếu ứng dụng chạy mà **không có giám sát (monitoring)** thì khi web bị chậm, bị lỗi 503 hay bị sập pod, bạn sẽ **mù tịt** cho tới khi khách hàng la lên. Lab 3 giải quyết trọn gói bài toán đó bằng bộ ba kinh điển trong DevOps:

```text
Người dùng / Script Traffic.ps1
          │
          ▼
   [ Ứng dụng 3 microservices ]  (namespace: lab3-app)
   gateway ──► catalog & orders
   (mở cổng /metrics xuất số liệu HTTP)
          │
          │  (1) ServiceMonitor chỉ đường cho Prometheus tới kéo số liệu mỗi 15s
          ▼
   [ Prometheus ]  (namespace: monitoring)
   Lưu toàn bộ metrics + kiểm tra 3 luật cảnh báo (PrometheusRule)
       │                                      │
       │ (2) Khi có lỗi vượt ngưỡng (Firing)   │ (3) Vẽ biểu đồ trực quan
       ▼                                      ▼
 [ Alertmanager ]                        [ Grafana ]
 Đọc Secret (Slack Webhook +             Tự nạp 2 Dashboard JSON
 Gmail App Password)                     từ ConfigMap (Sidecar)
       │                                      │
       ▼                                      ▼
  Bắn tin nhắn về                       Xem trên trình duyệt qua
  Slack #lab3-alerts & Gmail            HTTPS (Cilium Ingress + cert-manager)
```

**Tóm tắt 5 câu của đề bài tương ứng đúng 5 mảnh ghép:**
- **Hạ tầng (Câu 0):** Dựng cụm Kubernetes local (Kind) có mạng Cilium.
- **Câu 1:** Cài trọn bộ "đồ nghề giám sát" (Prometheus, Grafana, Alertmanager, Exporters) bằng Helm.
- **Câu 2:** Bọc HTTPS và gán tên miền đẹp (`*.lab3.test`) cho 3 trang web giám sát bằng Cilium Ingress + cert-manager.
- **Câu 3:** Chạy ứng dụng 3 microservices, xuất số liệu `/metrics` và nối cho Prometheus kéo về thành công (`Target UP`).
- **Câu 4:** Đặt 3 luật báo động; cố tình bắn lỗi 503 để báo động nổ (`Firing`), bắn tin nhắn thật về Slack & Gmail, rồi hồi phục (`Resolved`).
- **Câu 5:** Tự thiết kế 2 bảng điều khiển (Dashboard) Grafana dạng JSON và nạp tự động bằng `ConfigMap`.

---

## Hạ tầng (Câu 0): Docker Desktop + Kind + Cilium CNI

### Tại sao phải làm bước này?
- **Kind (Kubernetes in Docker):** Chạy nguyên một cụm Kubernetes (`lab3`, version `v1.32.2`) ngay bên trong container Docker trên máy tính cá nhân — không tốn tiền thuê AWS/cloud.
- **Cilium CNI (`1.17.5`):** Đề bài **bắt buộc cụm dùng Cilium làm CNI** (thay vì mạng mặc định của Docker Desktop K8s) và dùng **Cilium Ingress Controller** ở Câu 2. Trong [infra/kind.yaml](../../infra/kind.yaml), ta tắt mạng mặc định (`disableDefaultCNI: true`, `kubeProxyMode: "none"`) để Cilium làm chủ toàn bộ mạng và định tuyến bằng công nghệ eBPF.

### Thực tế lúc chạy đã gặp & xử lý lỗi gì? (Rất hay được hỏi!)
1. **Xung đột cổng 8080:** Trên máy Windows, dịch vụ `AgentService` đang chiếm cổng `8080`, nên ta đổi cổng HTTP phụ trong `infra/kind.yaml` sang `8088`, giữ nguyên cổng HTTPS chính `8443 -> 30443`.
2. **WSL2 5.15 thiếu module `xt_TPROXY`:** Mặc định Cilium Ingress dùng `iptables -j TPROXY` để đẩy traffic vào Envoy, nhưng nhân Linux của WSL2 không có module này nên HTTPS bị lỗi kết nối. Cách xử lý chuẩn trong [infra/cilium-values.yaml](../../infra/cilium-values.yaml):
   - Bật `bpf.tproxy: true` (dùng eBPF thay cho iptables TPROXY).
   - Bật `ingressController.hostNetwork.enabled: true` (`sharedListenerPort: 30443`) để Cilium Envoy lắng nghe trực tiếp trên cổng `30443` của node Kind.
   - Gắn IP Cilium Ingress (`10.244.0.199/32`) vào interface `lo` trong node Kind để gói tin phản hồi (`SYN-ACK`) từ các pod Prometheus/Grafana quay về đúng socket của Envoy.

---

## Câu 1 (2 điểm): Triển khai Monitoring Stack bằng Helm

### Ý nghĩa của Câu 1
Thay vì phải tự tay viết hàng chục file YAML để cài từng phần mềm giám sát, trong thực tế DevOps người ta dùng **Helm** (trình quản lý gói cho Kubernetes, giống `apt` hay `npm`) để cài 1 phát ăn ngay chart **`kube-prometheus-stack`** (phiên bản ghim `69.8.2`, release tên `lab3`, cài vào namespace `monitoring`).

### 6 thành phần chính vừa được cài vào namespace `monitoring`
1. **Prometheus Operator (`lab3-monitor-operator`):** "Người quản lý tự động". Nó theo dõi các tài nguyên mở rộng (CRD) như `ServiceMonitor`, `PrometheusRule`, `AlertmanagerConfig`. Hễ bạn apply file YAML mới, Operator tự dịch và reload Prometheus/Alertmanager mà bạn không cần sửa file config tay.
2. **Prometheus (`prometheus-lab3-monitor-prometheus-0`):** Cơ sở dữ liệu chuỗi thời gian (TSDB), cứ 15 giây đi "kéo" (scrape) số liệu từ các target và chạy kiểm tra luật cảnh báo.
3. **Alertmanager (`alertmanager-lab3-monitor-alertmanager-0`):** Nhận cảnh báo từ Prometheus, gom nhóm (tránh spam), rồi gửi thông báo ra Slack và Email.
4. **Grafana (`lab3-grafana`):** Giao diện web vẽ biểu đồ đẹp từ dữ liệu của Prometheus. Có container **sidecar** tự động canh `ConfigMap` để nạp dashboard.
5. **Node Exporter (`lab3-prometheus-node-exporter`):** Thu thập thông số phần cứng của node Linux (CPU, RAM, ổ đĩa, mạng) — dùng cho luật `Lab3NodeCPUHigh` ở Câu 4.
6. **kube-state-metrics (`lab3-kube-state-metrics`):** Đọc trạng thái các đối tượng Kubernetes (bao nhiêu Pod đang Running/Pending, bao nhiêu Replica đang Available) — dùng cho Dashboard ở Câu 5.

### File [monitoring/values.yaml](../../monitoring/values.yaml) làm gì?
- Quy định Prometheus và Alertmanager chỉ nhận các tài nguyên có nhãn **`release: lab3`** (`serviceMonitorSelector`, `ruleSelector`, `alertmanagerConfigSelector`).
- Tắt dashboard có sẵn của chart (`defaultDashboardsEnabled: false`) để Câu 5 dùng hoàn toàn 2 dashboard nhóm tự viết.
- **Không lưu mật khẩu/token** trong file này (`adminPassword: ""` → chart tự sinh mật khẩu ngẫu nhiên vào Kubernetes Secret `lab3-grafana`).

---

## Câu 2 (2 điểm): `cert-manager`, `ClusterIssuer` self-signed và 3 HTTPS Ingress

### Ý nghĩa của Câu 2
Ở Câu 1, Prometheus/Alertmanager/Grafana mới chỉ là `ClusterIP` (chỉ nói chuyện nội bộ bên trong Kubernetes, trình duyệt ngoài không vào được). Câu 2 làm 2 việc:
1. **Mở cửa ra ngoài bằng tên miền riêng (`Ingress`):** Thay vì nhớ IP và port loằng ngoằng, ta dùng **Cilium Ingress Controller** (`ingressClassName: cilium`) để định tuyến 3 tên miền về đúng 3 dịch vụ:
   - `https://prometheus.lab3.test:8443` → `lab3-monitor-prometheus:9090`
   - `https://alertmanager.lab3.test:8443` → `lab3-monitor-alertmanager:9093`
   - `https://grafana.lab3.test:8443` → `lab3-grafana:80`
2. **Bọc mã hóa HTTPS tự động (`cert-manager`):**
   - Cài **`cert-manager v1.17.2`** vào namespace `cert-manager`.
   - Tạo **`ClusterIssuer` tên `lab3-selfsigned`** ([monitoring/tls/issuer.yaml](../../monitoring/tls/issuer.yaml)): hiểu nôm na là "cơ quan tự ký chứng chỉ SSL nội bộ" dùng cho môi trường lab local.
   - Trong [monitoring/tls/ingresses.yaml](../../monitoring/tls/ingresses.yaml), mỗi Ingress gắn dòng `cert-manager.io/cluster-issuer: lab3-selfsigned`. `cert-manager` thấy dòng này sẽ tự động sinh ra 3 `Certificate` và lưu khóa/chứng chỉ vào 3 Secret (`lab3-prometheus-tls`, `lab3-alertmanager-tls`, `lab3-grafana-tls`).

### Tại sao phải sửa file `hosts` của Windows và trình duyệt báo cảnh báo?
- Tên miền `.lab3.test` là tên miền giả lập nội bộ (không mua trên Internet), nên phải thêm 3 dòng `127.0.0.1 *.lab3.test` vào `C:\Windows\System32\drivers\etc\hosts` để máy tính biết trỏ về `127.0.0.1` (cổng `8443` nối vào Kind).
- Vì dùng chứng chỉ **self-signed** (tự ký, không phải Let's Encrypt hay DigiCert), trình duyệt sẽ hiện cảnh báo chưa tin cậy CA — nhưng đường truyền vẫn được mã hóa TLS thực sự.

---

## Câu 3 (2 điểm): 3 Microservices, HTTP Metrics và `ServiceMonitor`

### Ý nghĩa của Câu 3
Câu 1 đã giám sát được Kubernetes, còn Câu 3 là **giám sát chính ứng dụng của mình**.

### Ứng dụng demo hoạt động ra sao? ([app/server.py](../../app/server.py) & [k8s/app/workloads.yaml](../../k8s/app/workloads.yaml))
- Một mã nguồn Python được build thành image `nt548/lab3-app:1.0`, chạy thành **3 Deployment & 3 Service độc lập** trong namespace `lab3-app`:
  - **`gateway`** (port `8080`, đặt tên port là **`http`**): nhận request từ bên ngoài (qua `port-forward localhost:18080`). Khi gọi `/api/summary`, `gateway` gọi tiếp sang `http://catalog:8080` và `http://orders:8080` bằng **Kubernetes DNS** thật.
  - **`catalog`** và **`orders`**: 2 dịch vụ backend trả dữ liệu JSON.
- Để dễ kiểm thử độ trễ và cảnh báo, `gateway` có sẵn:
  - `/api/summary` → trả `200 OK` bình thường.
  - `/api/slow` → cố tình ngủ vài trăm ms rồi trả `200 OK` (để Câu 5 thấy biểu đồ P95 latency tăng vọt).
  - `/api/fail` → cố tình trả **`503 Service Unavailable`** (để Câu 4 gây lỗi kích hoạt cảnh báo).
- **Endpoint `/metrics` của `gateway`** xuất 2 loại metric chuẩn Prometheus:
  1. **Counter `lab3_http_requests_total{route, status}`:** Bộ đếm chỉ tăng, đếm tổng số request theo đường dẫn và mã trạng thái (`200`, `503`). Từ đây tính được Request Rate và Tỷ lệ lỗi 5xx.
  2. **Histogram `lab3_http_request_duration_seconds_bucket{route, le}`:** Chia thời gian xử lý thành các "xô" (bucket: 5ms, 10ms, 50ms, 100ms, 500ms...). Từ đây tính được độ trễ phân vị **P95** (95% request nhanh hơn mức này).

### `ServiceMonitor` ([monitoring/metrics/servicemonitor.yaml](../../monitoring/metrics/servicemonitor.yaml)) kết nối với Prometheus thế nào?
Đây là chỗ giảng viên rất hay hỏi **"3 mắt xích khớp nhau"**:
1. `Prometheus` (trong `values.yaml`) tìm các `ServiceMonitor` có nhãn **`release: lab3`**.
2. `ServiceMonitor` `lab3-gateway` có nhãn **`release: lab3`**, và nó chỉ định đi tìm Service có nhãn **`app: gateway`** trong namespace **`lab3-app`**.
3. `ServiceMonitor` yêu cầu kéo ở endpoint port tên **`http`**, đường dẫn `/metrics` — khớp chính xác với `name: http` trong Service `gateway`.
→ Khi đủ 3 mắt xích này khớp nhau, vào Prometheus → **Targets** sẽ thấy `serviceMonitor/monitoring/lab3-gateway/0` chuyển xanh **`UP (1/1)`**.

---

## Câu 4 (2 điểm): 3 Alert Rules, Alertmanager gửi Slack & Email qua Secret

### Ý nghĩa của Câu 4
Không ai ngồi nhìn biểu đồ 24/24. Câu 4 thiết lập hệ thống **tự động phát hiện sự cố và nhắn tin báo động ngay lập tức**.

### 1. Ba luật cảnh báo tự viết ([monitoring/alerts/rules.yaml](../../monitoring/alerts/rules.yaml))
Đặt trong `PrometheusRule` `lab3-custom-rules` (nhãn `release: lab3`, nhóm `lab3.custom`), tên tự đặt không trùng rule mặc định của chart:
1. **`Lab3GatewayUnavailable` (`severity: critical`):** Nếu pod `gateway` sập (`up == 1` biến mất) kéo dài **`for: 30s`** → báo động khẩn cấp.
2. **`Lab3GatewayHighErrorRate` (`severity: warning`):** Nếu tỷ lệ lỗi HTTP `5xx` trên tổng số request trong 1 phút vượt **25%** (và có tải `> 0.1 req/s`) kéo dài **`for: 30s`** → báo động. *(Đây là rule ta kích hoạt demo chính).*
3. **`Lab3NodeCPUHigh` (`severity: warning`):** Nếu CPU trung bình của node vượt **80%** kéo dài **`for: 1m`** → báo động.

### 2. Vòng đời cảnh báo: `Inactive → Pending → Firing → Resolved`
- **Inactive (Xanh):** Hệ thống bình thường, biểu thức điều kiện sai.
- **Pending (Vàng):** Điều kiện bắt đầu đúng (bắt đầu có nhiều lỗi 503), nhưng **chưa đủ thời gian `for: 30s`**. Mục đích của `for` là chống báo động giả nếu hệ thống chỉ giật nhẹ 1–2 giây rồi hết.
- **Firing (Đỏ):** Lỗi duy trì liên tục đủ `30s` → Prometheus chính thức kích hoạt cảnh báo và đẩy sang **Alertmanager**.
- **Resolved (Hồi phục):** Khi ta tắt traffic lỗi và chạy lại traffic `normal`, tỷ lệ 5xx tụt xuống dưới 25% → Prometheus hạ về Inactive, Alertmanager gửi thêm 1 tin nhắn **`RESOLVED`** (nhờ `sendResolved: true`) báo sự cố đã kết thúc.

### 3. Bảo mật thông tin gửi Slack & Email bằng Kubernetes Secret
- Tuyệt đối **không ghi** Slack Webhook URL hay Gmail App Password vào `values.yaml` hoặc Git.
- Script [ops/New-NotificationSecret.ps1](../../ops/New-NotificationSecret.ps1) cho phép nhập ẩn 2 bí mật này và lưu thẳng vào **Kubernetes Secret `lab3-notify`** (namespace `monitoring`).
- File `AlertmanagerConfig` (`lab3-notifications`, dựa theo [notification.example.yaml](../../monitoring/alerts/notification.example.yaml)) chỉ trỏ tới tên Secret và tên key bằng `SecretKeySelector` (`slack-webhook`, `smtp-password`), lọc đúng nhãn `lab: nt548-lab3` (chỉ gửi 3 rule của mình, không spam các rule mặc định của chart) rồi bắn đồng thời tới Slack `#lab3-alerts` và Gmail qua SMTP `smtp.gmail.com:587` (STARTTLS + Gmail App Password 16 ký tự).

---

## Câu 5 (2 điểm): Tự xây dựng 2 Grafana Dashboard JSON nạp qua ConfigMap

### Ý nghĩa của Câu 5
Nếu bạn bấm tay vẽ biểu đồ trên giao diện Grafana, sau này xóa cluster dựng lại sẽ **mất sạch**. Trong DevOps (Infrastructure as Code), ta lưu dashboard dưới dạng **file JSON trong Git** và để Kubernetes tự nạp vào Grafana qua **`ConfigMap`**.

### Hai Dashboard tự xây dựng ([monitoring/dashboards/](../../monitoring/dashboards/))
1. **`cluster.json` — `NT548 Lab3 - Kubernetes Namespace`:**
   - Có **biến lọc dropdown `$namespace`** ở góc trên bên trái (`lab3-app`, `monitoring`, `kube-system`...). Khi đổi namespace, cả 4 biểu đồ tự động thay đổi theo.
   - **4 panel:** CPU usage (cores), RAM usage (bytes), Tổng số Pod (`Pod count`), và Trạng thái Pod theo phase (`Running`, `Pending`...).
2. **`application.json` — `NT548 Lab3 - Gateway HTTP`:**
   - **4 panel:** Tốc độ request (`HTTP request rate` - req/s), Tỷ lệ lỗi 5xx (`HTTP 5xx error rate %`), Độ trễ `P95 request latency` (dùng `histogram_quantile(0.95, ...)`), và Số lượng replica đang sẵn sàng (`Available replicas`) của 3 dịch vụ `gateway`, `catalog`, `orders`.

### Cơ chế nạp tự động: Kustomize + ConfigMap + Grafana Sidecar
- File [monitoring/dashboards/kustomization.yaml](../../monitoring/dashboards/kustomization.yaml) gom 2 file JSON thành 2 `ConfigMap` (`lab3-cluster-dashboard` và `lab3-app-dashboard`) trong namespace `monitoring`, gắn nhãn bắt buộc **`grafana_dashboard: "1"`**.
- Khi chạy `kubectl apply -k monitoring/dashboards`, container **sidecar** của Grafana (đã bật trong `values.yaml`) tự động quét thấy nhãn `grafana_dashboard=1`, đọc JSON và nạp ngay 2 dashboard vào Grafana mà không cần thao tác tay.

---

## Q&A

1. **Hỏi: Vì sao dùng `kube-prometheus-stack` qua Helm mà không cài lẻ từng cái?**
   - *Đáp:* Chart này tích hợp sẵn cả 6 thành phần (gồm Prometheus Operator và các CRD `ServiceMonitor`, `PrometheusRule`, `AlertmanagerConfig`) giúp quản lý cấu hình giám sát hoàn toàn theo kiểu khai báo YAML (declarative) chuẩn Kubernetes.
2. **Hỏi: Làm sao Prometheus tự biết địa chỉ Pod `gateway` để kéo `/metrics`?**
   - *Đáp:* Nhờ 3 mắt xích: Prometheus chọn `ServiceMonitor` có nhãn `release: lab3` → `ServiceMonitor` chọn Service có nhãn `app: gateway` ở namespace `lab3-app` → khớp cổng đặt tên `http` và path `/metrics`.
3. **Hỏi: Khác biệt giữa `Pending` và `Firing` trong alert là gì?**
   - *Đáp:* `Pending` là biểu thức điều kiện đã đúng nhưng chưa đủ thời gian `for` (30s) để chống báo động giả; đủ thời gian `for` mới chuyển sang `Firing` và đẩy sang Alertmanager gửi thông báo.
4. **Hỏi: Mật khẩu Email và Slack Webhook được bảo mật thế nào?**
   - *Đáp:* Không ghi vào `values.yaml` hay Git; được nạp vào Kubernetes Secret `lab3-notify` và `AlertmanagerConfig` chỉ tham chiếu gián tiếp qua `SecretKeySelector`. File cấu hình local (`notification.local.yaml`) được đưa vào `.gitignore`.
5. **Hỏi: Làm sao 2 dashboard tự hiện trong Grafana mà không cần bấm Import tay?**
   - *Đáp:* Dùng Kustomize đóng gói 2 file JSON thành `ConfigMap` có nhãn `grafana_dashboard=1`; container Grafana sidecar tự động theo dõi namespace `monitoring` và nạp vào Grafana.
6. **Hỏi: Chứng chỉ TLS ở Câu 2 có phải HTTPS thật không? Sao trình duyệt vẫn báo cảnh báo?**
   - *Đáp:* Là HTTPS mã hóa TLS thật do `cert-manager` cấp cho 3 Ingress của Cilium, nhưng vì đề yêu cầu dùng `ClusterIssuer` **self-signed** (không phải CA công cộng như Let's Encrypt) nên trình duyệt báo chưa tin cậy tổ chức ký.
