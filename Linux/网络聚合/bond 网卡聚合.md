**<center><font color=#278CDC size=88>Ubuntu</font></center>**<br>

---

**<center><font color=#278CDC size=88>CentOS</font></center>**<br>

# 一、介绍
## (1) mode常用的有三种
- mode=0：平衡负载模式，有自动备援，但需要交换机支持及设定<br>
两个交换机端口需要做聚合，该模式下bond所绑定的网卡的IP都被修改成相同的mac地址，交换机做了聚合后，聚合下的几个端口也被捆绑成一个mac地址。
- mode=1：自动备援模式，其中一条线若断线，其他线路将会自动备援。
- mode=6：平衡负载模式，有自动备援，不用交换机支持，绑定的是不同的MAC地址。

# 二、配置
## (1) 物理网卡
>TYPE=Ethernet
BOOTPROTO=none
DEVICE=$net_name
ONBOOT=yes
USERCTL=no
MASTER=bond0
SLAVE=yes
BONDING_MASTER=yes

## (2) 聚合网卡(bond)
>BOOTPROTO=none
DEVICE=bond0
TYPE=Bond
ONBOOT=yes
ZONE=public
IPADDR=192.168.128.10
NETMASK=255.255.255.0
GATEWAY=192.168.128.2
DNS1=8.8.8.8
USERCTL=no
NM_CONTROLLED=no
BONDING_MASTER=yes
BONDING_OPTS="mode=6 miimon=100"

## (3) 开启bonding模式
### 1. 查看bonding模式是否开启
    lsmod | grep bonding
### 2. 若没有看到bonding
    modprobe bonding 
    
## (4) 重启网络
    systemctl restart network
    
## (5) 查看是否成功
    cat /proc/net/bonding/bond0
