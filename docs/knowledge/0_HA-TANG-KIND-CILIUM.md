# Hạ tầng Lab 3: Kiến trúc Docker Desktop, Kind và Cilium CNI

## 1. Tại sao dùng Kind thay vì Kubernetes mặc định hay AWS?
- **Kind (Kubernetes IN Docker)** tạo ra các node Kubernetes thực thụ chạy bên trong các container Docker trên máy cá nhân.
- **Ưu điểm cho Lab 3:**
  - Hoàn toàn miễn phí, không cần tài khoản cloud/AWS.
  - Cho phép **tắt CNI mặc định** (`disableDefaultCNI: true`) và **tắt `kube-proxy`** (`kubeProxyMode: "none"`) ngay từ lúc khởi tạo cluster — điều mà Kubernetes tích hợp sẵn của Docker Desktop không hỗ trợ linh hoạt để thay sang **Cilium CNI**.
  - Cô lập hoàn toàn cluster `lab3` (context `kind-lab3`), không ảnh hưởng tới các bài lab khác; xong việc có thể xóa gọn bằng `kind delete cluster --name lab3`.

## 2. Kiến trúc mạng trong `infra/kind.yaml`
```text
Windows Host (127.0.0.1)
  ├── port 8443 ──► Kind container (lab3-control-plane) port 30443 (HTTPS)
  └── port 8088 ──► Kind container (lab3-control-plane) port 30080 (HTTP)
```
- `listenAddress: "127.0.0.1"` chỉ mở cổng trên loopback cục bộ, không phơi dịch vụ ra mạng LAN.
- Trong thực tế triển khai trên Windows, cổng `8080` đã bị tiến trình hệ thống `AgentService` chiếm dụng, nên ánh xạ HTTP phụ được đổi sang `8088` trong khi cổng HTTPS chính `8443` giữ nguyên.

## 3. Cilium CNI & eBPF là gì?
- **CNI (Container Network Interface):** Thành phần cấp phát IP cho Pod và quy định cách các Pod nói chuyện với nhau trong cụm Kubernetes.
- **Cilium** là CNI hiện đại dùng **eBPF** (chương trình chạy trực tiếp trong nhân Linux) thay vì tạo hàng nghìn rule `iptables` chậm chạp.
- Trong `infra/cilium-values.yaml`:
  - `kubeProxyReplacement: true`: Cilium đảm nhận luôn việc cân bằng tải Service (ClusterIP/NodePort) thay cho `kube-proxy`.
  - `ipam.mode: kubernetes`: Sử dụng dải Pod CIDR do Kubernetes cấp cho node (`10.244.0.0/24`).
  - `ingressController.enabled: true` & `loadbalancerMode: shared`: Cilium tự dựng một **Cilium Envoy** dùng chung để làm L7 Ingress Controller (`IngressClass: cilium`).

## 4. Xử lý đặc thù trên Windows WSL2 (kernel 5.15)
Khi chạy Cilium Ingress trên Docker Desktop WSL2, nhân Linux 5.15 mặc định **không bật module `xt_TPROXY`**.
- Ở chế độ mặc định, `cilium-agent` gọi `iptables -t mangle ... -j TPROXY` để chuyển hướng traffic L7 vào Envoy → thất bại (`Extension TPROXY not supported`).
- **Cách khắc phục kiến trúc chuẩn:**
  1. Bật `bpf.tproxy: true` để Cilium dùng eBPF TPROXY thay vì `iptables -j TPROXY`.
  2. Bật `ingressController.hostNetwork.enabled: true` và `sharedListenerPort: 30443` để `cilium-envoy` lắng nghe trực tiếp trên cổng `30443` của node Kind (nối thẳng với `127.0.0.1:8443` trên Windows).
  3. Gắn địa chỉ IP Cilium Ingress (`10.244.0.199/32`) vào interface `lo` trong node Kind (`ip addr add 10.244.0.199/32 dev lo`) để gói tin `SYN, ACK` phản hồi từ Pod backend (Prometheus/Alertmanager/Grafana) được nhân Linux giao lại đúng cho socket của Envoy.

## 5. Cách kiểm tra hạ tầng đạt yêu cầu
- `kubectl get nodes -o wide` → `lab3-control-plane` trạng thái `Ready` (`v1.32.2`).
- `kubectl -n kube-system get pods` → `cilium`, `cilium-operator`, `cilium-envoy`, `coredns` đều `Running` (`1/1`).
- `kubectl get ingressclass` → có `cilium` (`cilium.io/ingress-controller`).
