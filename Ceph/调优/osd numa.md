# Ceph OSD NUMA

## 1. NUMA 基础知识

NUMA（Non‑Uniform Memory Access）是一种多处理器系统的内存架构设计。在 NUMA 架构中：

- 系统被划分为多个 **节点（Node）**，每个节点包含一组 CPU 核心和本地内存。
- CPU 访问**本地节点**内存的速度远快于访问**远程节点**内存（通常延迟高约 2 倍，带宽低约 30%）。
- 跨节点访问需要通过互联通道（如 Intel UPI、AMD Infinity Fabric）。

绑定 numa 目的是让硬盘、网卡和 osd 绑定在同一个 cpu 节点上（绑定 osd numa 后，默认会使用对应 cpu 节点上的内存）。

### 1.1 为什么只有 nvme 需要 numa
| 因素 | NVMe SSD | SAS SSD（本环境） |
|------|----------|-------------------|
| **连接方式** | 每个盘直连 PCIe | 多盘共享 HBA 卡 + SAS 扩展器 |
| **NUMA 绑定对象** | 每个 NVMe 盘有独立的 PCIe 地址 | 绑定 HBA 卡即可，所有盘共享 |
| **瓶颈位置** | CPU ⇄ 单盘（PCIe 直连） | CPU ⇄ HBA 卡 ⇄ 扩展器 ⇄ 多盘 |
| **I/O 路径** | 短（盘 → PCIe → CPU） | 长（盘 → 扩展器 → HBA → CPU） |
| **NUMA 影响** | 显著（20-50% 性能差异） | 轻微（<5%，甚至测不出） |

NVMe 每秒百万次 IO，每次都需要 CPU 处理中断和 DMA，所以 CPU 和 SSD 之间的物理距离（NUMA 节点）直接影响性能。
HBA 卡绑定 numa 另一个 cpu 节点就浪费了
实际上，ceph 不同硬件架构下，numa 的影响也不同，下面将列举不同情况的影响

## 2. ceph 不同硬件架构下，numa 方案的不同

### 2.1 单张网卡
两种选择：
1. osd numa 绑定到网卡的 cpu 节点上，这样所有网卡和 osd 都会优先用同一个 cpu，造成浪费
2. 绑定到对应硬盘的 cpu 节点上，硬盘均匀分布在不同 cpu 节点的情况下，不会浪费 cpu

### 2.2 两张网卡，单网口，一张业务网，一张集群网
由于一个 osd 需要同时使用两个网卡，两种选择：
1. 两张网卡都插到同一个 cpu 节点的 pcie 上，然后将 osd 绑定到同一个 cpu 节点，这样所有网卡和 osd 都会优先用同一个 cpu，造成浪费
2. 两张网卡，插到不同 cpu 节点的 pcie 上，osd numa 绑定到对应硬盘的 cpu 节点上，硬盘均匀分布在不同 cpu 节点的情况下，不会浪费 cpu

### 2.3 两张网卡，双网口，跨网卡组 bond4
那么不管业务网集群网，任何流量都将会负载均衡到所有网卡上，两种选择：
1. 两张网卡都插到同一个 cpu 节点的 pcie 上，然后将 osd 绑定到同一个 cpu 节点，这样所有网卡和 osd 都会优先用同一个 cpu，造成浪费
2. 两张网卡，插到不同 cpu 节点的 pcie 上，osd numa 绑定到对应硬盘的 cpu 节点上，硬盘均匀分布在不同 cpu 节点的情况下，不会浪费 cpu

### 2.6 总结
上述两种方案，具体哪个性能好，后续测试
ai 说方案二是生产环境的标准做法

ceph源代码自动绑定逻辑如下：
同一台机器可能有多个网卡：
  eth0 → NUMA node 0（插在 CPU0 旁边的 PCIe 槽）
  eth1 → NUMA node 1（插在 CPU1 旁边的 PCIe 槽）
  
存储设备 sdb → NUMA node 0
  
pick_addresses 打分：
  eth0: 子网匹配 + same_numa=1 → 胜出！
  eth1: 子网匹配 + same_numa=0 → 落选
  
结果：OSD 绑定到 eth0
如果两个网卡插在一个 numa node 上，ceph 就会跳过，不自动绑定 numa 了

## 3. 硬盘 numa 查看方式

### 3.1 NVME
```
cat /sys/block/${dev}/device/numa_node
```

### 3.2 hdd 或 ssd （没意义）
```
readlink -f /sys/block/sdk
# /sys/devices/pci0000:17/0000:17:00.0/0000:18:00.0/host0/port-0:0/expander-0:0/port-0:0:10/end_device-0:0:10/target0:0:10/0:0:10:0/block/sdk
cat /sys/bus/pci/devices/0000:18:00.0/numa_node
```

## 4. 配置 osd 对应 numa
```
# 让硬盘 numa node 与 osd 一致
ceph config set osd.2 osd_numa_node 0
```

