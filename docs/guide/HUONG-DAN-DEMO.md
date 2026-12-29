# Kịch bản demo và chụp minh chứng

Mở trước 3 tab HTTPS, terminal ở LAB3, chọn context kind-lab3. Không chụp giá trị token, password, webhook, nội dung Secret. Chụp thật sau khi chạy; thư mục evidence/ (local) dùng tên mã ảnh bên dưới.

## Thứ tự demo 8–12 phút (khi hệ thống đã dựng và một lần chạy thử xong)

| Mã ảnh | Việc thực hiện | Kết quả cần thấy |
|---|---|---|
| INFRA-01 | kubectl get nodes, Cilium pod, ingressclass | node Ready, Cilium Running, class cilium |
| C1-01 | helm list -n monitoring | chart 69.8.2, deployed |
| C1-02 | kubectl -n monitoring get pods,svc | 6 thành phần (kể Operator) sẵn sàng |
| C1-03 | values.yaml, get prometheus,alertmanager | cấu hình và CR |
| C2-01 | cert-manager Pod, ClusterIssuer | Ready |
| C2-02 | Ingress, Certificate | 3 class cilium, 3 cert Ready |
| C2-03..05 | 3 tab HTTPS local | UI đúng và thanh URL |
| C3-01 | get deploy,pod,svc lab3-app | gateway, catalog, orders |
| C3-02 | curl summary và metrics | JSON, HTTP status, histogram |
| C3-03 | ServiceMonitor, Service port name | label release, http |
| C3-04..05 | Prometheus Targets/Graph | gateway UP, query có dữ liệu |
| C4-01..02 | Prometheus rule + kubectl get secret/config | 3 rule, Secret tồn tại |
| C4-03..04 | chạy error 150s trước/đang demo | Firing ở Prometheus và Alertmanager |
| C4-05..06 | Slack và Email | alert thật của lần chạy |
| C4-07 | traffic normal sau lỗi | rule inactive/resolved |
| C5-01 | get configmap label | 2 ConfigMap |
| C5-02..03 | Cluster dashboard, đổi namespace | CPU/RAM/Pod/phase |
| C5-04..05 | App dashboard, panel query | request/error/P95/replica |

## Lời thuyết trình gợi ý

1. (1 phút) Hạ tầng local Kind chạy trên Docker, Cilium làm CNI và Ingress; không dùng AWS.
2. (1 phút) Helm cài monitoring stack, version pin và không chứa credential.
3. (1 phút) Ba giao diện HTTPS với self-signed certificate, chỉ dùng trong local.
4. (2 phút) Gateway gọi hai service qua DNS; ServiceMonitor chọn Service và Prometheus kéo metrics.
5. (3 phút) Cho traffic lỗi (khởi chạy trước để đủ thời gian for), xem Pending/Firing, notification Slack và Email; khôi phục normal.
6. (2 phút) Dashboard namespace và app, đổi bộ lọc, giải thích các panel.

## Checklist trước khi nộp

- [ ] Ghi phiên bản thực tế và commit GitHub.
- [ ] Cả 5 mục có ảnh gắn đúng mã và chú thích.
- [ ] Không có token/password trong Git, ảnh hoặc log công khai.
- [ ] README có hướng dẫn dựng, chạy, test và dọn.
- [ ] Báo cáo Word đúng mẫu đề, điền thời gian và phân công thật.
- [ ] Ghi rõ mục chưa thành công, không tự đánh dấu đạt.

