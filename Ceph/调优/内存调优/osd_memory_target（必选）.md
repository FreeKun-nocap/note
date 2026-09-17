默认 4G，高性能用 8G 以上

# Ceph OSD 内存目标（osd_memory_target）配置笔记

## 1. 背景与原理

### 1.1 什么是 osd_memory_target？
- `osd_memory_target` 是 Ceph 中用于控制每个 OSD 进程**内存使用目标**的核心参数（单位：字节）。
- 它是一个**软目标（Soft Limit）**，OSD 会努力将内存消耗控制在该值附近，但在恢复、重均衡等关键操作时，实际消耗可能会超出。
- 该参数主要影响 BlueStore 后端的缓存大小，进而影响读写性能。

### 1.2 为什么需要配置？
- **性能保障**：更大的内存目标意味着更多的元数据（onode）和数据缓存，可减少磁盘 I/O，降低延迟。
- **资源隔离**：合理设置可避免单个 OSD 占用过多内存，挤占同一节点上的其他 OSD、Monitor（Mon）、Manager（Mgr）或虚拟机资源。
- **稳定性保障**：过小的内存目标会导致 OSD 频繁从磁盘读取元数据，性能严重下降；过大的目标则可能引发 OOM Killer。

### 1.3 核心原则
> **`osd_memory_target` 不是越大越好，也不是越小越好，需要在性能与资源之间找到平衡点。**

---

## 2. 推荐配置值

### 2.1 官方建议与社区实践

| 场景 | 建议值 | 说明 |
| :--- | :--- | :--- |
| **最低要求** | ≥ 2GB | 低于此值可能导致严重性能问题。 |
| **典型场景（默认）** | 4GB | Ceph 默认值，适用于大多数通用场景。 |
| **海量小文件 / 大数据集** | 8GB ~ 16GB | 当每个 OSD 承载数据 > 256GB 或处理海量小对象时，建议提高。 |
| **HDD 后端 OSD** | 8GB ~ 16GB | 社区实践表明，对慢速 HDD 后端，更大的缓存能显著提升性能。 |
| **高性能 SSD/NVMe 场景** | 4GB ~ 8GB | 磁盘本身延迟低，内存边际收益递减较快。 |

### 2.2 基于节点总内存的粗略估算

对于你的 **512GB 内存节点**，按以下公式估算：

> **单个 OSD 可用内存 ≈ (节点总内存 × 分配比例 - 系统预留) / OSD 数量**

| 参数 | 说明 | 示例值（512GB 节点，20 个 OSD） |
| :--- | :--- | :--- |
| **节点总内存** | 物理内存总量 | 512 GB |
| **Ceph 分配比例** | 专用存储节点 0.7，超融合 0.2 | 0.7 |
| **系统及其他服务预留** | 操作系统 + Mon/Mgr 等 | ~16 GB |
| **单个 OSD 目标** | 计算结果 | (512×0.7 - 16) / 20 ≈ 16 GB |

> 实际配置需结合监控数据动态调整，上述计算仅作为参考起点。

---

## 3. 配置方法
```
# 查看内存使用情况
ceph tell osd.* heap stats
```

### 3.1 方式一：自动调优
```
ceph config set osd osd_memory_target_autotune true
# 查看当前分配比例设置
ceph config get mgr
mgr/cephadm/autotune_memory_target_ratio
```

### 3.2 方式二：手动设置
```
# 为所有 OSD 设置全局目标 8GB
ceph config set osd osd_memory_target 8G

# 为特定 OSD（如 osd.8）设置 16GB（覆盖全局配置）
ceph config set osd.8 osd_memory_target 16G

# 为某台主机（如 ceph-node-01）上的所有 OSD 统一设置为 12GB
ceph config set osd/host:ceph-node-01 osd_memory_target 12G
```
如果是rook，需要设置 pod 的限额
limits 需要比 requests 高 20%（osd_memory_target_cgroup_limit_ratio），避免被过度回收内存或 OOM
```
osd:
  limits:
    memory: 20Gi
  requests:
    memory: 16Gi
