# Câu 3 (2 điểm) - 3 microservices + HTTP metrics + ServiceMonitor

## 3.1. Build ứng dụng và triển khai

```powershell
kubectl config current-context
python -B -m unittest discover -s app/tests -v
docker build -t nt548/lab3-app:1.0 app
kind load docker-image nt548/lab3-app:1.0 --name lab3
kubectl apply -f k8s/app/namespace.yaml
kubectl apply -f k8s/app/workloads.yaml
kubectl -n lab3-app rollout status deployment/gateway --timeout=180s
kubectl -n lab3-app rollout status deployment/catalog --timeout=180s
kubectl -n lab3-app rollout status deployment/orders --timeout=180s
kubectl -n lab3-app get deploy,pod,svc,ep
```

**C3-01:** Chụp 3 Service/Deployment, Pod Ready. Một image dùng chung 3 ROLE nhưng các Deployment/Service độc lập, gateway gọi Catalog/Orders thật qua DNS.

Mở terminal A (để chạy suốt C3–C5):
```powershell
kubectl -n lab3-app port-forward svc/gateway 18080:8080
```
Terminal B:
```powershell
curl.exe http://localhost:18080/api/summary
curl.exe http://localhost:18080/api/slow
curl.exe http://localhost:18080/api/fail
curl.exe http://localhost:18080/metrics
```
/api/fail cố ý trả 503, không phải lỗi deployment. /metrics có lab3_http_requests_total với label status (200/503), histogram duration seconds. /healthz và /metrics không được đưa vào số request API.

**C3-02:** Chụp JSON summary (thấy catalog và orders) + /metrics với status và latency bucket.

## 3.2. Scrape Prometheus

```powershell
kubectl apply -f monitoring/metrics/servicemonitor.yaml
kubectl -n monitoring get servicemonitor lab3-gateway -o yaml
kubectl -n lab3-app get svc gateway -o yaml
kubectl -n monitoring get prometheus -o yaml
```

ServiceMonitor nằm monitoring, có label release=lab3; chọn Service app=gateway ở lab3-app, endpoint port tên http, path /metrics. Đợi 30–60 giây. Mở Prometheus HTTPS -> Status -> Targets (hoặc /targets).
- Tìm target serviceMonitor/monitoring/lab3-gateway/0, phải UP.
- Query up{namespace="lab3-app",service="gateway"} -> 1.
- Query lab3_http_requests_total{namespace="lab3-app",service="gateway"} -> dữ liệu status.
- Query lab3_http_request_duration_seconds_count -> số quan sát.

**C3-03:** Chụp manifest/label/port.  
**C3-04:** Chụp target UP.  
**C3-05:** Chụp query request metric, status và duration.

Nếu target không xuất hiện, đối chiếu serviceMonitorSelector, release label, namespaceSelector, endpoint name http. Nếu DOWN, kiểm tra app Ready, endpoints và /metrics từ port-forward; xem lỗi scrape trên Targets. Nếu không có số API, sinh traffic:
```powershell
pwsh -File ops/Traffic.ps1 -Mode normal -Seconds 90
```
Có thể dùng powershell.exe nếu không có pwsh. Khi re-build cùng tag cần kind load lại và rollout restart 3 Deployment; kiểm tra image cũ không bị giữ trong Pod.

**Word:** Sơ đồ gateway -> catalog/orders, mô tả 3 lớp labels/port/target, ảnh C3-01..05.

