# Centos + Huawei Switch bond4 配置

链路聚合可用于容灾、提升网络性能等，下面以 bond4 配置为例，介绍链路聚合的配置思想和理论基础。

## 理论基础

以下是几种链路聚合的工作模式：

1.  balance-rr (mode=0) 默认, 有高可用 (容错) 和负载均衡的功能, 需要交换机的配置，每块网卡轮询发包 (流量分发比较均衡).
2.  active-backup (mode=1) 只有高可用 (容错) 功能, 不需要交换机配置, 这种模式只有一块网卡工作, 对外只有一个mac地址。缺点是端口利用率比较低
3.  balance-xor (mode=2) 不常用
4.  broadcast (mode=3) 不常用
5.  802.3ad (mode=4) IEEE 802.3ad 动态链路聚合，需要交换机配置
6.  balance-tlb (mode=5) 不常用
7.  balance-alb (mode=6) 有高可用 ( 容错 )和负载均衡的功能，不需要交换机配置 (流量分发到每个接口不是特别均衡)

下面以两个口的 bond 4 配置为例，由于需要交换机配合，因此分交换机配置和服务器配置两个部分。

## 交换机配置
这里以华为交换机为例，命令风格为华为交换机风格，思科风格参考思想使用 `?` 查找相应命令即可。

```
<HUAWEI>system    
Enter system view, return user view with Ctrl+Z.  
[HUAWEI]int Eth-Trunk 43  
[HUAWEI-Eth-Trunk43]mode lacp  
[HUAWEI-Eth-Trunk43]lacp timeout fast  
[HUAWEI-Eth-Trunk43]quit  
[HUAWEI]int g0/0/16
[HUAWEI-GigabitEthernet0/0/9]Eth-Trunk 43  
Info: This operation may take a few seconds. Please wait a moment...done.  
[HUAWEI]int g0/0/22  
[HUAWEI-GigabitEthernet0/0/10]Eth-Trunk 43  
Info: This operation may take a few seconds. Please wait a moment...done.  
[HUAWEI]int g0/0/11
  
[HUAWEI]int Eth-Trunk 44
[HUAWEI-Eth-Trunk91]mode lacp
[HUAWEI-Eth-Trunk91]lacp timeout fast
[HUAWEI-Eth-Trunk91]quit
[HUAWEI]int x0/0/14
[HUAWEI-XGigabitEthernet0/0/1]Eth-Trunk 44 
Info: This operation may take a few seconds. Please wait a moment...done.  
[HUAWEI]int x0/0/24
[HUAWEI-XGigabitEthernet0/0/2]Eth-Trunk 44
Info: This operation may take a few seconds. Please wait a moment...done.  
  
[HUAWEI-XGigabitEthernet0/0/2]display Eth-Trunk 44          # 查看状态，selected 状态表示端口就绪
[HUAWEI-XGigabitEthernet0/0/2]dis int brief
```


## 服务端配置
centos 7 负载模式: mode4(802.3ad 动态链路聚合)，将网卡enp59s0f0、enp59s0f1绑定为bond4-bus

### 修改网卡配置文件
```
[root@node1 network-scripts]# cat ifcfg-bond-slave-enp59s0f0
TYPE=Ethernet
NAME=bond-slave-enp59s0f0
DEVICE=enp59s0f0
ONBOOT=yes
MASTER=bond4-bus
SLAVE=yes

[root@node1 network-scripts]# cat ifcfg-bond-slave-enp59s0f1
TYPE=Ethernet
NAME=bond-slave-enp59s0f1
DEVICE=enp59s0f1
ONBOOT=yes
MASTER=bond4-bus
SLAVE=yes

[root@node1 network-scripts]# cat ifcfg-bond4-bus
BONDING_OPTS="mode=4 miimon=100 xmit_hash_policy=layer3+4 lacp_rate=1 ad_select=0"
TYPE=Bond
BONDING_MASTER=yes
PROXY_METHOD=none
BROWSER_ONLY=no
BOOTPROTO=static
DEFROUTE=yes
IPV4_FAILURE_FATAL=no
IPV6INIT=yes
IPV6_AUTOCONF=yes
IPV6_DEFROUTE=yes
IPV6_FAILURE_FATAL=no
IPV6_ADDR_GEN_MODE=stable-privacy
NAME=bond4-bus
DEVICE=bond4-bus
ONBOOT=yes
IPADDR=10.32.1.153
PREFIX=24
```

