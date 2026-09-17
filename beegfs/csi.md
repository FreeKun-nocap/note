#### 一、已验证环境
1. centos 7.9 - x86/arm

#### 二、前置条件
```
yum install -y epel-release
yum install -y kernel-devel-$(uname -r)
yum install -y beegfs-helperd beegfs-utils beegfs-client-dkms
```

#### 三、本地 beegfs 服务
```
scp root@${sysMgmtdHost}:/etc/beegfs/connauthfile /etc/beegfs/
```
编辑 `/etc/beegfs/` 目录下，`beegfs-helperd.conf,beegfs-client.conf`配置文件，修改`connAuthFile=/etc/beegfs/connauthfile`
```
systemctl start beegfs-helperd
```

==以上两个步骤，在 k8s 的所有节点均需要执行==

#### 四、csi 配置文件
```
git clone https://github.com/ThinkParQ/beegfs-csi-driver.git
```
csi 配置文件均在`beegfs-csi-driver-master/deploy/k8s/overlays/default`中
##### 1. csi-beegfs-connauth.yaml
```
- sysMgmtdHost: 192.168.25.68
  connAuth: |+
    EHNeXthQqgTW5NDfyNFFtRHgTA9wU2XuMqxtCs6OvcBxXo1LYa1LWZH3oPNG1Z54QuM22j2F9mSJ
    ECvusrT08zbPn6D4jPFENXaJZTlkrBFM3i9AdDy3ZaXUXQdl5ZZyRmviNxp/TOL9Qpy86pbaCrd+
  encoding: base64
```
使用`base64 /etc/beegfs/connauthfile`获得 connAuth 的值，不需要换行
##### 2. kustomization.yaml
```
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: beegfs-csi # Modify this to deploy to a different namespace.
bases:
  - ../../versions/latest # Modify this to select a specific Kubernetes version.
resources:
  - namespace.yaml
patchesStrategicMerge:
  - patches/node-affinity.yaml
configMapGenerator:
  - name: csi-beegfs-config
    files:
      - csi-beegfs-config.yaml
secretGenerator:
  - name: csi-beegfs-connauth
    files:
      - csi-beegfs-connauth.yaml
images:
#  - name: ghcr.io/thinkparq/beegfs-csi-driver
#    newTag: v1.5.0
#    digest: sha256:9027762e2ae434aa52a071a484b0a7e26018c64d0fb884f7f8cff0af970c4eb8
   - name: registry.k8s.io/sig-storage/csi-provisioner
     newName: registry.cn-hangzhou.aliyuncs.com/google_containers/csi-provisioner
     newTag:
   - name: registry.k8s.io/sig-storage/livenessprobe
     newName: registry.cn-hangzhou.aliyuncs.com/google_containers/livenessprobe
     newTag:
   - name: registry.k8s.io/sig-storage/csi-node-driver-registrar
     newName: registry.cn-hangzhou.aliyuncs.com/google_containers/csi-node-driver-registrar
     newTag:
```

#### 五、启动 csi 服务
```
kubectl apply -k beegfs-csi-driver-master/deploy/k8s/overlays/default
kubectl get pods -n beegfs-csi
```
查看两个 pod 状态为 running
```
NAME                      READY   STATUS    RESTARTS   AGE
csi-beegfs-controller-0   2/2     Running   0          3h13m
csi-beegfs-node-jrlm6     3/3     Running   0          3h13m
```

#### 六、最佳实践
最佳实践的 yaml 模板均在`beegfs-csi-driver-master/examples/k8s/all`中
##### 1. 动态
修改`dyn-sc.yaml`中，sysMgmtdHost 的值
```
kubectl apply -f dyn-sc.yaml
kubectl apply -f dyn-pvc.yaml
```
创建`dyn-pod.yaml`，内容如下：
```
apiVersion: v1
kind: Pod
metadata:
  name: csi-beegfs-dyn-pod
spec:
  volumes:
    - name: csi-beegfs-dyn-volume
      persistentVolumeClaim:
        claimName: csi-beegfs-dyn-pvc
  containers:
    - name: my-container
      image: nginx
      ports:
        - containerPort: 80
          name: "http-server"
      volumeMounts:
        - mountPath: "/usr/share/nginx/html"
          name: csi-beegfs-dyn-volume
```
```
kubectl apply -f dyn-pod.yaml
```
##### 2. 静态
修改`static-pv.yaml"`中，volumeHandle 的值，例：beegfs://192.168.25.68/
```
kubectl apply -f static-pv.yaml
kubectl apply -f static-pvc.yaml
```
创建`static-pod.yaml`，内容如下：
```
apiVersion: v1
kind: Pod
metadata:
  name: csi-beegfs-static-pod
spec:
  volumes:
    - name: csi-beegfs-static-volume
      persistentVolumeClaim:
        claimName: csi-beegfs-static-pvc
  containers:
    - name: my-container
      image: nginx
      ports:
        - containerPort: 80
          name: "http-server"
      volumeMounts:
        - mountPath: "/usr/share/nginx/html"
          name: csi-beegfs-static-volume
```
```
kubectl apply -f static-pod.yaml
```

