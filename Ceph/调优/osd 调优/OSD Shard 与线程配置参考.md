# OSD Shard 与线程配置参考

## 配置项一览

| 配置项 | 类型 | 默认值 | 含义 |
|--------|------|--------|------|
| `osd_op_num_shards` | int | `0` | 通用 shard 数。非零时覆盖 `_hdd` / `_ssd` |
| `osd_op_num_shards_hdd` | int | `1` | HDD 的 shard 数 |
| `osd_op_num_shards_ssd` | int | `8` | SSD 的 shard 数 |
| `osd_op_num_threads_per_shard` | int | `0` | 通用每 shard 线程数。非零时覆盖 `_hdd` / `_ssd` |
| `osd_op_num_threads_per_shard_hdd` | int | `5` | HDD 每 shard 的 worker 线程数 |
| `osd_op_num_threads_per_shard_ssd` | int | `2` | SSD 每 shard 的 worker 线程数 |

## 设计原理

OSD 将 PG 按哈希分布到多个 **shard** 中。每个 shard 拥有：
- 独立的操作队列（mClock / WPq）
- 独立的锁（`shard_lock`）
- 独立的 OSDMap 引用
- 多个 worker 线程从队列中取出 op 执行

### HDD vs SSD 策略对比

| 维度 | HDD (`_hdd`) | SSD (`_ssd`) |
|------|-------------|-------------|
| shard 数 | **1**（少） | **8**（多） |
| 每 shard 线程数 | **5**（多） | **2**（少） |
| 瓶颈 | 磁盘 IO 延迟（~10ms） | CPU 锁竞争 |
| 设计思路 | 单队列 + 多线程，让线程在 IO 等待时互相填补 | 多队列分散锁竞争，SSD 延迟低不需要太多线程 |

### 关键权衡：shard 数 vs mClock 调度精度

- **shard 越多**：锁竞争越少，并发度越高
- **shard 越少**：mClock 全局调度越精确（每个队列看到更多流量）

Ceph 官方 HDD 测试表明，多 shard 下 mClock 调度效果不理想，因此 HDD 默认从 5 改为 1。

## 生效条件

所有配置均标记 `flags: [startup]`，**必须重启 OSD 才能生效**。

覆盖规则：
```
osd_op_num_shards != 0  → 使用该值
否则根据 is_rotational 判断:
  true  → osd_op_num_shards_hdd (1)
  false → osd_op_num_shards_ssd (8)
```
线程数同理。

## 调优建议

| 磁盘类型 | shard 数 | 每 shard 线程数 | 说明 |
|---------|---------|----------------|------|
| HDD (SATA) | 1 (默认) | 5 (默认) | 推荐保持默认 |
| HDD (SAS, 高并发) | 2 | 3-4 | 可尝试小幅增加 shard |
| SATA SSD | 8 (默认) | 2 (默认) | 推荐保持默认 |
| NVMe (中端) | 8-12 | 2-4 | 可适当增加 shard |
| NVMe (旗舰) | 12-16 | 2-4 | 需要实测验证 |
