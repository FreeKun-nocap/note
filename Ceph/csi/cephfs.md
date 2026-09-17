#### 一、已验证环境
- centos 7.9(k8s) - centos 7.9(ceph14) ==连接成功==
- centos 7.9(k8s) - openeuler 22.03 lts(ceph16) ==连接成功，需要修复一个openEluer的bug，详见（五、）==

#### 二、前置条件
```
git clone https://github.com/ceph/ceph-csi.git
git checkout v3.3.1
```

#### 三、k8s 部署 csi
以下均在 github 的 ceph-csi 仓库的 deploy/cephfs/kubernetes 目录下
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

##### 2.csi-cephfsplugin-provisioner.yaml、csi-cephfsplugin.yaml、csi-nodeplugin-rbac.yaml、csi-provisioner-rbac.yaml
修改以下文件内所以的`registry.k8s.io/sig-storage` 为 `registry.cn-hangzhou.aliyuncs.com/google_containers`
```
csi-cephfsplugin-provisioner.yaml:94:          image: registry.k8s.io/sig-storage/csi-provisioner:v4.0.0
csi-cephfsplugin-provisioner.yaml:113:          image: registry.k8s.io/sig-storage/csi-resizer:v1.10.0
csi-cephfsplugin-provisioner.yaml:130:          image: registry.k8s.io/sig-storage/csi-snapshotter:v7.0.0
csi-cephfsplugin.yaml:108:          image: registry.k8s.io/sig-storage/csi-node-driver-registrar:v2.10.0
```
执行
```
kubectl apply -f csi-cephfsplugin-provisioner.yaml
kubectl apply -f csi-cephfsplugin.yaml
kubectl apply -f csi-nodeplugin-rbac.yaml
kubectl apply -f csi-provisioner-rbac.yaml
```

#### 四、最佳实践
以下均在 github 的 ceph-csi 仓库的 examples/cephfs 目录下
##### 1. secret.yaml
userID、userKey 的信息，由 `ceph auth get client.admin` 获取
```
---
apiVersion: v1
kind: Secret
metadata:
  name: csi-cephfs-secret
stringData:
  userID: admin
  userKey: ${userKey}
  adminID: admin
  adminKey: ${adminKey}
  encryptionPassphrase: test_passphrase

```
```
kubectl apply -f csi-cephfs-secret.yaml
```
##### 2. storageclass.yaml
修改 clusterID 和 fsName
##### 3. pvc.yaml
```
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: csi-cephfs-pvc
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 1Gi
  storageClassName: csi-cephfs-sc
```
##### 4. pod.yaml
```
---
apiVersion: v1
kind: Pod
metadata:
  name: csi-cephfs-demo-pod
spec:
  containers:
    - name: web-server
      image: docker.io/library/nginx:latest
      volumeMounts:
        - name: mypvc
          mountPath: /var/lib/www
  volumes:
    - name: mypvc
      persistentVolumeClaim:
        claimName: csi-cephfs-pvc
        readOnly: false
```

#### 五、修复openeuler仓库ceph的bug
[![](http://192.168.25.8:3100/uploads/images/gallery/2024-05/scaled-1680-/image-1715924270810.png)](http://192.168.25.8:3100/uploads/images/gallery/2024-05/image-1715924270810.png)

```
diff --git a/src/pybind/mgr/volumes/fs/operations/versions/subvolume_v1.py b/src/pybind/mgr/volumes/fs/operations/versions/subvolume _v1.py 
- a/src/pybind/mgr/volumes/fs/operations/versions/subvolume_vl.py
+ b/src/pybind/mgr/volumes/fs/operations/versions/subvolume_v1.py0
class SubvolumeV1(SubvolumeBase, SubvolumeTemplate):
@property
    def state(self):
-       return subvolumestates.from_value(self,metadata_mgr.get_global_option(MetadataManager.GLOBAL META KEY STATE))
+       return super(SubvolumeV1,self).state
```

修改建议
/usr/share/ceph/mgr/volumes/fs/operations/versions/subvolume_vl.py

```
# raise SubvolumeStates.from_value(self.metadata_mgr.get_global_option(MetadataManager.GLOBAL_META_KEY_STATE))
return SubvolumeStates.from_value(self.metadata_mgr.get_global_option(MetadataManager.GLOBAL_META_KEY_STATE))
```
