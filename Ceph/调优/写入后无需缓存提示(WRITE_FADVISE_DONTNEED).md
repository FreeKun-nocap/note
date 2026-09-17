# WRITE_FADVISE_DONTNEED

`WRITE_FADVISE_DONTNEED` 是 Ceph 的 pool 级写入缓存提示（默认：关闭）。启用后，OSD 会为该 pool 的普通对象写入附加 `CEPH_OSD_OP_FLAG_FADVISE_DONTNEED`，提示底层存储：
本次写入的数据短期内预计不会被再次读取，无需积极保留在读缓存中。

它只影响缓存策略，不改变数据正确性、复制语义、落盘确认或恢复流程。

注意：这里主要说的是 OSD/BlueStore 的数据缓存，不是 WAL 或 RocksDB 的 DB。

## 配置方式

启用：

```bash
ceph osd pool set <pool-name> write_fadvise_dontneed true
```

关闭：

```bash
ceph osd pool set <pool-name> write_fadvise_dontneed false
```

查询：

```bash
ceph osd pool get <pool-name> write_fadvise_dontneed
```

## OSD 代码路径

普通 `CEPH_OSD_OP_WRITE` 在 `PrimaryLogPG::do_osd_ops()` 中执行。若 pool 带有
该 flag：

```cpp
if (pool.info.has_flag(pg_pool_t::FLAG_WRITE_FADVISE_DONTNEED))
  op.flags |= CEPH_OSD_OP_FLAG_FADVISE_DONTNEED;
```

随后，这个 flag 会随写动作加入 `PGTransaction`：

```cpp
t->write(soid, op.extent.offset, op.extent.length,
         osd_op.indata, op.flags);
```

写入仍沿正常路径完成：

```text
do_osd_ops()
  -> PGTransaction::write(..., FADVISE_DONTNEED)
  -> finish_ctx()
  -> issue_repop()
  -> PGBackend::submit_transaction()
  -> primary 与 replicas 提交 ObjectStore 事务
```

## 效果

适合写后很少读取的数据，典型包括：

- 顺序导入或批量灌库
- 备份与归档
- 大对象一次性写入
- 恢复、迁移等可能污染热点缓存的后台写入

例如，OSD 缓存中已有热点数据 `A`、`B`、`C`，此时持续写入大量近期不读的归档对象。
启用该 flag 可让底层避免把这些冷写入长期保留在缓存中，从而降低挤出 `A`、`B`、`C`
的概率。

它不保证数据绝不会进入缓存。具体效果取决于 ObjectStore 和操作系统缓存实现；该标志
表达的是访问预期，而不是强制的缓存驱逐命令。

## 不会做什么

启用后，以下行为都不会改变：

```text
数据仍会复制到 acting set 中所需的副本
数据仍会进入 ObjectStore 事务并正常持久化
PG Log 仍会记录本次写入
客户端仍会等待正常的提交条件
数据不会因 DONTNEED 被删除或允许丢失
```

## 使用建议

若 workload 是“写后立即读”或“频繁覆盖后读取”，通常不应启用，因为读缓存可能反而有益。

若需要针对单次或少量操作控制缓存提示，优先让客户端使用对应的 librados operation flag；
若整个 pool 的工作负载稳定地属于冷写入，再考虑设置 pool 级
`write_fadvise_dontneed`。

## 相关源码

- `src/osd/osd_types.h`：`FLAG_WRITE_FADVISE_DONTNEED` 定义，以及 `pg_pool_t::flags`
  的默认值。
- `src/mon/OSDMonitor.cc`：`ceph osd pool set ... write_fadvise_dontneed` 的处理。
- `src/osd/PrimaryLogPG.cc`：`CEPH_OSD_OP_WRITE` 与 `CEPH_OSD_OP_WRITEFULL` 将 pool flag
  转换为 `CEPH_OSD_OP_FLAG_FADVISE_DONTNEED`。
- `src/include/rados.h`：`CEPH_OSD_OP_FLAG_FADVISE_DONTNEED` 的协议定义。
