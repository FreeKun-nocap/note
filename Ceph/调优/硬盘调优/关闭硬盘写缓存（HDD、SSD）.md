### 易失性 HDD 缓存

#### 背景与风险
- **容量**：现代硬盘通常配备高达 256 MB 的缓存。
- **特性**：该缓存是**易失性**的，缺乏断电保护。
- **风险**：若突然断电，尚未写入磁盘的数据将面临损坏风险。
- **内核行为**：启用易失性写缓存时，Linux 内核会将每次写入同步刷新到介质，以防止数据丢失。但这会显著降低 OSD 性能，尤其是平均写入延迟和尾部延迟。

#### 优化策略
- **核心手段**：**禁用**硬盘自身的易失性写缓存以提升性能。

---

### 操作命令

#### 在线测试与修改

| 操作 | 硬盘类型 | 命令 |
| :--- | :--- | :--- |
| **禁用缓存** | SATA | `hdparm -W 0 /dev/sdXX` |
| | SAS | `sdparm --clear=WCE /dev/sdXX` |

---

### 持久化配置（重启不失效）

由于重启后是否保留设置取决于硬盘固件，需通过 udev 规则确保可靠禁用。

**示例：为制造商 `SPINNERSRUS` 的所有 SAS 盘创建 udev 规则**

```bash
cat <<EOF >/etc/udev/rules.d/90-wce.rules SUBSYSTEM=="block", ENV{SCSI\_VENDOR}=="SPINNERSRUS", ACTION=="add|change", RUN+="/usr/bin/sdparm --clear=WCE /dev/%k" EOF
```

**立即应用更改：**
```bash
udevadm control --reload
```