# 参数介绍
## 测试配置参数
### 测试模式相关
--group_reporting：将多个job的统计结果合并报告，而不是分开报告
rw： read、write、randread、randwrite、randrw
--rwmixread=70：在混合读写中，读操作占70%，写操作占30%

### I/O引擎和方式
--direct=1：使用直接I/O，绕过操作系统的页面缓存
--ioengine=libaio：使用Linux原生异步I/O引擎

### 并发设置
--numjobs=8：创建8个并发的worker线程/进程
--iodepth=128：每个job的I/O队列深度为128（高并发）
--bs=4k：块大小为4KB（模拟数据库或文件系统小文件操作）

### 时间控制
--ramp_time=30：预热时间30秒，不纳入最终统计
--runtime=60：实际测试运行时间60秒
--time_based：即使达到指定的I/O量也继续运行到时间结束

### 输出和标识
--log_avg_msec=1000：每隔1000毫秒（1秒）记录一次平均统计
--name=test：测试名称为"test"
--filename=/dev/sdc：测试目标设备是/dev/sdc（裸设备）

## 示例
ceph BlueStore 使用 O_DIRECT 打开存储设备，并频繁发出 fsync() 指令，以确保数据安全地持久化到介质中。
所以这里的示例都使用 --fsync=1 参数
#### 随机写IOPS
```
fio --direct=1 --fsync=1 --iodepth=128 --rw=randwrite --ioengine=libaio --bs=4k --numjobs=1 --runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 -filename=/dev/your_device --name=Rand_Write_Testing
```
#### 随机读IOPS
```
fio --direct=1 --fsync=1 --iodepth=128 --rw=randread --ioengine=libaio -bs=4k -numjobs=1 -runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 --filename=/dev/your_device --name=Rand_Read_Testing
```
#### 顺序写BW
```
fio --direct=1 --fsync=1 --iodepth=128 --rw=write --ioengine=libaio --bs=1M --numjobs=1 --runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 --filename=/dev/your_device --name=Write_BW_Testing
```
#### 顺序读BW
```
fio -direct=1 --fsync=1 --iodepth=128 --rw=read --ioengine=libaio --bs=1M --numjobs=1 -runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 --filename=/dev/your_device --name=Read_BW_Testing
```
#### 随机写时延
```
fio --direct=1 --fsync=1 --iodepth=1 --rw=randwrite --ioengine=libaio --bs=4k --numjobs=1 --runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 --filename=/dev/your_device --name=Rand_Write_Latency_Testing
```
#### 随机读时延
```
fio --direct=1 --fsync=1 --iodepth=1 --rw=randread --ioengine=libaio --bs=4k --numjobs=1 --runtime=60 --ramp_time=30 --group_reporting --time_based --log_avg_msec=1000 --filename=/dev/your_device --name=Rand_Read_Latency_Testing
```

## 为什么只测试这四种
#### 与实际应用场景对应
- 随机读IOPS：代表数据库查询、文件系统元数据访问等场景
- 随机写IOPS：代表数据库事务提交、日志写入、邮件服务器等场景
- 顺序读吞吐量：代表视频流媒体、大文件读取、备份恢复等场景
- 顺序写吞吐量：代表数据备份、视频录制、大文件写入等场景

#### 技术特性的分离测试
- IOPS测试：使用小数据块（通常4K），测试系统的并发处理能力
- 吞吐量测试：使用大数据块（通常1M或更大），测试系统的带宽极限