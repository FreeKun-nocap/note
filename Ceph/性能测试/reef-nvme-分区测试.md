具体可以查看https://note.youdao.com/s/VRqEY8VU，或者查看当前目录中 Ceph.io — Ceph Reef - 1 or 2 OSDs per NVMe_.pdf，或者查看官网https://ceph.com/en/news/blog/2023/reef-osds-per-nvme/

优缺点总结


| 不分区 | 分二区 |
| --- | --- |
| 配置简单 | - |
| 4M 写带宽更高 | 4M 读带宽更高 |
| 每个 osd，16 cpu 以下 IOPS 稍高 | 每个 osd，16 cpu 以上 IOPS 更高 |
| 每个 osd，16 cpu 以下和二分区一样 | 每个 osd，16 cpu 以上延迟更低 |
| cpu 使用率更高 | - |
| 内存使用率更高 | - |
| - | 长尾延迟更低 |
