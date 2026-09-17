# Ceph 磁盘 I/O 调度器选型与调优指南

## 1. 核心结论

DRBD 文档中推荐使用 `deadline` 替代 `CFQ` 调度器以降低延迟的做法，**对 Ceph 同样完全适用，且 Ceph 对调度器引起的延迟抖动更加敏感**。

在现代 Linux 内核（Linux 5.0+，如 Ubuntu 20.04+、RHEL/CentOS 8+、Debian 11+）和现代 Ceph（BlueStore 引擎）环境下，Linux 块层已升级为多队列架构（`blk-mq`），调度器建议如下：

| 存储介质 | 历史内核调度器 (Linux < 5.0) | 现代内核调度器 (Linux ≥ 5.0, blk-mq) | 核心优化目标 |
| :--- | :--- | :--- | :--- |
| **NVMe / 全闪 SSD** | `noop` / `deadline` | **`none`** | 绕过内核软排队，最大化硬件并发吞吐并降低 CPU 损耗 |
| **SATA / SAS SSD** | `deadline` / `noop` | **`none`** 或 **`mq-deadline`** | 降低队列延迟，避免突发合并抖动 |
| **机械盘 (HDD)** | `deadline` | **`mq-deadline`** | 设定明确的过期时限，避免写饿死读 |
| **全介质严禁** | **`cfq`** | **`bfq`** | 严禁使用此类时间片公平调度器，防止产生毫秒/秒级尾部延迟 |

---

## 2. 生产环境推荐配置

### 2.1 运行时查看与临时修改

* **查看当前块设备生效的调度器**（带中括号的表示当前生效）：
  ```bash
  cat /sys/block/<device>/queue/scheduler
  # 输出示例 (blk-mq 架构下):
  # [mq-deadline] kyber bfq none
  ```

* **临时切换调度器**：
  ```bash
  # NVMe / 高性能 SSD：
  echo none > /sys/block/<device>/queue/scheduler

  # 机械盘 (HDD)：
  echo mq-deadline > /sys/block/<device>/queue/scheduler
  ```

---

## 3. 生产环境持久化方案（udev 规则）

**不建议**在内核启动项（GRUB）中一刀切设置全局 `elevator=`，因为 Ceph 节点往往混用机械盘（OSD 数据盘）与 NVMe/SSD（WAL/DB 盘或系统盘）。

推荐通过编写 **udev 规则** 按介质属性自动分配调度器：

创建文件 `/etc/udev/rules.d/99-ceph-disk-tuning.rules`：

```udev
# 1. 机械硬盘 (HDD: rotational == 1) -> mq-deadline
ACTION=="add|change", KERNEL=="sd[a-z]*", ATTR{queue/rotational}=="1", \
  ATTR{queue/scheduler}="mq-deadline", \
  ATTR{queue/nr_requests}="1024"

# 2. SATA/SAS 固态硬盘 (SSD: rotational == 0) -> none
ACTION=="add|change", KERNEL=="sd[a-z]*", ATTR{queue/rotational}=="0", \
  ATTR{queue/scheduler}="none", \
  ATTR{queue/read_ahead_kb}="0", \
  ATTR{queue/nr_requests}="1024"

# 3. NVMe 高性能固态盘 -> none + 禁用合并 + 关闭预读
ACTION=="add|change", KERNEL=="nvme[0-9]*n[0-9]*", \
  ATTR{queue/scheduler}="none", \
  ATTR{queue/read_ahead_kb}="0", \
  ATTR{queue/nomerges}="2", \
  ATTR{queue/nr_requests}="2048"
```

加载并即时触发生效：
```bash
udevadm control --reload-rules && udevadm trigger
```