### 重启服务，使配置生效

```
[root@node1 network-scripts]# systemctl restart network
```

### bonding状态查看
```
[root@node1 network-scripts]# cat /proc/net/bonding/bond4-bus
Ethernet Channel Bonding Driver: v3.7.1 (April 27, 2011)

Bonding Mode: IEEE 802.3ad Dynamic link aggregation
Transmit Hash Policy: layer3+4 (1)
MII Status: up
MII Polling Interval (ms): 100
Up Delay (ms): 0
Down Delay (ms): 0
Peer Notification Delay (ms): 0

802.3ad info
LACP rate: fast
Min links: 0
Aggregator selection policy (ad_select): stable
System priority: 65535
System MAC address: 6c:b3:11:0a:47:d0
Active Aggregator Info:
        Aggregator ID: 1
        Number of ports: 2
        Actor Key: 15
        Partner Key: 11073
        Partner Mac Address: a4:be:2b:6e:cd:5f

Slave Interface: enp59s0f0
MII Status: up
Speed: 10000 Mbps
Duplex: full
Link Failure Count: 0
Permanent HW addr: 6c:b3:11:0a:47:d0
Slave queue ID: 0
Aggregator ID: 1
Actor Churn State: monitoring
Partner Churn State: monitoring
Actor Churned Count: 0
Partner Churned Count: 0
details actor lacp pdu:
    system priority: 65535
    system mac address: 6c:b3:11:0a:47:d0
    port key: 15
    port priority: 255
    port number: 1
    port state: 63
details partner lacp pdu:
    system priority: 32768
    system mac address: a4:be:2b:6e:cd:5f
    oper key: 11073
    port priority: 32768
    port number: 17
    port state: 63

Slave Interface: enp59s0f1
MII Status: up
Speed: 10000 Mbps
Duplex: full
Link Failure Count: 1
Permanent HW addr: 6c:b3:11:0a:47:d2
Slave queue ID: 0
Aggregator ID: 1
Actor Churn State: monitoring
Partner Churn State: monitoring
Actor Churned Count: 0
Partner Churned Count: 0
details actor lacp pdu:
    system priority: 65535
    system mac address: 6c:b3:11:0a:47:d0
    port key: 15
    port priority: 255
    port number: 2
    port state: 63
details partner lacp pdu:
    system priority: 32768
    system mac address: a4:be:2b:6e:cd:5f
    oper key: 11073
    port priority: 32768
    port number: 6
    port state: 63
```

### 查看Speed是否是2000Mb/s
```
[root@node1 network-scripts]# ethtool bond4-bus
Settings for bond4-bus:
        Supported ports: [ ]
        Supported link modes:   Not reported
        Supported pause frame use: No
        Supports auto-negotiation: No
        Supported FEC modes: Not reported
        Advertised link modes:  Not reported
        Advertised pause frame use: No
        Advertised auto-negotiation: No
        Advertised FEC modes: Not reported
        Speed: 20000Mb/s
        Duplex: Full
        Port: Other
        PHYAD: 0
        Transceiver: internal
        Auto-negotiation: off
        Link detected: yes
```

## 参考文献

- [# LACP](https://support.huawei.com/enterprise/zh/doc/EDOC1100086517) By Huawei
- [# S交换机S5700 Eth-Trunk对接不能正常协商故障](https://support.huawei.com/enterprise/zh/knowledge/KB1000178314) By Huawei
- [# CentOS 7 与 华为交换机 端口汇聚 LACP BONDING](https://b.sundayle.com/centos-7-lacp-bonding/)
- [# CentOS7 bond4配置-爱代码爱编程](https://icode.best/i/71729240741066)
- [# bond4配置](https://blog.csdn.net/qq_33932782/article/details/118389982)