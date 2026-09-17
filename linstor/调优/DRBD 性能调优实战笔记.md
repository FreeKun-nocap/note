# DRBD 性能调优实战笔记

官方原文参考：https://linbit.com/drbd-user-guide/drbd-guide-9_0-en/#p-performance

---

### 次节点写入并发控制：max-buffers 与 max-epoch-size

max-buffers：次节点写入本地磁盘时允许分配的最大缓冲区数量（以 4KB 页为单位），即待落盘数据的暂存池容量。默认值 2048。

max-epoch-size：两次写屏障（Write Barrier）之间允许并发下发给底层存储的最大写请求数。该值越大，底层存储合并 I/O（I/O Merging）的效率越高。默认值 2048。

**核心约束**

必须满足 `max-buffers >= max-epoch-size`，否则会因为缓冲区不足导致 I/O 阻塞。

**调优建议**

对小文件延迟的影响：几乎没有负面影响。`max-epoch-size` 是并发上限截断点，不是定时攒批机制；单次小写或带 `fsync()` 的操作会立即下发，不会傻等攒满。

- 普通机械盘或无缓存阵列：保持默认值 `2048`，避免并发过大冲垮底层存储队列导致排队抖动。
- 带电池/电容保护（BBU）的高性能硬件 RAID 卡或 NVMe/SSD：建议调大到 `8000` 左右。

**配置示例**
```drbd
resource <resource> {
  net {
    max-buffers    8000;
    max-epoch-size 8000;
  }
}
```

---

### TCP 发送缓冲区：sndbuf-size 与系统网络参数

sndbuf-size：DRBD 发送网络流量的 TCP 缓冲区大小。默认值 0（开启内核 TCP 自动调优 Auto-tuning）。

**调优建议**

- 现代 Linux 系统建议保持默认值 `0`。内核会根据网络时延带宽积（BDP）动态伸缩，内存利用率更高。
- 内核版本较老、或万兆低延时直连链路需要规避 TCP 慢启动爬坡时，可手动指定为 `2M` ~ `4M`。
- **缓冲膨胀风险**：切勿盲目调大（如超过 16MB）。大流量并发写入时，过大的缓冲区会被大包占满，导致关键的小文件写或事务提交包在队尾长时间排队，使小文件延迟急剧飙升。

**配置示例**
```drbd
resource <resource> {
  net {
    sndbuf-size 2M;
  }
}
```

**操作系统底层参数联动 (sysctl)**

DRBD 缓冲区上限受操作系统 `net.ipv4.tcp_wmem` / `tcp_rmem` 的最大值（max）硬性拦截，需配合调整：

```ini
# 文档示例（min 128KB, default 1MB, max 16MB）
net.ipv4.tcp_rmem = 131072 1048576 16777216
net.ipv4.tcp_wmem = 131072 1048576 16777216

# IBM Ceph 调优指南推荐参考（min 4KB, default 64~85KB, max 32MB，兼顾连接密度与万兆突发）
net.ipv4.tcp_rmem = 4096 87380 33554432
net.ipv4.tcp_wmem = 4096 65536 33554432
```

> **高危警告**：严禁随意修改 `net.ipv4.tcp_mem`。该参数控制全系统所有 TCP 连接的总内存，单位是**内存页（4KB）**而非字节，配错极易导致网络瘫痪或系统 OOM。

---

### 活动日志区大小：al-extents

Activity Log (AL)：DRBD 在元数据区维护的一块环形登记表，用来追踪“当前正在被写入的数据块（Extents）”。每个 extent 大小为 4MB。

al-extents：允许同时处于激活状态的 extent 槽位数量上限。默认值较小（旧版仅 1237）。

**调优建议**

针对高频、分散、随机小写入（如 OLTP 数据库）：
- 若槽位太小，已激活的 extent 很快被挤满，导致频繁暂停业务去剔除旧 extent 并写入元数据，严重拖慢写吞吐并拉大延迟。
- 调大 `al-extents` 可以让更多 4MB 区域同时保持激活状态，消除频繁更新元数据的瓶颈。
- **推荐值**：官方推荐设置为素数（如 `6007`、`3833` 等），利于内部哈希槽均匀分布。
- **代价权衡**：调大后，主节点若异常断电崩溃，重启后的**崩溃恢复重同步时间会相应变长**。

**配置示例**
```drbd
resource <resource> {
  disk {
    al-extents 6007;
  }
}
```

