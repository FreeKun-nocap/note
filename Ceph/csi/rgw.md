#### 一、已验证环境
- centos 7.9(k8s) - openeuler 22.03 lts(ceph16) ==连接成功==

#### 二、前置条件
```
git clone https://github.com/ctrox/csi-s3.git
```

#### 三、k8s 部署 csi
以下均在 github 的 csi-s3 仓库的 deploy/kubernetes 目录下
##### 1. attacher.yaml
需要按照以下方式修改
```
   ...
   - apiGroups: ["storage.k8s.io"]
     resources: ["volumeattachments"]
     verbs: ["get", "list", "watch", "update", "patch"]
+  - apiGroups: ["storage.k8s.io"]
+    resources: ["volumeattachments/status"]
+    verbs: ["patch"]
+
---
kind: ClusterRoleBinding
apiVersion: rbac.authorization.k8s.io/v1
    ...
        operator: "Exists"
      containers:
        - name: csi-attacher
-         image: quay.io/k8scsi/csi-attacher:v2.2.0
+         image: quay.io/k8scsi/csi-attacher:v3.1.0
          args:
            - "--v=4"
            - "--csi-address=$(ADDRESS)"
```
##### 2. 执行
```
kubectl apply -f provisioner.yaml
kubectl apply -f attacher.yaml
kubectl apply -f csi-s3.yaml
```

#### 四、最佳实践
以下均在 github 的 csi-s3 仓库的 deploy/kubernetes/examples 目录下
##### 1. secret.yaml
```
apiVersion: v1
kind: Secret
metadata:
  namespace: kube-system
  name: csi-s3-secret
  # Namespace depends on the configuration in the storageclass.yaml
  namespace: kube-system
stringData:
  accessKeyID: X77FA3QLAHWAP8XTCGJF
  secretAccessKey: u9LbKMqXJwBcFGSyyyCWGC86FRF7habRbcOvMp1Z
  # For AWS set it to "https://s3.<region>.amazonaws.com"
  endpoint: http://192.168.25.150:7480
  # If not on S3, set it to ""
  region: ""
```
##### 2. storageclass.yaml
```
---
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: csi-s3
provisioner: ch.ctrox.csi.s3-driver
parameters:
  # specify which mounter to use
  # can be set to rclone, s3fs, goofys or s3backer
  mounter: s3fs  # 这里 rclone 无法正常使用
  # to use an existing bucket, specify it here:
  bucket: aaa
  csi.storage.k8s.io/provisioner-secret-name: csi-s3-secret
  csi.storage.k8s.io/provisioner-secret-namespace: kube-system
  csi.storage.k8s.io/controller-publish-secret-name: csi-s3-secret
  csi.storage.k8s.io/controller-publish-secret-namespace: kube-system
  csi.storage.k8s.io/node-stage-secret-name: csi-s3-secret
  csi.storage.k8s.io/node-stage-secret-namespace: kube-system
  csi.storage.k8s.io/node-publish-secret-name: csi-s3-secret
  csi.storage.k8s.io/node-publish-secret-namespace: kube-system
```
或
```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: csi-s3-existing-bucket
provisioner: ch.ctrox.csi.s3-driver
reclaimPolicy: Retain
parameters:
  mounter: rclone
  bucket: some-existing-bucket-name
  usePrefix: "true"
  # 过滤
  prefix: custom-prefix
```
##### 3. 执行
```
kubectl apply -f secret.yaml
kubectl apply -f storageclass.yaml
kubectl apply -f pvc.yaml
kubectl apply -f pod.yaml
```
