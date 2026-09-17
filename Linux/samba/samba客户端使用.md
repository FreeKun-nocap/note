## 1. linux
### 1.1 客户端连接工具
#### 1.1.1 安装
    yum install -y samba-client
#### 1.1.2 查询
    smbclient -L ${ip} -U ${username}
#### 1.1.3 连接
    smbclient //${ip}/${path} -U ${username}

### 1.2 mount 方式
    mount -t cifs //${ip}/${path} /${mount_point} -o username=${username},password=${password}
