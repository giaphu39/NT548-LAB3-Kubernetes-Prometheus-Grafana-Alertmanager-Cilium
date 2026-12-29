# NT548 – Lab 3: Kubernetes Microservices Monitoring Stack

Xây dựng hệ thống giám sát (Observability & Alerting) hoàn chỉnh cho ứng dụng microservices trên Kubernetes cục bộ (**Docker Desktop + Kind + Cilium CNI/Ingress**), sử dụng **Helm (`kube-prometheus-stack`)**, **cert-manager**, **Prometheus**, **Alertmanager (Slack & Email)** và **Grafana Dashboards (JSON/ConfigMap)**.

---

## Kiến trúc tổng quan

```text
Client / Traffic Generator (ops/Traffic.ps1)
                 │
                 ▼
  ┌─────────────────────────────────────────┐
  │   Microservices (namespace: lab3-app)   │
  │   gateway ──► catalog & orders (K8s DNS)│
  │   (/metrics: Counter & Histogram HTTP)  │
  └───────────────────┬─────────────────────┘
                      │ ServiceMonitor (release=lab3, port=http)
                      ▼
  ┌─────────────────────────────────────────┐
  │   Monitoring (namespace: monitoring)    │
  │   Prometheus ──► Alertmanager ──► Slack & Gmail (via Secret)
  │       │                                 │
  │       ▼                                 │
  │    Grafana ◄── ConfigMaps (Kustomize + Sidecar)
  └───────────────────┬─────────────────────┘
                      │ 3 HTTPS Ingresses (class: cilium, cert-manager TLS)
                      ▼
  https://prometheus.lab3.test:8443
  https://alertmanager.lab3.test:8443
  https://grafana.lab3.test:8443
```

---

## Công nghệ & phiên bản sử dụng

Tất cả phiên bản được ghim cố định trong [`infra/versions.yaml`](infra/versions.yaml) để đảm bảo tái lập nhất quán:

| Thành phần | Phiên bản | Vai trò |
|---|---|---|
| Kind / Kubernetes | `v0.27.0` / `v1.32.2` | Cụm Kubernetes local 1 control-plane (`kind-lab3`) |
| Cilium | `1.17.5` | CNI (eBPF), `kubeProxyReplacement` và L7 Ingress Controller |
| `kube-prometheus-stack` | `69.8.2` | Prometheus Operator, Prometheus, Alertmanager, Grafana, Node Exporter, `kube-state-metrics` |
| `cert-manager` | `v1.17.2` | Tự động cấp chứng chỉ TLS self-signed qua `ClusterIssuer` |
| Microservices App | `nt548/lab3-app:1.0` | 3 dịch vụ Python (`gateway`, `catalog`, `orders`) xuất HTTP metrics chuẩn Prometheus |

---

## 5 hạng mục triển khai chính

1. **Câu 1 – Monitoring Stack bằng Helm:** Cài đặt Helm release `lab3` (`kube-prometheus-stack` `69.8.2`) vào namespace `monitoring` với cấu hình tập trung tại [`monitoring/values.yaml`](monitoring/values.yaml) (không chứa token/mật khẩu, tắt dashboard mặc định của chart).
2. **Câu 2 – HTTPS với `cert-manager` & Cilium Ingress:** Tạo `ClusterIssuer` self-signed ([`monitoring/tls/issuer.yaml`](monitoring/tls/issuer.yaml)) và 3 Ingress dùng `ingressClassName: cilium` ([`monitoring/tls/ingresses.yaml`](monitoring/tls/ingresses.yaml)) cung cấp HTTPS riêng cho Prometheus, Alertmanager và Grafana.
3. **Câu 3 – Ứng dụng Microservices & `ServiceMonitor`:** Triển khai 3 Deployment/Service (`gateway`, `catalog`, `orders`) trong namespace `lab3-app` ([`k8s/app/workloads.yaml`](k8s/app/workloads.yaml)). `gateway` gọi `catalog` và `orders` qua Kubernetes DNS, xuất `/metrics` (`lab3_http_requests_total`, `lab3_http_request_duration_seconds`) và được Prometheus scrape tự động qua [`monitoring/metrics/servicemonitor.yaml`](monitoring/metrics/servicemonitor.yaml) (`Target UP`).
4. **Câu 4 – Alerting (`PrometheusRule` + Slack & Email):** Định nghĩa 3 luật cảnh báo tùy chỉnh (`Lab3GatewayUnavailable`, `Lab3GatewayHighErrorRate`, `Lab3NodeCPUHigh`) trong [`monitoring/alerts/rules.yaml`](monitoring/alerts/rules.yaml). Cấu hình `AlertmanagerConfig` mẫu tại [`monitoring/alerts/notification.example.yaml`](monitoring/alerts/notification.example.yaml), lưu Slack Webhook và Gmail SMTP App Password trong Kubernetes Secret `lab3-notify` qua `SecretKeySelector`.
5. **Câu 5 – Tự xây dựng 2 Grafana Dashboards (JSON/ConfigMap):** Thiết kế mới 2 dashboard JSON tại [`monitoring/dashboards/cluster.json`](monitoring/dashboards/cluster.json) (lọc theo biến `$namespace`: CPU, RAM, Pod count, Pod phase) và [`monitoring/dashboards/application.json`](monitoring/dashboards/application.json) (Request rate, 5xx error rate %, P95 latency, Available replicas), đóng gói qua Kustomize [`monitoring/dashboards/kustomization.yaml`](monitoring/dashboards/kustomization.yaml) và tự nạp bằng Grafana sidecar (`grafana_dashboard=1`).

