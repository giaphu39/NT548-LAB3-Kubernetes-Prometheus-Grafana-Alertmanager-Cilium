# 0. Chuẩn bị và tạo cluster local (Windows PowerShell)

## 0.1. Môi trường

Bật Docker Desktop, chọn Linux containers (WSL2 backend nếu có). **Không cần bật Kubernetes tích hợp của Docker Desktop**; Kind chạy Kubernetes trong Docker và cho phép bỏ CNI mặc định để dùng Cilium. Không sửa context/cluster của LAB2 ngoài việc chọn context lab3. Không cần AWS.

Khuyến nghị máy còn khoảng 8 GB RAM khả dụng (Docker cấp khoảng 6–8 GB nếu có thể), 4 CPU, 12 GB đĩa trống. Mức này chỉ là ước tính; tải image cần Internet. Slack/Email cần Internet và tài khoản được phép gửi.

```powershell
cd "D:\01_Study\01_UIT\HK5\NT548\LAB_TH\LAB3"
docker version
docker info --format '{{.OSType}}'
kubectl version --client
kind version
helm version
```

Phải thấy Docker Server và linux. Nếu Docker báo permission denied, mở terminal của chính bạn sau khi Docker Desktop chạy; không sửa quyền hệ thống bừa bãi. Nếu Docker Desktop Kubernetes đang chạy vẫn có thể giữ, nhưng nên tắt nếu thiếu RAM. Không xóa cluster cũ.

## 0.2. Công cụ và phiên bản

- Kind v0.27.0: https://kind.sigs.k8s.io/docs/user/quick-start/#installation
- Helm 3: https://helm.sh/docs/intro/install/
- Kubectl v1.32.x: https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/
- Kubernetes node v1.32.2, Cilium 1.17.5, cert-manager v1.17.2, stack 69.8.2 (infra/versions.yaml).

Kiểm tra kubectl client lệch không quá một minor so với server 1.32. Nếu Docker Desktop đang cung cấp client mới hơn (máy hiện thấy 1.36.1), tải kubectl riêng vào thư mục .tools (được gitignore), ưu tiên trong PATH **chỉ terminal này**:

```powershell
New-Item -ItemType Directory -Force .tools | Out-Null
Invoke-WebRequest -Uri "https://dl.k8s.io/release/v1.32.2/bin/windows/amd64/kubectl.exe" -OutFile ".tools/kubectl.exe"
Invoke-WebRequest -Uri "https://dl.k8s.io/release/v1.32.2/bin/windows/amd64/kubectl.exe.sha256" -OutFile ".tools/kubectl.exe.sha256"
$expected = (Get-Content .tools/kubectl.exe.sha256 -Raw).Trim()
if ((Get-FileHash .tools/kubectl.exe -Algorithm SHA256).Hash -ne $expected) { throw "Checksum mismatch" }
$env:PATH = "$(Resolve-Path .tools);$env:PATH"
kubectl version --client
```

Nếu thiếu Kind/Helm, cài từ trang chính thức, thêm vào PATH theo hướng dẫn của mỗi công cụ. Ví dụ tải Kind theo release v0.27.0, Helm dùng 3.x. Nếu dùng winget, xác định package bằng winget search trước. Ưu tiên bản đúng kiến trúc máy. Tất cả các terminal mới cần ưu tiên .tools nếu sử dụng kubectl riêng.

## 0.3. Dựng cluster và Cilium

Kiểm tra port 8080, 8443, 18080 chưa bị app khác dùng. Kind config chỉ publish 8080/8443 trên loopback, không mở LAN.

```powershell
Get-NetTCPConnection -LocalPort 8080,8443,18080 -ErrorAction SilentlyContinue
kind get clusters
kind create cluster --name lab3 --config infra/kind.yaml
kubectl config use-context kind-lab3
kubectl config current-context
helm repo add cilium https://helm.cilium.io/
helm repo update
helm show values cilium/cilium --version 1.17.5 | Select-String -Pattern 'secureNodePort|insecureNodePort|loadbalancerMode'
helm upgrade --install cilium cilium/cilium -n kube-system --version 1.17.5 -f infra/cilium-values.yaml --wait --timeout 10m
kubectl wait --for=condition=Ready node --all --timeout=300s
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl get nodes -o wide
kubectl -n kube-system get pods
kubectl get ingressclass
kubectl -n kube-system get svc cilium-ingress
```

**Điểm dừng INFRA-01:** local node Ready, Cilium Pod Running, IngressClass cilium, cilium-ingress NodePort (30080/30443). Chụp ảnh không lộ thông tin riêng.

Lý do kubeProxyMode none: Cilium chạy kube-proxy replacement và L7 ingress. Kind API endpoint nội bộ lab3-control-plane:6443. Cilium dùng Kubernetes IPAM. Nếu Kind chờ lâu khi CNI chưa có, không vội xóa cluster; kiểm tra kind get clusters và kubectl get nodes rồi cài Cilium, node NotReady trước CNI là có thể xảy ra.

Nếu Cilium chưa Ready: kiểm tra kubectl -n kube-system describe pod và logs daemonset/cilium, Docker Linux containers, kernel WSL2, image pulls. Nếu helm show values không có NodePort keys chính xác, dừng lại và đối chiếu chart ghim; không tự ý thay thành NGINX vì sai đề.

Tham chiếu:
- https://kind.sigs.k8s.io/docs/user/configuration/
- https://docs.cilium.io/en/stable/installation/kind/
- https://docs.cilium.io/en/stable/network/servicemesh/ingress/
- https://docs.cilium.io/en/stable/helm-reference/

Sau khi xong, [Câu 1](1_MONITORING-STACK.md).

