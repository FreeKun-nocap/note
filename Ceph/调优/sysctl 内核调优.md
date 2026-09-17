# Ceph 存储操作系统调优指南 (sysctl)

本文档基于 `sysctl` 对 Linux 内核进行调优，旨在提升 Ceph 存储集群的性能与可靠性。请在部署前评估这些设置是否适合你的环境，并通过自动化工具进行管理。

## 1. 创建 sysctl 配置文件

创建文件 `/etc/sysctl.d/90-ibm-storage-ceph.conf`，并写入以下内容：

```
# Memory tuning
vm.min_free_kbytes = 4194304
vm.vfs_cache_pressure = 10
vm.swappiness = 1
vm.zone_reclaim_mode = 0
vm.dirty_ratio = 80
vm.dirty_background_ratio = 3

# I/O performance
fs.aio-max-nr = 50000000

# Network performance
net.ipv4.tcp_timestamps = 0
net.ipv4.tcp_sack = 1
net.ipv4.tcp_dsack = 0
net.ipv4.tcp_fack = 0
net.ipv4.tcp_congestion_control = bbr
net.core.default_qdisc = fq
net.ipv4.tcp_mtu_probing = 1
net.ipv4.tcp_syncookies = 1
net.core.somaxconn = 5000
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.tcp_fin_timeout = 20
net.ipv4.tcp_tw_reuse = 1
net.ipv4.tcp_window_scaling = 1
net.ipv4.tcp_low_latency = 1
net.ipv4.tcp_adv_win_scale = 1
net.ipv4.tcp_slow_start_after_idle = 0

# High-impact memory and backlog tuning
net.core.netdev_max_backlog = 250000
net.ipv4.tcp_max_tw_buckets = 2000000
net.ipv4.tcp_max_syn_backlog = 100000
net.ipv4.udp_mem = 4096 87380 33554432
net.ipv4.tcp_rmem = 4096 87380 33554432
net.ipv4.tcp_wmem = 4096 65536 33554432
net.core.rmem_max = 67108864
net.core.wmem_max = 67108864

# Connection tracking
net.netfilter.nf_conntrack_max = 1048576
net.nf_conntrack_max = 1048576
```

注意：请勿修改 /etc/sysctl.conf 或 /etc/sysctl.d/99-sysctl.conf。请审核现有的 /etc/sysctl.d 文件，以避免被覆盖。

应用这些配置：
```
sysctl -p /etc/sysctl.d/90-ibm-storage-ceph.conf
```

## 2. 扩展 nf_conntrack 连接跟踪表

为了使上述连接跟踪配置生效并优化性能，需要调整哈希表大小。

运行以下命令进行即时调整：
```
echo 131072 > /sys/module/nf_conntrack/parameters/hashsize
```

创建永久配置文件以确保重启后依然生效：
```
echo "options nf_conntrack hashsize=131072" > /etc/modprobe.d/nf_conntrack.conf
```

## 3. 自动化与持久化要求
**生效方式**：虽然 `sysctl -p` 可以即时加载部分配置，但为了确保所有内核参数（尤其是涉及网络协议栈和内存子系统的）完整生效，**强烈建议对所有节点执行滚动重启**。