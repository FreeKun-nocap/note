#### 一、已验证环境
- centos 7.9(k8s) - centos 7.9(ceph14) ==连接成功==
- centos 7.9(k8s) - openeuler 22.03 lts(ceph16) ==连接失败==

#### 二、前置条件
##### 1. 存储端
```
ceph osd pool create kubernetes
ceph auth get-or-create client.kubernetes mon 'profile rbd' osd 'profile rbd pool=kubernetes' mgr 'profile rbd pool=kubernetes'
```
##### 2. k8s 端
由于 pod 亲和性约束，k8s 集群至少三个节点

#### 三、k8s 部署 csi
##### 1. csi-config-map.yaml
clusterID、monitors 的信息，由 `ceph mon dump` 获取
```
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: "ceph-csi-config"
data:
  config.json: |-
    [
      {
        "clusterID": "1695310a-4113-47ec-91ab-b3f9037d9394",
        "monitors": [
          "10.10.10.1:6789",
          "10.10.10.2:6789",
          "10.10.10.3:6789"
        ]
      }
    ]
```
```
kubectl apply -f csi-config-map.yaml
```
##### 2. ceph-config-map.yaml
内容为`cat /etc/ceph/ceph.conf`获取
```
---
apiVersion: v1
kind: ConfigMap
data:
  ceph.conf: |
    [global]
    fsid = 997e2881-9253-4ddf-ad16-317bb55b91a9
    mon_initial_members = node1, node2, node3
    mon_host = 192.168.24.166,192.168.24.167,192.168.24.168
    auth_cluster_required = cephx
    auth_service_required = cephx
    auth_client_required = cephx
    public_network = 192.168.24.0/22
    cluster_network = 10.32.1.0/24

# keyring is a required key and its value should be empty
  keyring: |
metadata:
  name: ceph-config
```
```
kubectl apply -f ceph-config-map.yaml
```
##### 3. csi-kms-config-map.yaml
```
---
apiVersion: v1
kind: ConfigMap
data:
  config.json: |-
    {}
metadata:
  name: ceph-csi-encryption-kms-config
```
```
kubectl apply -f csi-kms-config-map.yaml
```
##### 4. 其他
csi-provisioner-rbac.yaml、csi-nodeplugin-rbac.yaml、csi-rbdplugin-provisioner.yaml、csi-rbdplugin.yaml 均在 github 的 ceph-csi 仓库的 deploy/rbd/kubernetes 目录下
修改以下文件内所以的`registry.k8s.io/sig-storage` 为 `registry.cn-hangzhou.aliyuncs.com/google_containers`
```
csi-rbdplugin-provisioner.yaml:106:          image: registry.k8s.io/sig-storage/csi-provisioner:v4.0.0
csi-rbdplugin-provisioner.yaml:128:          image: registry.k8s.io/sig-storage/csi-snapshotter:v7.0.0
csi-rbdplugin-provisioner.yaml:144:          image: registry.k8s.io/sig-storage/csi-attacher:v4.5.0
csi-rbdplugin-provisioner.yaml:159:          image: registry.k8s.io/sig-storage/csi-resizer:v1.10.0
csi-rbdplugin.yaml:118:          image: registry.k8s.io/sig-storage/csi-node-driver-registrar:v2.10.0
```
执行
```
kubectl apply -f csi-provisioner-rbac.yaml
kubectl apply -f csi-nodeplugin-rbac.yaml
kubectl apply -f csi-rbdplugin-provisioner.yaml
kubectl apply -f csi-rbdplugin.yaml
```

#### 四、最佳实践
以下只展示配置文件
##### 1. csi-rbd-secret.yaml
userID、userKey 的信息，由 `ceph auth get client.kubernetes` 获取
```
---
apiVersion: v1
kind: Secret
metadata:
  name: csi-rbd-secret
  namespace: default
stringData:
  userID: kubernetes
  userKey: AQDmmxxm6Y49JBAALVJpGHGkEXuyY7AIYxJ58A==
```
```
kubectl apply -f csi-rbd-secret.yaml
```
##### 2. csi-rbd-sc.yaml
```
---
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
   name: csi-rbd-sc
provisioner: rbd.csi.ceph.com
parameters:
   clusterID: ${clusterID}
   pool: ${pool_name}
   imageFeatures: layering
   csi.storage.k8s.io/provisioner-secret-name: csi-rbd-secret
   csi.storage.k8s.io/provisioner-secret-namespace: default
   csi.storage.k8s.io/controller-expand-secret-name: csi-rbd-secret
   csi.storage.k8s.io/controller-expand-secret-namespace: default
   csi.storage.k8s.io/node-stage-secret-name: csi-rbd-secret
   csi.storage.k8s.io/node-stage-secret-namespace: default
reclaimPolicy: Delete
allowVolumeExpansion: true
mountOptions:
   - discard
```
##### 3. raw-block-pvc.yaml
```
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: raw-block-pvc
spec:
  accessModes:
    - ReadWriteOnce
  volumeMode: Block
  resources:
    requests:
      storage: 1Gi
  storageClassName: csi-rbd-sc
```
##### 4. raw-block-pod.yaml
```
---
apiVersion: v1
kind: Pod
metadata:
  name: pod-with-raw-block-volume
spec:
  containers:
    - name: centos
      image: quay.io/centos/centos:latest
      command: ["/bin/sleep", "infinity"]
      volumeDevices:
        - name: data
          devicePath: /dev/xvda
  volumes:
    - name: data
      persistentVolumeClaim:
        claimName: raw-block-pvc
```
##### 5. fs-pvc.yaml
```
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: rbd-fs-pvc
spec:
  accessModes:
    - ReadWriteOnce
  volumeMode: Filesystem
  resources:
    requests:
      storage: 1Gi
  storageClassName: csi-rbd-sc
```
##### 6. fs-pod.yaml
```
---
apiVersion: v1
kind: Pod
metadata:
  name: csi-rbd-fs-pod
spec:
  containers:
    - name: web-server
      image: nginx
      volumeMounts:
        - name: mypvc
          mountPath: /var/lib/www/html
  volumes:
    - name: mypvc
      persistentVolumeClaim:
        claimName: rbd-fs-pvc
        readOnly: false
```