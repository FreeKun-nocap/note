#### 一、已验证环境
1. centos 7.9 - x86/arm 同架构互连，跨架构失败
2. ubuntu 20.03 连接 centos 7.9 服务器成功

#### 二、安装软件包
注意关闭防火墙、selinux
```
wget -O /etc/yum.repos.d/beegfs_rhel7.repo https://www.beegfs.io/release/beegfs_7.2.9/dists/beegfs-rhel7.repo
yum makecache
yum install -y beegfs-client beegfs-helperd beegfs-utils
# 仅 centos 7.9 需要
yum install -y kernel-devel-$(uname -r)
```
```
wget -q https://www.beegfs.io/release/beegfs_7.4.3/gpg/GPG-KEY-beegfs -O- | apt-key add -
wget -O /etc/apt/sources.list.d/beegfs.list https://www.beegfs.io/release/beegfs_7.4.3/dists/beegfs-focal.list
apt-get update
apt install -y beegfs-client beegfs-helperd beegfs-utils
```

#### 三、连接
```
# 拷贝 /etc/beegfs/connauthfile
/opt/beegfs/sbin/beegfs-setup-client -m ${ip}
# 编辑 /etc/beegfs/beegfs-helperd.conf 和 /etc/beegfs/beegfs-client.conf 的
connAuthFile=/etc/beegfs/connauthfile
systemctl start beegfs-helperd
systemctl start beegfs-client
```