---

### 禁用写屏障与磁盘刷新：disk-barrier 与 disk-flushes

disk-barrier 与 disk-flushes：DRBD 默认向底层存储下发的屏障与刷新指令，强迫磁盘控制器将易失性缓存中的数据彻底落入物理介质以保证一致性。

**调优建议**

频繁强行刷盘会清空控制器缓存，破坏 I/O 合并与电梯调度，显著拉低写入吞吐量。将其禁用可大幅提升吞吐。

**适用前提（极其严苛）**

**仅允许**在配备有**带电池/电容掉电保护的非易失性控制器缓存（BBU / NVRAM / CacheVault）**的硬件 RAID 卡上关闭。硬件本身有后备电源保证掉电不丢数据，因此无需软件层面强制刷盘。

**高危禁忌**：底层为普通磁盘、无 BBU 的软 RAID 或普通消费级 SSD 时**严禁关闭**，否则意外断电会导致数据损坏或静默丢失。

**配置示例**
```drbd
resource <resource> {
  disk {
    disk-barrier no;
    disk-flushes no;
  }
}
```

---

### 多副本读性能负载均衡：read-balancing

read-balancing：默认情况下读请求仅由主节点（Primary）本地磁盘承载。开启后，主节点可将读 I/O 分发到次节点（Secondary），实现跨节点读负载均衡。

**调优建议**

- **适用场景**：读多写少型业务（Read-mostly workloads），如大型只读检索库、分析库。
- **实测效果**：官方使用高速闪存卡测试，单节点读极限 100k IOPS，开启后跃升至 180k IOPS（提升 +80%）。
- **扩展方式**：可通过增加次节点副本数量，近乎线性地放大集群总读吞吐能力。

**配置示例**
```drbd
resource <resource> {
  options {
    read-balancing round-robin;  # 常用策略：round-robin, least-pending, prefer-local
  }
}
```

---

### 调整网络 MTU（开启巨型帧 Jumbo Frames）

MTU：以太网默认每个数据包载荷上限为 1500 字节。巨型帧通常将其调整至 9000 字节。

**调优建议**

- 传输等量数据所需的数据包数量减少约 80%，显著降低内核网络中断频率与 CPU 开销，缩减网络传输时延。
- **关键前置要求**：DRBD 复制链路经过的**所有网卡、交换机端口、VLAN 等设备必须全部统一开启 MTU 9000**。任何一处未开启都会导致丢包或严重分片，反而使延迟暴增。

**配置命令**
```bash
# 临时生效（两者选一即可）
ip link set <interface> mtu 9000
# 或
ifconfig <interface> mtu 9000
```
> 永久生效需写入对应 Linux 发行版的网络配置文件（如 NetworkManager、netplan 等）。

---

### 启用 deadline I/O 调度器及其参数调优

I/O 调度器：生产环境搭配开启回写（Write-back）的高性能硬件 RAID 卡或高速 SSD 时，推荐使用轻量且注重截止时间的 `deadline` 调度器（现代内核对应 `mq-deadline`），替代排队开销大且增加延迟的 `cfq`。

**调优建议**

在 `/sys/block/<device>/queue/iosched/` 中对底层支撑盘（backing device）进行精细调优：
- **禁用前向合并（front_merges = 0）**：减少内核在红黑树中向前查找合并的 CPU 检查开销，加速 I/O 下发。
- **缩短读截止时间（read_expire = 150）**：由默认 500ms 缩短至 150ms，优先保证读低延迟，防止读请求被大量并发写饿死。
- **缩短写截止时间（write_expire = 1500）**：由默认 3000ms 缩短至 1500ms，加快写超时下发，降低写队列滞留时间。

**配置命令**
```bash
# 1. 切换底层物理盘调度器为 deadline
echo deadline > /sys/block/<device>/queue/scheduler

# 2. 禁用前向合并
echo 0 > /sys/block/<device>/queue/iosched/front_merges

# 3. 缩短读/写过期截止时间
echo 150 > /sys/block/<device>/queue/iosched/read_expire
echo 1500 > /sys/block/<device>/queue/iosched/write_expire
```

**持久化方式**
- **单盘持久化**：通过 `/etc/sysfs.conf`（安装 sysfsutils）或 udev 规则写入对应参数。
- **全局生效**：编辑 `/etc/default/grub`，在内核引导参数中加入 `elevator=deadline`，执行 `update-grub` 后重启生效。
