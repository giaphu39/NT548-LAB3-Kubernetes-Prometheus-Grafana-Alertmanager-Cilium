# NT548 - Lab 3: Kubernetes Monitoring

Bài thực hành 03 - Prometheus, Grafana, Alertmanager và Cilium. Triển khai **local trên Docker Desktop + Kind**, không AWS. Đây là mã nguồn và kịch bản thực hành, chưa phải báo cáo kết quả demo thật.

## Bắt đầu

1. Đọc [cài công cụ và tạo cluster](docs/guide/0_HUONG-DAN-CAI-CONG-CU.md).
2. Thực hiện theo [hướng dẫn chạy](docs/guide/HUONG-DAN-CHAY.md).
3. Chụp bằng chứng theo [kịch bản demo](docs/guide/HUONG-DAN-DEMO.md).
4. Điền [khung báo cáo](docs/BAO-CAO-LAB3.md) sau khi chạy thật.
5. Xem [tri thức và đọc hiểu code](docs/knowledge/TONG-QUAN-VA-GIAI-THICH-LAB3.md) nếu cần ôn hoặc trả lời vấn đáp.

## Cấu trúc

| Thư mục | Vai trò |
|---|---|
| infra/ | Kind cluster, Cilium CNI + Ingress, phiên bản cố định |
| app/ | Python API gateway, catalog, orders, metrics, unit test |
| k8s/app/ | Namespace, Deployment và Service cho ứng dụng |
| monitoring/values.yaml | Câu 1 - Helm kube-prometheus-stack |
| monitoring/tls/ | Câu 2 - ClusterIssuer và 3 HTTPS Ingress |
| monitoring/metrics/ | Câu 3 - ServiceMonitor |
| monitoring/alerts/ | Câu 4 - 3 PrometheusRule, mẫu AlertmanagerConfig |
| monitoring/dashboards/ | Câu 5 - 2 JSON dashboard, Kustomize sinh ConfigMap |
| ops/ | Tạo Secret notification, tạo traffic demo |
| docs/ | Hướng dẫn, ảnh minh chứng, kiến thức, khung báo cáo |
| evidence/ | Ảnh người dùng chụp (mặc định không commit) |

## Yêu cầu đề và tiêu chí

Cả 5 câu dùng chung cluster. Cilium là CNI (không phải mặc định của Docker Desktop K8s). Kind tạo cluster tên lab3, context kind-lab3. Ứng dụng demo có 3 Service thật, gateway gọi catalog và orders qua DNS Kubernetes. Không sử dụng AWS. Chart kube-prometheus-stack được ghim 69.8.2; các phiên bản xem infra/versions.yaml. Đây là bộ phiên bản học tập cố định, không phải lựa chọn cho production.

## Kiểm tra nhanh trước khi triển khai

```powershell
python -B -m unittest discover -s app/tests -v
python -B ops/validate.py
kubectl kustomize monitoring/dashboards
```

Xem [kết quả kiểm tra offline](docs/VALIDATION.md).

Chỉ kết luận đạt khi chạy thực tế (Target UP, HTTPS, Firing, Slack + Email, dashboard có dữ liệu). Không commit webhook/SMTP password, secret manifest, ảnh tiết lộ credential. Không dùng app này ngoài cluster local: các endpoint lỗi/độ trễ phục vụ demo.

