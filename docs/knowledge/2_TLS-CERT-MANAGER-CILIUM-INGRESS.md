# Câu 2: Kiến trúc TLS, `cert-manager` và Cilium HTTPS Ingress

## 1. Tại sao cần Ingress + TLS?
Mặc định các Service của Prometheus (`9090`), Alertmanager (`9093`) và Grafana (`80`) có kiểu `ClusterIP` — chỉ truy cập được từ bên trong cluster.
- **Ingress** là luật định tuyến tầng ứng dụng (Layer 7 HTTP/HTTPS) dựa trên **hostname** (tên miền) và đường dẫn URL, cho phép dùng **chung 1 cổng duy nhất (`8443`)** để đi vào cả 3 dịch vụ khác nhau nhờ tiêu đề `Host` / `SNI`:
  - `https://prometheus.lab3.test:8443` → `lab3-monitor-prometheus:9090`
  - `https://alertmanager.lab3.test:8443` → `lab3-monitor-alertmanager:9093`
  - `https://grafana.lab3.test:8443` → `lab3-grafana:80`
- **TLS (HTTPS)** mã hóa toàn bộ lưu lượng giữa trình duyệt và Ingress Controller (Cilium Envoy), đảm bảo thông tin đăng nhập Grafana và dữ liệu giám sát không truyền dạng văn bản rõ.

## 2. `cert-manager`, `ClusterIssuer` và Chứng chỉ Self-Signed là gì?
- **Chứng chỉ TLS (SSL Certificate)** gồm cặp khóa công khai/bí mật dùng để thiết lập kết nối HTTPS. Thông thường trên Internet, chứng chỉ do một tổ chức tin cậy (**CA – Certificate Authority** như Let's Encrypt, DigiCert) ký.
- **Self-signed Certificate (Chứng chỉ tự ký):** Trong môi trường lab cục bộ không có tên miền công cộng, ta dùng chứng chỉ tự ký. Đường truyền **vẫn được mã hóa TLS đầy đủ**, chỉ khác là trình duyệt chưa có tên tổ chức tự ký trong danh sách CA tin cậy nên hiện cảnh báo bảo mật (chỉ cần chấp nhận ngoại lệ cho 3 domain local của mình).
- **`cert-manager` (`v1.17.2`):** Bộ điều khiển tự động quản lý vòng đời chứng chỉ trên Kubernetes (gồm 3 pod: `cert-manager`, `cainjector`, `webhook`).
- **`ClusterIssuer` (`lab3-selfsigned` trong `monitoring/tls/issuer.yaml`):** Cấu hình nguồn cấp chứng chỉ dùng chung cho toàn bộ cluster (khác với `Issuer` chỉ dùng trong 1 namespace).

## 3. Luồng tự động cấp chứng chỉ và định tuyến HTTPS
```text
1. Apply monitoring/tls/ingresses.yaml
   (có annotation: cert-manager.io/cluster-issuer: lab3-selfsigned
    và ingressClassName: cilium)
         │
         ▼
2. cert-manager (ingress-shim) tự tạo 3 đối tượng Certificate
   -> Ký chứng chỉ self-signed -> Lưu vào 3 Kubernetes Secret TLS:
      • lab3-prometheus-tls
      • lab3-alertmanager-tls
      • lab3-grafana-tls
         │
         ▼
3. cilium-operator đồng bộ 3 Secret TLS sang namespace cilium-secrets
   -> Cập nhật cấu hình CiliumEnvoyConfig cho cilium-envoy
         │
         ▼
4. Trình duyệt mở https://grafana.lab3.test:8443
   -> Windows đọc C:\Windows\System32\drivers\etc\hosts -> 127.0.0.1:8443
   -> Docker chuyển vào Kind node cổng 30443 (cilium-envoy)
   -> Envoy kiểm tra SNI = grafana.lab3.test -> Giải mã TLS bằng lab3-grafana-tls
   -> Chuyển tiếp HTTP nội bộ vào Pod lab3-grafana:3000
```

## 4. Tại sao phải sửa file `hosts` trên Windows?
Các tên miền `prometheus.lab3.test`, `alertmanager.lab3.test`, `grafana.lab3.test` không tồn tại trên DNS Internet công cộng. Thêm 3 dòng ánh xạ về `127.0.0.1` trong `C:\Windows\System32\drivers\etc\hosts` giúp trình duyệt phân giải tên miền về máy local đồng thời gửi đúng **SNI (Server Name Indication)** trong bắt tay TLS để Cilium Envoy chọn đúng chứng chỉ và backend Service.

## 5. Cách kiểm tra Câu 2 đạt yêu cầu
- `kubectl -n cert-manager get pods` → cả 3 pod `Running`.
- `kubectl get clusterissuer` → `lab3-selfsigned` có `READY=True`.
- `kubectl -n monitoring get ingress,certificate` → 3 Ingress có `CLASS=cilium`, 3 Certificate có `READY=True`.
- `curl.exe -sk` và trình duyệt vào cả 3 URL HTTPS đều trả **HTTP 200** và hiển thị đúng giao diện web.
