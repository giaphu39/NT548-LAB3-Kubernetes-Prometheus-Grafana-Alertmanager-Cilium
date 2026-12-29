# Câu 3: Kiến trúc 3 Microservices, HTTP Metrics và `ServiceMonitor`

## 1. Kiến trúc ứng dụng 3 Microservices (`app/server.py`, `k8s/app/workloads.yaml`)
Ứng dụng được đóng gói thành image `nt548/lab3-app:1.0` và triển khai thành **3 Deployment + 3 Service độc lập** trong namespace `lab3-app`:

```text
Client / Traffic.ps1 (localhost:18080 qua port-forward)
         │
         ▼
  [ Service: gateway (port name: http = 8080) ]
      ├── GET /api/summary ──► gọi HTTP qua K8s DNS:
      │                        ├──► http://catalog:8080/items
      │                        └──► http://orders:8080/orders
      ├── GET /api/slow    ──► cố tình trễ ~400ms (kiểm thử latency P95)
      ├── GET /api/fail    ──► cố tình trả HTTP 503 (kiểm thử cảnh báo)
      └── GET /metrics     ──► xuất metrics định dạng văn bản cho Prometheus
```
- Cùng 1 image nhưng chạy theo biến môi trường `ROLE` (`gateway`, `catalog`, `orders`) thành 3 pod và 3 ClusterIP Service tách biệt hoàn toàn.
- `gateway` gọi `catalog` và `orders` qua **CoreDNS của Kubernetes** (`http://catalog:8080`, `http://orders:8080`).

## 2. Hai loại HTTP Metrics trong `/metrics`
Prometheus đọc số liệu dạng văn bản thuần tại `/metrics`. Ứng dụng xuất 2 loại metric quan trọng nhất cho dịch vụ HTTP:

1. **Counter — `lab3_http_requests_total{route, status}`**
   - Bộ đếm **chỉ tăng** (reset về 0 khi pod restart), ghi lại tổng số request theo đường dẫn (`route`) và mã HTTP (`status="200"`, `status="503"`).
   - Không dùng trực tiếp giá trị tuyệt đối mà dùng hàm `rate(...[1m])` trong PromQL để tính **tốc độ request/giây** và **tỷ lệ lỗi 5xx (%)**.
   - Các endpoint kỹ thuật `/healthz` và `/metrics` không tính vào số request API để tránh làm lệch tỷ lệ lỗi.

2. **Histogram — `lab3_http_request_duration_seconds`**
   - Đo thời gian xử lý mỗi request rồi xếp vào các "ngưỡng xô" (`le="0.005"`, `"0.01"`, `"0.05"`, `"0.1"`, `"0.25"`, `"0.5"`, `"1"`, `"+Inf"`), đồng thời xuất thêm `_sum` và `_count`.
   - Nhờ Histogram, Prometheus có thể tính **phân vị P95 (`histogram_quantile(0.95, ...)`)** — tức 95% số request có độ trễ nhỏ hơn giá trị này. Độ trễ P95 phản ánh trải nghiệm người dùng tốt hơn nhiều so với giá trị trung bình (average).

## 3. Cơ chế Pull (Scrape) và 3 mắt xích của `ServiceMonitor`
Prometheus hoạt động theo mô hình **Pull**: chủ động định kỳ gọi `GET /metrics` tới từng Pod (mỗi 15 giây). Để Prometheus tự động phát hiện địa chỉ IP Pod của `gateway` (vốn hay thay đổi khi restart), ta dùng **`ServiceMonitor`** (`monitoring/metrics/servicemonitor.yaml`).

**Ba mắt xích bắt buộc phải khớp nhau thì Target mới lên `UP`:**
1. **Prometheus → ServiceMonitor:** Trong `values.yaml`, Prometheus có `serviceMonitorSelector.matchLabels.release: lab3` → `ServiceMonitor` `lab3-gateway` phải có nhãn **`release: lab3`**.
2. **ServiceMonitor → Service:** `ServiceMonitor` khai báo `namespaceSelector.matchNames: [lab3-app]` và `selector.matchLabels.app: gateway` → Service `gateway` trong namespace `lab3-app` phải có nhãn **`app: gateway`**.
3. **ServiceMonitor → Named Port:** `ServiceMonitor` khai báo `endpoints[0].port: http`, `path: /metrics` → Service `gateway` phải đặt tên cổng **`name: http`** (không dùng số port `8080` trong `ServiceMonitor`).

## 4. Cách kiểm tra Câu 3 đạt yêu cầu
- `kubectl -n lab3-app get deploy,pod,svc,ep` → 3 Deployment/Pod/Service đều `1/1 Running` và có Endpoints IP.
- `curl http://localhost:18080/api/summary` trả JSON gồm cả `catalog` và `orders`; `curl http://localhost:18080/metrics` có đủ `lab3_http_requests_total` và `lab3_http_request_duration_seconds_bucket`.
- Prometheus UI → **Status → Targets**: `serviceMonitor/monitoring/lab3-gateway/0` ở trạng thái **`UP (1/1)`**.
- Prometheus UI → **Graph**: truy vấn `lab3_http_requests_total{namespace="lab3-app",service="gateway"}` trả về dữ liệu thật.