---

## Cấu trúc thư mục & tệp tin

| Đường dẫn | Mô tả |
|---|---|
| [`infra/`](infra/) | Cấu hình hạ tầng: `kind.yaml` (Kind cluster), `cilium-values.yaml` (Cilium CNI + Ingress), `versions.yaml` |
| [`app/`](app/) | Mã nguồn Python microservices (`server.py`), `Dockerfile` và bộ unit test (`tests/test_server.py`) |
| [`k8s/app/`](k8s/app/) | Manifest Kubernetes cho ứng dụng: `namespace.yaml` (`lab3-app`) và `workloads.yaml` (3 Deployment + 3 Service) |
| [`monitoring/values.yaml`](monitoring/values.yaml) | File cấu hình Helm cho `kube-prometheus-stack` (Câu 1) |
| [`monitoring/tls/`](monitoring/tls/) | `issuer.yaml` (`ClusterIssuer` self-signed) và `ingresses.yaml` (3 HTTPS Ingress `cilium`) (Câu 2) |
| [`monitoring/metrics/`](monitoring/metrics/) | `servicemonitor.yaml` cho phép Prometheus scrape `gateway` (Câu 3) |
| [`monitoring/alerts/`](monitoring/alerts/) | `rules.yaml` (3 `PrometheusRule`) và `notification.example.yaml` (mẫu `AlertmanagerConfig`) (Câu 4) |
| [`monitoring/dashboards/`](monitoring/dashboards/) | `cluster.json`, `application.json` và `kustomization.yaml` sinh ConfigMap `grafana_dashboard=1` (Câu 5) |
| [`ops/`](ops/) | Tiện ích vận hành: `New-NotificationSecret.ps1` (nhập ẩn Secret), `Traffic.ps1` (sinh traffic `normal`/`slow`/`error`), `validate.py` (kiểm tra cú pháp tĩnh) |
| [`docs/guide/`](docs/guide/) | Hướng dẫn cài đặt, triển khai từng bước từ Câu 0 → Câu 5 và kịch bản kiểm thử |
| [`docs/knowledge/`](docs/knowledge/) | Tài liệu giải thích kiến trúc chuyên sâu theo từng câu (Kind/Cilium, Helm, TLS, ServiceMonitor, Slack Webhook/Gmail SMTP, Grafana Sidecar) |

---

## Hướng dẫn cài đặt & triển khai nhanh

### 1. Yêu cầu môi trường
- **Docker Desktop** (Linux containers / WSL2), khuyến nghị ≥ 8 GB RAM khả dụng và ≥ 10 GB đĩa trống.
- Công cụ CLI: `kubectl` (`v1.32.x`), `kind` (`v0.27.0`), `helm` (`3.x`), Python `3.10+` (kèm `pyyaml` nếu chạy `ops/validate.py`).
- Chi tiết cài đặt công cụ xem tại [`docs/guide/0_HUONG-DAN-CAI-CONG-CU.md`](docs/guide/0_HUONG-DAN-CAI-CONG-CU.md).

### 2. Kiểm tra cấu trúc tĩnh trước khi triển khai
```powershell
python -B -m unittest discover -s app/tests -v
python -B ops/validate.py
kubectl kustomize monitoring/dashboards
```

