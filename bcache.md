## 1. bcache缓存策略
Bcache支持三种缓存策略，分别是：writeback、writethrough、writearoud，默认使用writethrough，缓存策略可动态修改。
- 回写策略 (writeback)：所有的数据将先写入缓存盘，然后等待系统将数据回写入后端数据盘中。
- 写通策略 (writethrough)：默认的就是写通策略，数据将会同时写入缓存盘和后端数据盘。
- writearoud ：数据将直接写入后端磁盘。

## 2. 安装
    yum install libblkid-devel
    yum install bcache-tools

## 3. 制作
#### 3.1. 创建缓存盘
```
make-bcache -C /dev/${disk_letter}
```
#### 3.2. 创建后端盘
创建之后，lsblk 后端盘会出现bcache字样
```
make-bcache -B /dev/${disk_letter}
```
#### 3.3. 查看缓存盘 cset.uuid
```
bcache-super-show /dev/${disk_letter}
```
#### 3.4. 建立缓存盘与后端盘关联
建立关联后，lsblk 缓存盘与后端盘的 bcache 编号相同
```
echo "${cset.uuid}" >/sys/block/bcache${num}/bcache/attach 
```
## 4. 删除
#### 4.1 移除缓存盘与后端盘的关联
```
echo "${cset.uuid}" >/sys/block/bcache${num}/bcache/detach 
```

#### 4.2 注销缓存盘
```
echo 1 > /sys/fs/bcache/${cset.uuid}/unregister
```

#### 4.3 停用缓存盘
```
echo 1 > /sys/block/bcache${num}/bcache/stop
head -c 1M /dev/zero > /dev/${disk_letter}
```


