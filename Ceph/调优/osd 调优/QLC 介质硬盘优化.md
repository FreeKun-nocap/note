### `bluestore_use_optimal_io_size_for_min_alloc_size = true` （默认值：`false`）

启用该选项后，Ceph BlueStore 会自动检测 QLC 硬盘内部更高效的“最小写入单位”（Indirection Unit, IU），并将其作为 OSD 的 `min_alloc_size`，从而避免大小不匹配带来的性能损耗。

#### 为什么对 QLC 硬盘很重要？

QLC 硬盘为在控制成本的同时实现超大容量，内部管理数据的最小单位（IU）通常远大于传统的 4KB，常见为 16KB 或 64KB。如果 Ceph 仍按 4KB 粒度写入，将无法发挥 QLC 硬盘的最优性能。

#### 关键注意事项

- **生命周期约束**：`min_alloc_size` 在 OSD 创建时即被固化，**后期无法修改**。
- **适用场景**：适合**大文件、视频、备份、归档**等顺序读写为主的场景。
- **小文件场景例外**：若用于存储大量 4KB 小文件，建议保持默认值 `false`。虽然无法完全发挥 QLC 的性能潜力，但能避免 Ceph 将 4KB 写入放大为整个 IU 大小，造成严重的空间放大。

#### 操作步骤

1. **确认场景**：若主要存储大于 QLC 最小 IU 的对象，则推荐开启。
2. **设置选项**：在**创建 OSD 前**，于 Ceph 配置文件中加入：
   ```ini
   bluestore_use_optimal_io_size_for_min_alloc_size = true
   ```
3. **重建 OSD**：若已有 OSD 在旧配置下运行，需销毁并重建这些 OSD 才能使新配置生效。

#### 源码出处
```
  // ========== 步骤 6: 确定最小分配单元 (min_alloc_size) ==========
  // BlueStore 以 min_alloc_size 为单位分配磁盘空间，值必须为 2 的幂
  dout(5) << __func__ << " optimal_io_size 0x" << std::hex << optimal_io_size
	  << " block_size: 0x" << block_size << std::dec << dendl;
  // bluestore_use_optimal_io_size_for_min_alloc_size 默认 false，即不使用最优 IO 大小
  // optimal_io_size 就是 cat /sys/block/sdb/queue/optimal_io_size 的结果
  //   这个值是 磁盘固件/驱动上报给内核 的（厂家在 NVMe namespace 或 SCSI VPD 里定义）
  //   普通 SSD/HDD 这个值通常是 0，QLC 等新型介质才会报非零值。
  if ((cct->_conf->bluestore_use_optimal_io_size_for_min_alloc_size) && (optimal_io_size != 0)) {
    // 策略1: 使用设备最优 IO 大小
    dout(5) << __func__ << " optimal_io_size 0x" << std::hex << optimal_io_size
		<< " for min_alloc_size 0x" << min_alloc_size << std::dec << dendl;
    min_alloc_size = optimal_io_size;
  }
  else if (cct->_conf->bluestore_min_alloc_size) {
    // 策略2: 使用显式配置值
    min_alloc_size = cct->_conf->bluestore_min_alloc_size;
  } else {
    // 策略3: 根据磁盘类型自动选择（HDD vs SSD）
    ceph_assert(bdev);
    if (_use_rotational_settings()) {
      min_alloc_size = cct->_conf->bluestore_min_alloc_size_hdd;  // HDD: 64KB
    } else {
      min_alloc_size = cct->_conf->bluestore_min_alloc_size_ssd;  // SSD: 16KB
    }
  }
```