### 3. Thứ tự triển khai đầy đủ
Thực hiện tuần tự từ thư mục `LAB3` với context `kind-lab3`:
1. **Dựng Kind cluster & Cilium CNI:** [`docs/guide/0_HUONG-DAN-CAI-CONG-CU.md`](docs/guide/0_HUONG-DAN-CAI-CONG-CU.md)
2. **Câu 1 – Monitoring Stack (Helm):** [`docs/guide/1_MONITORING-STACK.md`](docs/guide/1_MONITORING-STACK.md)
3. **Câu 2 – `cert-manager` & Cilium HTTPS Ingress:** [`docs/guide/2_TLS-CILIUM-INGRESS.md`](docs/guide/2_TLS-CILIUM-INGRESS.md)
4. **Câu 3 – Build/Deploy App & `ServiceMonitor`:** [`docs/guide/3_APPLICATION-SERVICEMONITOR.md`](docs/guide/3_APPLICATION-SERVICEMONITOR.md)
5. **Câu 4 – `PrometheusRule` & Alertmanager (Slack + Email):** [`docs/guide/4_ALERT-RULES-NOTIFICATION.md`](docs/guide/4_ALERT-RULES-NOTIFICATION.md)
6. **Câu 5 – 2 Grafana Dashboards (Kustomize ConfigMap):** [`docs/guide/5_GRAFANA-DASHBOARDS.md`](docs/guide/5_GRAFANA-DASHBOARDS.md)

Xem tóm tắt trình tự chạy tại [`docs/guide/HUONG-DAN-CHAY.md`](docs/guide/HUONG-DAN-CHAY.md) và kịch bản kiểm thử demo tại [`docs/guide/HUONG-DAN-DEMO.md`](docs/guide/HUONG-DAN-DEMO.md).

### 4. Tài liệu kiến thức chuyên sâu
- Tổng quan & Q&A: [`docs/knowledge/TONG-QUAN-VA-GIAI-THICH-LAB3.md`](docs/knowledge/TONG-QUAN-VA-GIAI-THICH-LAB3.md)
- Chuyên đề từng phần: [`0_HA-TANG-KIND-CILIUM.md`](docs/knowledge/0_HA-TANG-KIND-CILIUM.md) · [`1_MONITORING-STACK-HELM.md`](docs/knowledge/1_MONITORING-STACK-HELM.md) · [`2_TLS-CERT-MANAGER-CILIUM-INGRESS.md`](docs/knowledge/2_TLS-CERT-MANAGER-CILIUM-INGRESS.md) · [`3_MICROSERVICES-METRICS-SERVICEMONITOR.md`](docs/knowledge/3_MICROSERVICES-METRICS-SERVICEMONITOR.md) · [`4_ALERTING-SLACK-WEBHOOK-GMAIL-SMTP.md`](docs/knowledge/4_ALERTING-SLACK-WEBHOOK-GMAIL-SMTP.md) · [`5_GRAFANA-DASHBOARDS-CONFIGMAP-SIDECAR.md`](docs/knowledge/5_GRAFANA-DASHBOARDS-CONFIGMAP-SIDECAR.md)

---

## Kiểm tra kết quả & Dọn dẹp

- **Kiểm tra nhanh trạng thái runtime:**
  ```powershell
  kubectl get nodes
  helm list -n monitoring
  kubectl -n monitoring get pods,ingress,certificate,servicemonitor,prometheusrule,alertmanagerconfig
  kubectl -n monitoring get configmap -l grafana_dashboard=1
  kubectl -n lab3-app get deploy,pod,svc
  ```
- **Dọn dẹp sau khi hoàn tất:**
  ```powershell
  kind delete cluster --name lab3
  ```

---

## Nguyên tắc bảo mật
- Không commit Slack Incoming Webhook URL, Gmail SMTP App Password, file `*.local.yaml` hay bất kỳ Secret manifest nào lên Git.
- Luôn tạo Secret `lab3-notify` bằng script nhập ẩn `ops/New-NotificationSecret.ps1` và tham chiếu gián tiếp qua `SecretKeySelector`.
- Ứng dụng demo trong `app/` có endpoint mô phỏng lỗi (`/api/fail`, `/api/slow`), chỉ sử dụng cho mục đích học tập trên cluster cục bộ.
