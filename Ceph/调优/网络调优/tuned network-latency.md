# Tuned `network-latency` 方案详解与验证

## 概述

`network-latency` 是 Linux 性能调优工具 `tuned` 提供的一个预设方案，专为**降低网络延迟**而设计。其核心目标是牺牲一定的吞吐量和功耗，换取最低的网络响应时间。

**适用场景**：在线交易、高频交易、网络游戏、VoIP 等对延迟敏感的应用。

---

## 技术原理

| 优化项 | 具体操作 | 效果 |
| --- | --- | --- |
| 进程调度 | 设为 `performance` 模式 + `latency-performance` | 关键任务更快获得 CPU 时间 |
| 中断聚合 | 通过 `ethtool` 关闭自适应聚合，`rx-usecs` / `tx-usecs` 设为 0 | 网卡收到数据包立即发起中断 |
| 网络软中断 | 从 `ksoftirqd` 卸载到专用内核线程轮询 | 减少上下文切换开销 |
| CPU 休眠 | 向 `/dev/cpu_dma_latency` 写入极小值 | 阻止 CPU 进入 C6 等深度休眠状态 |
| Socket 忙等 | 微调 `net.core.busy_read` / `busy_poll` | 数据未到达时短暂忙等，避免频繁挂起 |

> **注意**：此方案会显著增加 CPU 占用和功耗，仅在实际需要极低延迟时使用。

---

## 操作步骤

### 1. 安装与启用 Tuned
```
apt install -y tuned
systemctl enable --now tuned
```

### 2. 激活 `network-latency` 方案
```
tuned-adm profile network-latency
tuned-adm active
```

预期输出：
```
Current active profile: network-latency
```

---

## 重要提醒

> **建议执行滚动重启**：虽然 `tuned` 可动态应用大部分设置，但某些底层电源管理或 CPU 微码参数可能在内核启动时已被锁定。切换方案后进行一次完整重启，可确保所有优化在一致、干净的底层状态下生效。

## 进一步禁用 C-states
在 Redhat 改善网络延迟的指南中，有如下介绍
1.  显示活跃的配置文件：
```
tuned-adm active
# Current active profile: network-latency
```

2.  为自定义 TuneD 配置文件创建一个目录：
```
mkdir /etc/tuned/network-latency-custom/
```

3.  使用以下内容创建 `/etc/tuned/network-latency-custom/tuned.conf` 文件：
```
[main]
include=network-latency

[cpu]
force_latency=cstate.id:1|2
```
此自定义配置文件从 `network-latency` 配置文件继承所有设置。`force_latency` TuneD 参数指定以微秒(µs)为单位的延迟。如果 C-state 延迟大于指定的值，则 Red Hat Enterprise Linux 中的空闲驱动程序会阻止 CPU 移到更高的 C-state。使用 `force_latency=cstate.id:1|2`，TuneD 首先检查 `/sys/devices/system/cpu/cpu_<number>_/cpuidle/state_<cstate.id>_/` 目录是否存在。在这种情况下，TuneD 从这个目录中的 `latency` 文件中读取延迟值。如果该目录不存在，TuneD 使用 2 微秒作为回退值。

4.  激活 `network-latency-custom` 配置文件：
```
tuned-adm profile network-latency-custom
```
