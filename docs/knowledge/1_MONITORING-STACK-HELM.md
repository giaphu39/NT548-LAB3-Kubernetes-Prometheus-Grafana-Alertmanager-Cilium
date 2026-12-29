# Câu 1: Kiến trúc Monitoring Stack và Helm (`kube-prometheus-stack`)

## 1. Helm là gì? (Chart, Repository, Release, Values)
Triển khai trọn bộ hệ thống giám sát trên Kubernetes cần hàng chục tài nguyên (Deployment, StatefulSet, DaemonSet, Service, RBAC, ConfigMap, CRD...). Viết và bảo trì tay toàn bộ số YAML này rất dễ sai sót.
- **Helm** là trình quản lý gói (package manager) cho Kubernetes.
- **Chart:** Gói khuôn mẫu chứa sẵn toàn bộ file YAML có tham số hóa (ở đây là `prometheus-community/kube-prometheus-stack`).
- **Version pinning (`--version 69.8.2`):** Ghim cố định phiên bản chart để lần sau cài lại trên máy khác vẫn ra kết quả giống hệt nhau.
- **Release (`lab3`):** Một bản cài đặt cụ thể của chart trong namespace `monitoring`.
- **`values.yaml` (`monitoring/values.yaml`):** File cấu hình ghi đè các giá trị mặc định của chart mà không cần sửa trực tiếp mã nguồn chart.

## 2. CRD và Prometheus Operator là gì?
- **CRD (Custom Resource Definition):** Cơ chế cho phép mở rộng API của Kubernetes thêm các loại đối tượng mới ngoài Pod/Service/Deployment. Chart cài thêm các CRD quan trọng: `Prometheus`, `Alertmanager`, `ServiceMonitor`, `PrometheusRule`, `AlertmanagerConfig`.
- **Prometheus Operator (`lab3-monitor-operator`):** Controller chạy liên tục trong cluster, lắng nghe các CRD trên. Khi bạn `kubectl apply` một `ServiceMonitor` hoặc `PrometheusRule`, Operator tự sinh lại file cấu hình gốc (`prometheus.yml`, `alertmanager.yml`) và gọi reload nóng mà không làm gián đoạn dịch vụ.

## 3. Vai trò của 6 thành phần trong stack
```text
                  ┌──────────────────────────────────────┐
                  │        Prometheus Operator           │
                  │  (đọc CRD -> sinh config & reload)   │
                  └───────────┬──────────────┬───────────┘
                              ▼              ▼
  Node Exporter ──────► [ Prometheus ] ──► [ Alertmanager ] ──► Slack / Email
  kube-state-metrics ─►       │
  App (/metrics) ─────►       ▼
                         [ Grafana ] (vẽ dashboard)
```
1. **Prometheus Operator:** Điều phối cấu hình Prometheus & Alertmanager từ CRD.
2. **Prometheus (`v3.2.1`):** Thu thập (scrape) metrics định kỳ 15s, lưu dữ liệu chuỗi thời gian (TSDB) trong 1 ngày (`retention: 1d`), đánh giá luật cảnh báo.
3. **Alertmanager (`v0.28.1`):** Tiếp nhận cảnh báo từ Prometheus, gom nhóm (grouping), khử trùng lặp (deduplication), định tuyến và gửi thông báo.
4. **Grafana (`lab3-grafana`):** Giao diện trực quan hóa metrics từ Prometheus; có container sidecar tự động nạp dashboard từ `ConfigMap`.
5. **Node Exporter:** DaemonSet chạy trên node, đọc trực tiếp thông số hệ điều hành Linux (CPU, RAM, disk I/O, network).
6. **kube-state-metrics:** Lắng nghe Kubernetes API Server để chuyển trạng thái đối tượng K8s (số Pod, Pod phase Running/Pending, số Replica sẵn sàng của Deployment) thành metrics cho Prometheus.

## 4. Giải thích cấu hình trong `monitoring/values.yaml`
- **Tắt scrape control-plane không khả dụng trên Kind/Cilium** (`kubeControllerManager`, `kubeScheduler`, `kubeEtcd`, `kubeProxy` đặt `enabled: false`): vì Kind + Cilium không mở các cổng metrics mặc định đó, tắt đi giúp tránh cảnh báo giả.
- **Selector theo nhãn `release: lab3`:**
  - `serviceMonitorSelectorNilUsesHelmValues: false` + `matchLabels: { release: lab3 }`
  - `ruleSelectorNilUsesHelmValues: false` + `matchLabels: { release: lab3 }`
  - `alertmanagerConfigSelector`: `matchLabels: { release: lab3 }`
  → Chỉ những tài nguyên gắn nhãn `release: lab3` mới được Prometheus/Alertmanager chọn, giúp kiểm soát rõ ràng và khớp yêu cầu đề.
- **Bảo mật:** `grafana.adminPassword: ""` — tuyệt đối không ghi mật khẩu vào `values.yaml`; chart tự sinh mật khẩu ngẫu nhiên vào Secret `lab3-grafana`.
- **Dashboard & Datasource:** Tắt `defaultDashboardsEnabled: false` (để Câu 5 tự xây dashboard), bật sidecar quét nhãn `grafana_dashboard="1"` trong namespace `monitoring`, và khai báo datasource Prometheus cố định `uid: prometheus`.
