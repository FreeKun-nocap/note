## 环境准备
推荐先配置 /etc/hosts 和免密登录
默认已经获取 k8s-1_36_2.tar.gz 并解压到 /root 目录下，并进入 k8s 目录
建议：使用 tmux ，每台机均解压到 /root 目录下，并进入 k8s 目录

## 通用配置（所有节点）

### 1.1 禁用 Swap

```bash
# 永久禁用（注释掉 swap 行）
sed -i '/swap/s/^/#/' /etc/fstab
# 生效 /etc/fstab
mount -a
```

### 1.2 配置内核参数 & 加载模块

```bash
# 加载 overlay 和 br_netfilter 内核模块
cat <<EOF | tee /etc/modules-load.d/k8s.conf
overlay
br_netfilter
EOF

modprobe overlay
modprobe br_netfilter

# 设置 sysctl 参数
cat <<EOF | tee /etc/sysctl.d/k8s.conf
net.bridge.bridge-nf-call-iptables  = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward                 = 1
EOF

sysctl --system
```

### 1.3 安装容器运行时 (containerd)

```bash
tar Cxzvf /usr/local containerd-2.3.2-linux-amd64.tar.gz

cp containerd.service /usr/lib/systemd/system/

mkdir -p /etc/containerd
containerd config default | tee /etc/containerd/config.toml

# 启用 SystemdCgroup 驱动
sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml

systemctl daemon-reload
systemctl enable --now containerd
systemctl restart containerd

install -m 755 runc.amd64 /usr/local/sbin/runc

mkdir -p /opt/cni/bin
tar Cxzvf /opt/cni/bin cni-plugins-linux-amd64-v1.9.1.tgz

```

### 1.4 安装 kubeadm / kubelet / kubectl
```bash
# 添加 Kubernetes APT 仓库
apt-get update
apt-get install -y apt-transport-https ca-certificates curl gpg

# 下载 Kubernetes 签名密钥（国内用户可替换为阿里云镜像）
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.36/deb/Release.key | gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg

# 添加仓库
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.36/deb/ /" | tee /etc/apt/sources.list.d/kubernetes.list

# 安装指定版本
apt-get update
apt-get install -y kubelet=1.36.2-* kubeadm=1.36.2-* kubectl=1.36.2-*

# 锁定版本（防止误升级）
apt-mark hold kubelet kubeadm kubectl

# 启用 kubelet
systemctl enable --now kubelet
```

### 1.5 安装 nerdctl
```
tar Cxzvvf /usr/local/bin nerdctl-2.3.3-linux-amd64.tar.gz
```

### 1.6 导入镜像
```
for image in image/*.tar; do nerdctl -n k8s.io load -i "$image"; done
```

## Master 节点初始化

> 以下操作 **仅在 master 节点**上执行。

### 2.1 拷贝 check_apiserver.sh
```
mkdir -p /etc/keepalived/
cp vip/check_apiserver.sh /etc/keepalived/
```

### 2.2 编辑 /etc/keepalived/keepalived.conf
修改 ${VIP_IP} 为实际的 VIP 地址，${eno_dev} 为网口名，以下两种方式选其一
注意： virtual_router_id 不要和网段中，其他 keepalived 配置中的 virtual_router_id 保持一致
1. 使用压缩包中的 keepalived.conf.master 文件
```
cp vip/keepalived.conf.master /etc/keepalived/keepalived.conf
```
2. 直接复制以下内容
```
! /etc/keepalived/keepalived.conf
! Configuration File for keepalived
global_defs {
    router_id LVS_DEVEL
}
vrrp_script check_apiserver {
  script "/etc/keepalived/check_apiserver.sh"
  interval 3
  weight -2
  fall 10
  rise 2
}

vrrp_instance VI_1 {
    state MASTER
    interface ${eno_dev}
    virtual_router_id 200
    priority 101
    authentication {
        auth_type PASS
        auth_pass wuzhou@123
    }
    virtual_ipaddress {
        ${VIP_IP}
    }
    track_script {
        check_apiserver
    }
}
```

### 2.3 编辑 haproxy.cfg
```
mkdir -p /etc/haproxy/
```
修改 `server ${HOST1_ID} ${HOST1_ADDRESS}:6443 check verify none` 为 k8s apiserver 配置项，以下两种方式选其一
1. 使用压缩包中的 haproxy.cfg 文件
```
cp vip/haproxy.cfg /etc/haproxy/haproxy.cfg
```
2. 直接复制以下内容
```
# /etc/haproxy/haproxy.cfg
#---------------------------------------------------------------------
# Global settings
#---------------------------------------------------------------------
global
    log stdout format raw local0
    daemon

#---------------------------------------------------------------------
# common defaults that all the 'listen' and 'backend' sections will
# use if not designated in their block
#---------------------------------------------------------------------
defaults
    mode                    http
    log                     global
    option                  httplog
    option                  dontlognull
    option http-server-close
    option forwardfor       except 127.0.0.0/8
    option                  redispatch
    retries                 1
    timeout http-request    10s
    timeout queue           20s
    timeout connect         5s
    timeout client          35s
    timeout server          35s
    timeout http-keep-alive 10s
    timeout check           10s

#---------------------------------------------------------------------
# apiserver frontend which proxys to the control plane nodes
#---------------------------------------------------------------------
frontend apiserver
    bind *:6443
    mode tcp
    option tcplog
    default_backend apiserverbackend

#---------------------------------------------------------------------
# round robin balancing for apiserver
#---------------------------------------------------------------------
backend apiserverbackend
    option httpchk

    http-check connect ssl
    http-check send meth GET uri /healthz
    http-check expect status 200

    mode tcp
    balance     roundrobin
    
    server ${HOST1_ID} ${HOST1_ADDRESS}:6443 check verify none
    # [...]
```

