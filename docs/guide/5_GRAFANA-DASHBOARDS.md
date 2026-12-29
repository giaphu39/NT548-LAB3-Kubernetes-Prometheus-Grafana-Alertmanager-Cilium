# Câu 5 (2 điểm) - Hai dashboard tự xây dựng

Sau C1, C3, đảm bảo Prometheus scrape dữ liệu. Mở terminal port-forward gateway như C3.

```powershell
kubectl config current-context
kubectl kustomize monitoring/dashboards
kubectl apply -k monitoring/dashboards
kubectl -n monitoring get configmap -l grafana_dashboard=1
pwsh -File ops/Traffic.ps1 -Mode normal -Seconds 120
```

Kustomize đóng gói hai JSON thành ConfigMap có key cluster.json/application.json và label grafana_dashboard=1. Grafana sidecar theo dõi ConfigMap monitoring, tự nạp dashboard. Không dùng dashboard có sẵn của kube-prometheus-stack. Datasource Prometheus UID prometheus đã cấu hình trong values.yaml. Chờ 30–60 giây, mở Grafana HTTPS, Dashboards -> tìm:

- NT548 Lab3 - Kubernetes Namespace (UID nt548-lab3-cluster).
- NT548 Lab3 - Gateway HTTP (UID nt548-lab3-app).

Dashboard namespace có dropdown namespace, chọn lab3-app rồi monitoring để xác nhận thay đổi số liệu. 4 panel: CPU usage (cores), RAM (bytes), Pod count, Pod status theo phase. Dashboard ứng dụng có request rate, 5xx ratio %, P95 latency (seconds), available replicas theo Deployment. Time range Last 15 minutes, refresh 10s. Sinh traffic ít nhất 1–2 phút để rate/histogram có mẫu.

Có thể tạo traffic slow trong 90 giây cho P95 thay đổi, sau đó normal:
```powershell
pwsh -File ops/Traffic.ps1 -Mode slow -Seconds 90
pwsh -File ops/Traffic.ps1 -Mode normal -Seconds 90
```

Để minh chứng error rate thay đổi, tận dụng lịch sử traffic 503 của C4 (không gửi thêm cảnh báo không cần thiết).

**C5-01:** Chụp hai ConfigMap, label grafana_dashboard=1.  
**C5-02:** Chụp dashboard namespace đủ 4 panel + dropdown lab3-app.  
**C5-03:** Chụp lọc namespace monitoring, chứng minh biến lọc.  
**C5-04:** Chụp dashboard app đủ 4 panel có traffic thật.  
**C5-05:** Chụp một panel query PromQL (Edit) và file JSON tương ứng.

No data:
- Kiểm tra Prometheus query tại Targets/Graph; dashboard chỉ đọc metrics thật.
- Nếu panel cluster thiếu CPU/RAM, kiểm tra kubelet cAdvisor target (kube-prometheus-stack), metrics container_cpu_usage_seconds_total và container_memory_working_set_bytes.
- Nếu Pod thiếu, kiểm tra kube-state-metrics target và kube_pod_info.
- Nếu app thiếu, xem C3 target UP và sinh traffic.
- Nếu dashboard chưa được nạp, xem Grafana sidecar logs, ConfigMap data key và label. Datasource UID kiểm tra tại Grafana Connections -> Data sources (UID prometheus).

**Word:** Giải thích nguồn metrics, 2 dashboard, biến namespace, ConfigMap và sidecar. Đính kèm C5-01..05. Nếu sửa dashboard trong UI, xuất JSON bản thực tế thay thế file tương ứng và apply -k để repo tái lập được.

