# Câu 5: Kiến trúc Grafana Dashboards JSON, Kustomize `ConfigMap` & Sidecar

## 1. Tại sao lưu Dashboard dạng JSON và nạp qua `ConfigMap`?
Trong môi trường Kubernetes/DevOps (triết lý **Configuration as Code / GitOps**):
- Nếu tạo dashboard bằng cách bấm tay trên giao diện Grafana, khi xóa cluster hoặc dựng lại pod Grafana (không gắn Persistent Volume), toàn bộ dashboard sẽ **mất sạch**.
- Khi lưu dashboard thành **file JSON trong Git** (`monitoring/dashboards/cluster.json`, `application.json`) và đóng gói thành Kubernetes **`ConfigMap`**, chỉ cần chạy `kubectl apply -k monitoring/dashboards` là toàn bộ dashboard được tái tạo giống hệt 100% trên mọi cluster.

## 2. Cơ chế Kustomize + `ConfigMap` + Grafana Sidecar
```text
cluster.json + application.json + kustomization.yaml
         │
         │  kubectl apply -k monitoring/dashboards
         ▼
2 Kubernetes ConfigMap trong namespace monitoring:
  • lab3-cluster-dashboard  (label: grafana_dashboard=1)
  • lab3-app-dashboard      (label: grafana_dashboard=1)
         │
         │  Grafana Sidecar (container chạy song song trong pod lab3-grafana)
         │  liên tục quét ConfigMap có label grafana_dashboard="1"
         ▼
  Tự động ghi file JSON vào thư mục provisioning của Grafana
         │
         ▼
  Grafana hiển thị ngay 2 Dashboard (kết nối datasource UID: prometheus)
```
- **Kustomize (`kustomization.yaml`):** Dùng `configMapGenerator` để tự động nhúng nội dung file JSON vào trường `data` của `ConfigMap` (và gắn `disableNameSuffixHash: true` để giữ tên ConfigMap cố định, gọn đẹp).
- **Grafana Sidecar:** Container phụ chạy chung pod với Grafana (cấu hình trong `monitoring/values.yaml`: `sidecar.dashboards.enabled: true`, `label: grafana_dashboard`, `labelValue: "1"`). Hễ có ConfigMap mới/sửa đổi mang đúng nhãn này, sidecar tự nạp mà không cần restart Grafana.

## 3. Phân tích 2 Dashboard và các truy vấn PromQL

### Dashboard 1: `NT548 Lab3 - Kubernetes Namespace` (`cluster.json`)
- **Biến lọc động (`templating`):** Khai báo biến `$namespace` lấy danh sách từ metric `kube_pod_info`. Khi người dùng chọn `lab3-app` hay `monitoring` ở dropdown góc trên bên trái, mọi truy vấn PromQL bên dưới tự thay `$namespace` bằng giá trị vừa chọn.
- **4 Panel chính:**
  1. **CPU usage by namespace (cores):** `sum by (namespace) (rate(container_cpu_usage_seconds_total{namespace="$namespace", container!=""}[5m]))` — lấy từ cAdvisor/kubelet.
  2. **RAM usage by namespace (bytes):** `sum by (namespace) (container_memory_working_set_bytes{namespace="$namespace", container!=""})` — đo RAM thực tế đang sử dụng (working set).
  3. **Pod count by namespace:** `count by (namespace) (kube_pod_info{namespace="$namespace"})` — lấy từ `kube-state-metrics`.
  4. **Pod status by namespace:** `sum by (namespace, phase) (kube_pod_status_phase{namespace="$namespace"} == 1)` — phân tách số Pod theo trạng thái `Running`, `Pending`, `Failed`...

### Dashboard 2: `NT548 Lab3 - Gateway HTTP` (`application.json`)
- Giám sát trực tiếp ứng dụng microservices trong namespace `lab3-app` với **4 Panel** (bộ 4 chỉ số vàng – Golden Signals: Traffic, Errors, Latency, Saturation/Availability):
  1. **HTTP request rate (req/s):** `sum(rate(lab3_http_requests_total{namespace="lab3-app",service="gateway"}[1m]))` — tốc độ lưu lượng vào `gateway`.
  2. **HTTP 5xx error rate (%):** `100 * (sum(rate(...status=~"5.."[1m])) / clamp_min(sum(rate(...[1m])), 0.001))` — tỷ lệ phần trăm lỗi 5xx (dùng `clamp_min` để tránh chia cho 0 khi không có traffic).
  3. **P95 request latency (seconds):** `histogram_quantile(0.95, sum by (le) (rate(lab3_http_request_duration_seconds_bucket{namespace="lab3-app",service="gateway"}[5m])))` — tính độ trễ phân vị thứ 95 từ các bucket của Histogram.
  4. **Available replicas:** `kube_deployment_status_replicas_available{namespace="lab3-app"}` — theo dõi số replica sẵn sàng của cả 3 Deployment (`gateway`, `catalog`, `orders`).

## 4. Cách kiểm tra Câu 5 đạt yêu cầu
- `kubectl -n monitoring get configmap -l grafana_dashboard=1 --show-labels` → thấy đủ 2 ConfigMap `lab3-cluster-dashboard` và `lab3-app-dashboard`.
- Mở Grafana HTTPS → Dashboards: thấy đúng 2 dashboard tự xây dựng (không có dashboard mặc định của chart).
- Đổi dropdown `Namespace` từ `lab3-app` sang `monitoring` thấy số liệu CPU/RAM/Pod (3 → 6) thay đổi trực tiếp.
- Mở Dashboard `Gateway HTTP` thấy đủ 4 panel có dữ liệu thực tế từ các đợt chạy `Traffic.ps1` (`normal`, `slow`, `error`).