### 2.4 keepalived + haproxy 配置
```
cp vip/keepalived.yaml /etc/kubernetes/manifests/
cp vip/haproxy.yaml /etc/kubernetes/manifests/
```

### 2.5 初始化 kubeadm
```
kubeadm init --control-plane-endpoint "${VIP_IP}:6443" --upload-certs --kubernetes-version=v1.36.2 --pod-network-cidr=10.244.0.0/16 --service-cidr=10.96.0.0/12
mkdir -p $HOME/.kube
cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
chown $(id -u):$(id -g) $HOME/.kube/config
```

初始化成功后，记下类似以下内容的 join 命令：

```
kubeadm join <master-ip>:6443 --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash>
```

## Worker 节点初始化

> 以下操作 **仅在 worker 节点**上执行。


### 3.1 拷贝 check_apiserver.sh
```
mkdir -p /etc/keepalived/
cp vip/check_apiserver.sh /etc/keepalived/
```

### 2.2 编辑 /etc/keepalived/keepalived.conf
修改 ${VIP_IP} 为实际的 VIP 地址，${eno_dev} 为网口名，以下两种方式选其一
注意： virtual_router_id 与 master 节点的 virtual_router_id 保持一致
1. 使用压缩包中的 keepalived.conf.backup 文件
```
cp vip/keepalived.conf.backup /etc/keepalived/keepalived.conf
```
2. 直接复制以下内容
```
! /etc/keepalived/keepalived.conf
! Configuration File for keepalived
global_defs {
    router_id LVS_DEVEL
}
vrrp_script check_apiserver {
  script "/etc/keepalived/check_apiserver.sh"
  interval 3
  weight -2
  fall 10
  rise 2
}

vrrp_instance VI_1 {
    state BACKUP
    interface ${eno_dev}
    virtual_router_id 200
    priority 100
    authentication {
        auth_type PASS
        auth_pass wuzhou@123
    }
    virtual_ipaddress {
        ${VIP_IP}
    }
    track_script {
        check_apiserver
    }
}
```

### 2.3 编辑 haproxy.cfg
```
mkdir -p /etc/haproxy/
```
修改 `server ${HOST1_ID} ${HOST1_ADDRESS}:6443 check verify none` 为 k8s apiserver 配置项，以下两种方式选其一
1. 使用压缩包中的 haproxy.cfg 文件
```
cp vip/haproxy.cfg /etc/haproxy/haproxy.cfg
```
2. 直接复制以下内容
```
# /etc/haproxy/haproxy.cfg
#---------------------------------------------------------------------
# Global settings
#---------------------------------------------------------------------
global
    log stdout format raw local0
    daemon

#---------------------------------------------------------------------
# common defaults that all the 'listen' and 'backend' sections will
# use if not designated in their block
#---------------------------------------------------------------------
defaults
    mode                    http
    log                     global
    option                  httplog
    option                  dontlognull
    option http-server-close
    option forwardfor       except 127.0.0.0/8
    option                  redispatch
    retries                 1
    timeout http-request    10s
    timeout queue           20s
    timeout connect         5s
    timeout client          35s
    timeout server          35s
    timeout http-keep-alive 10s
    timeout check           10s

#---------------------------------------------------------------------
# apiserver frontend which proxys to the control plane nodes
#---------------------------------------------------------------------
frontend apiserver
    bind *:6443
    mode tcp
    option tcplog
    default_backend apiserverbackend

#---------------------------------------------------------------------
# round robin balancing for apiserver
#---------------------------------------------------------------------
backend apiserverbackend
    option httpchk

    http-check connect ssl
    http-check send meth GET uri /healthz
    http-check expect status 200

    mode tcp
    balance     roundrobin
    
    server ${HOST1_ID} ${HOST1_ADDRESS}:6443 check verify none
    # [...]
```

### 2.4 keepalived + haproxy 配置
```
cp vip/keepalived.yaml /etc/kubernetes/manifests/
cp vip/haproxy.yaml /etc/kubernetes/manifests/
```

### 2.5 join kubeadm
执行 join 命令
```
kubeadm join <master-ip>:6443 --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash>
```
```
mkdir -p $HOME/.kube
cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
chown $(id -u):$(id -g) $HOME/.kube/config
```

## 安装网络插件 (Flannel)（所有节点）
```
kubectl apply -f kube-flannel.yml
```