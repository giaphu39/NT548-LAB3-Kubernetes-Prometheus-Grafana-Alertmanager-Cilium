# Câu 2 (2 điểm) - Cert-manager + Cilium HTTPS

Tiền điều kiện Câu 1 và Cilium IngressClass.

```powershell
kubectl config current-context
helm repo add jetstack https://charts.jetstack.io
helm repo update
helm upgrade --install cert-manager jetstack/cert-manager --version v1.17.2 -n cert-manager --create-namespace --set crds.enabled=true --wait --timeout 5m
kubectl -n cert-manager get pods
kubectl apply -f monitoring/tls/issuer.yaml
kubectl wait --for=condition=Ready clusterissuer/lab3-selfsigned --timeout=120s
kubectl -n monitoring get svc
kubectl apply -f monitoring/tls/ingresses.yaml
kubectl -n monitoring get ingress,certificate
kubectl -n monitoring wait --for=condition=Ready certificate --all --timeout=180s
kubectl -n kube-system get svc cilium-ingress
```

Ingress dùng ingressClassName: cilium, mỗi hostname có TLS Secret riêng. Cert-manager ingress-shim tự sinh Certificate từ annotation. Kiểm tra service name và cổng đúng trước khi apply. Không yêu cầu địa chỉ IP LoadBalancer cloud; shared NodePort trên kind là 30443, Docker map 127.0.0.1:8443.

**C2-01:** Chụp cert-manager, ClusterIssuer Ready.  
**C2-02:** Chụp 3 Ingress CLASS cilium và 3 Certificate READY True.

## Truy cập bằng browser

Mở Notepad bằng quyền administrator, mở file C:\Windows\System32\drivers\etc\hosts (All files), thêm ba dòng duy nhất (không xóa nội dung cũ):
```text
127.0.0.1 prometheus.lab3.test
127.0.0.1 alertmanager.lab3.test
127.0.0.1 grafana.lab3.test
```
Lưu lại. Truy cập:
- https://prometheus.lab3.test:8443
- https://alertmanager.lab3.test:8443
- https://grafana.lab3.test:8443

Self-signed theo đúng đề nên browser báo chưa được tin cậy; chỉ chấp nhận ngoại lệ cho đúng 3 hostname local của mình. Không vô hiệu hóa kiểm tra TLS toàn hệ thống. TLS vẫn mã hóa, nhưng CA không được hệ điều hành tin cậy. Chụp thanh địa chỉ HTTPS cùng UI hiện ra, có thể kèm certificate SAN. Chụp riêng C2-03 Prometheus, C2-04 Alertmanager, C2-05 Grafana.

Có thể kiểm tra không sửa hosts bằng curl.exe (bỏ qua trust chỉ để test local):
```powershell
curl.exe -k --resolve prometheus.lab3.test:8443:127.0.0.1 https://prometheus.lab3.test:8443/-/ready
curl.exe -k --resolve alertmanager.lab3.test:8443:127.0.0.1 https://alertmanager.lab3.test:8443/-/ready
curl.exe -k --resolve grafana.lab3.test:8443:127.0.0.1 https://grafana.lab3.test:8443/api/health
```
Kỳ vọng ready / HTTP 200. Nếu lỗi DNS, kiểm tra hosts; nếu TLS fail kiểm tra cert/secret và SNI; nếu timeout kiểm tra Docker port mapping, Cilium ingress service NodePort, Cilium agent/Envoy và endpoints của backend. Không tuyên bố đạt chỉ vì Ingress tồn tại; phải thấy cả 3 HTTP đáp ứng qua HTTPS. Không thay bằng port-forward backend.

**Word:** Giải thích self-signed, 3 hostname, Cilium CNI/Ingress, mapping local. Ảnh C2-01..05.

Tham khảo https://cert-manager.io/v1.17-docs/installation/helm/ và https://docs.cilium.io/en/stable/network/servicemesh/ingress/.

