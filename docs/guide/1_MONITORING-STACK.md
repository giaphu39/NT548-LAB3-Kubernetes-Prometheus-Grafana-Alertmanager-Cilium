# Câu 1 (2 điểm) - Helm kube-prometheus-stack

Tiền điều kiện: đã chạy hướng dẫn 0, context kind-lab3.

```powershell
kubectl config current-context
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm show chart prometheus-community/kube-prometheus-stack --version 69.8.2
helm upgrade --install lab3 prometheus-community/kube-prometheus-stack --version 69.8.2 -n monitoring --create-namespace -f monitoring/values.yaml --wait --timeout 15m
helm list -n monitoring
kubectl -n monitoring get pods,svc
kubectl get crd servicemonitors.monitoring.coreos.com prometheusrules.monitoring.coreos.com alertmanagerconfigs.monitoring.coreos.com
kubectl -n monitoring get prometheus,alertmanager
```

Chart gồm Prometheus Operator, Prometheus, Alertmanager, Grafana, kube-state-metrics và Node Exporter. Vì local cluster dùng Cilium thay kube-proxy, các scrape control-plane khó truy cập/không tồn tại đã được tắt có chủ đích; không ảnh hưởng 5 yêu cầu. Dashboard có sẵn của chart bị tắt để Câu 5 dùng dashboard tự xây.

**C1-01:** Chụp helm list, chart 69.8.2 và STATUS deployed.  
**C1-02:** Chụp get pods,svc: các thành phần Running/Ready.  
**C1-03:** Chụp phần cấu hình values.yaml (không có secret) và kubectl get prometheus,alertmanager.

Nếu Pending/CrashLoop: kubectl -n monitoring get events --sort-by=.lastTimestamp; describe pod lỗi. Chờ image pull. Node Exporter có thể phụ thuộc mount /host trên Docker Desktop; kiểm tra đúng DaemonSet Ready thay vì bỏ exporter. Tránh dùng chart version khác nếu chưa cập nhật manifest và kiểm thử lại.

Đăng nhập Grafana: Secret do chart quản lý; lấy danh sách tên Secret rồi giải mã password **không chụp hoặc ghi vào báo cáo**:

```powershell
kubectl -n monitoring get secret
$encoded = kubectl -n monitoring get secret lab3-grafana -o jsonpath='{.data.admin-password}'
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($encoded))
```

Username mặc định admin. Nếu cần, port-forward tạm:
```powershell
kubectl -n monitoring port-forward svc/lab3-grafana 3000:80
```
http://localhost:3000 chỉ là kiểm tra Câu 1, **không thay thế HTTPS ở Câu 2**.

**Word:** Mô tả vì sao Helm dùng release lab3, namespace monitoring, chart version, các thành phần. Gắn C1-01..03. Chỉ ghi kết quả thực tế.

Tham khảo https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack và https://artifacthub.io/packages/helm/prometheus-community/kube-prometheus-stack.

