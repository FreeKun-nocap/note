**<center><font color=#278CDC size=88>CentOS</font></center>**<br>

# 一、准备工作
## (1) 检查宿主机(本机)处理器是否支持虚拟化
    egrep -o 'vmx | svm' /proc/cpuinfo | wc -l
如果显示数值是 0，则表示该 CPU 不支持虚拟化。

## (2) 配置或设置宿主机
开启 cpu 虚拟化(bios设置或vmware设置)

# (3) 关闭防火墙和selinux
    systemctl stop firewalld
    systemctl disable firewalld
    systemctl stop iptables
    systemctl disable iptables
    setenforce 0
    vim /etc/selinux/config
    
修改
>SELINUX=disabled

# 二、安装和配置KVM虚拟机
## （1）安装 kvm 虚拟化相关软件包
    yum install -y qemu-kvm virt-install libvirt bridge-utils
    
## (2) 查看 kvm 模块是否加载到内核
    lsmod | grep kvm_intel

> kvm_intel              53484  0    <br>
> kvm                   316506  1 kvm_intel

如果没有加载，可以尝试执行命令

    modprobe kvm_intel

不行的话，试试重启宿主机

## (3) 设置相关网络
### 1. 方式一：网桥模式
    cd /etc/sysconfig/network-scripts/
    cp ifcfg-eth0 ifcfg-br0
    vim ifcfg-eth0
    
> DEVICE=eth0   <br>
> TYPE=Ethernet <br>
> ONBOOT=yes    <br>
> BOOTPROTO=none    <br>
> BRIDGE=br0

    vim ifcfg-br0
>
    DEVICE=br0
    TYPE=Bridge
    ONBOOT=yes
    BOOTPROTO=static
    IPADDR=172.16.1.8
    PREFIX=24
    GATEWAY=172.16.1.1
    DNS1=114.114.114.114
    NAME=br0
>
    systemctl restart network
    
### 2.方式二：NAT模式
    systemctl restart network
## (4) 启动 libvirtd 相关服务
    /etc/init.d/libvirtd start
    /etc/init.d/messagebus restart

遇到错误

    [root@vip ~]# /etc/init.d/libvirtd start
    libvirtd: relocation error: libvirtd: ... version ... libdevmapper.so.1.02     [失败]
解决

    yum upgrade device-mapper-libs
    
结果
    
    brctl show
> bridge name    bridge id           STP enabled    interfaces   <br>
> br0         8000.000c29181c75   no          eth0    <br>
> virbr0      8000.525400c207c7   yes         virbr0-nic

# 三、安装虚拟机
## (1) 创建镜像
### 1. qcow2格式
    qemu-img create -f qcow2 -o preallocation=metadata node1.qcow2 50G
### 2. img格式
    qemu-img create -f raw node1.img 50G
## (2) 执行虚拟机的系统安装
### 1. 方式一：通过iso 镜像实现本地安装
    virt-install -n node1 -r 2048 --vcpus 2 -l ./CentOS-7-x86_64-Minimal-2009.iso --disk path=./node1.qcow2,format=qcow2 --nographics -x console=ttyS0
    
# 四、kvm 虚拟机常见的基础操作命令
- 开机：virsh start vm
- 关机：virsh shutdown vm 如果不生效，需要在 vm 中执行：yum install -y acpid
- 强关：virsh destroy vm
- 删除：virsh undefine vm
- 定义：virsh define vm
- 挂起：virsh suspend vm
- 恢复：virsh resume vm

- 虚拟机列表：virsh list
- 包含关机的虚机：virsh list --all
- 设置自动启动：virsh autostart vm
- 关闭自动启动：virsh autostart --disable vm
- 登陆虚机控制台：virsh console vm  # 只对指定了console的虚机才管用
- 退出虚机控制台：ctrl + ]

# 五、克隆KVM虚拟机
将虚拟机 node1 克隆为虚拟机 node2

    virt-clone --original ${node1} --name ${node2} --file ./${node2}.qcow2
注意：克隆前需要先关闭虚拟机；克隆完毕，一般需要设置虚拟机的网络。

# 六、创建虚拟机的快照
## (1) 快照条件
- 虚拟机镜像格式是 qcow2。

## (2) 创建快照
    virsh snapshot-create-as --domain ${kvm_name} --name "${snapshot_name}"
    
## (3) 查看快照列表
    virsh snapshot-list ${kvm_name}

## (4) 查看镜像的快照信息
    qemu-img info ./${kvm_name}.img
    
## (5) 切换快照
    virsh snapshot-revert ${kvm_name} 1477285698

## (6) 删除快照
    virsh snapshot-delete ${kvm_name} --snapshotname ${snap-name}

## (7) 快照文件存储位置
- /var/lib/libvirt/qemu/snapshot