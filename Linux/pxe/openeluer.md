### 一、简介
1. kickstart是一种无人值守的安装方式。它的工作原理是在安装过程中记录典型的需要人工干预填写的各种参数，并生成一个配置文件（ks.cfg），在安装过程中，安装程序首先会去查找ks配置文件，如果找到合适的参数，就采用所找到的参数；如果没有找到合适的参数，便需要安装者手工设定。所以，如果kickstart文件涵盖了安装过程中需要设定的所有参数，安装者只需要告诉安装程序从何处取ks.cfg文件，就能实现系统安装的自动化。
2. PXE（Pre-boot Execution Environment，预启动执行环境），工作于Client/Server的网络模式，支持PXE的客户端在启动过程中，能够从DHCP服务器获取IP结合TFTP等协议可以实现客户端的网络引导和安装。
3. TFTP（Trivial File Transfer Protocol，简单文件传输协议），该协议用来实现客户机与服务器之间的简单文件传输，它提供不复杂、开销不大的文件传输服务。

用户可以使用kickstart工具进行openEuler系统的自动化安装，包括如下两种方式：
- 半自动化安装：安装人员不需要手动设定操作系统的键盘、语言、分区等具体属性（通过kickstart实现自动化），但是需要手动指定kickstart文件的位置。
- 全自动化安装：实现操作系统的安装过程全自动化。

### 二、优缺点对比

| 安装方式 | 优点 | 缺点 |
| --- | --- | --- |
| 半自动化安装 | 不需要准备tftp，pxe，dhcp等服务 | 需要手动指定kickstart文件的位置 |
| 全自动化安装 | 操作系统的全自动化安装 | 需要配置tftp，dhcpd，pxe等服务 |

### 三、全自动化安装指导
使用kickstart进行openEuler系统的全自动化安装的环境要求如下：
- 物理机/虚拟机（虚拟机创建可参考对应厂商的资料）。包括使用kickstart工具进行自动化安装的计算机和被安装的计算机。
- httpd：部署kickstart文件和系统安装文件。
- tftp：提供vmlinuz和initrd文件。
- dhcpd/pxe：提供DHCP服务。
- ISO：openEuler-22.03-LTS-SP1-aarch64-dvd.iso。

#### 1. 确保防火墙关闭
```
iptables -F
systemctl stop firewalld
systemctl disable firewalld
sed -i 's/SELINUX=enforcing/SELINUX=disabled/g' /etc/selinux/config
setenforce 0
```

#### 2. httpd
```
dnf install httpd -y
systemctl enable --now httpd
```

#### 3. tftp
```
dnf install tftp-server -y
vi /etc/xinetd.d/tftp
```
```
service tftp
{
socket_type = dgram
protocol = udp
wait = yes
user = root
server = /usr/sbin/in.tftpd
server_args = -s /var/lib/tftpboot
disable = no
per_source = 11
cps = 100 2
flags = IPv4
}
```
```
systemctl enable --now tftp
```

#### 4. iso
```
mount openEuler-22.03-LTS-SP1-aarch64-dvd.iso /mnt
mkdir /var/www/html/openEuler/
cp -r /mnt/* /var/www/html/openEuler/
```

#### 5. kickstart
```
mkdir /var/www/html/ks
vi /var/www/html/ks/openEuler-ks.cfg
```
*以下内容根据实际需求进行修改*
```
#version=DEVEL
ignoredisk --only-use=sda
autopart --type=lvm
# Partition clearing information
clearpart --none --initlabel
# Use graphical install
graphical
# Keyboard layouts
keyboard --vckeymap=cn --xlayouts='cn'
# System language
lang zh_CN.UTF-8
#Use http installation source
url --url=http://{ip}/openEuler/  -- 安装源改为自己的按照地址
%post
#enable kdump
sed  -i "s/ ro / ro crashkernel=1024M,high /" /boot/efi/EFI/openEuler/grub.cfg
%end
```

#### 6. pxe
grubaa64.efi 每种操作系统可能不一样
```
cp -r /mnt/images/pxeboot/* /var/lib/tftpboot/
cp /mnt/EFI/BOOT/grubaa64.efi /var/lib/tftpboot/
cp /mnt/EFI/BOOT/grub.cfg /var/lib/tftpboot/
ls /var/lib/tftpboot/
```
```
grubaa64.efi  grub.cfg  initrd.img  TRANS.TBL  vmlinuz
```
```
vi /var/lib/tftpboot/grub.cfg
```
```
set default="1"

function load_video {
  if [ x$feature_all_video_module = xy ]; then
    insmod all_video
  else
    insmod efi_gop
    insmod efi_uga
    insmod ieee1275_fb
    insmod vbe
    insmod vga
    insmod video_bochs
    insmod video_cirrus
  fi
}

load_video
set gfxpayload=keep
insmod gzio
insmod part_gpt
insmod ext2

set timeout=5


### BEGIN /etc/grub.d/10_linux ###
menuentry 'Install openEuler 22.03_LTS ' --class red --class gnu-linux --class gnu --class os {
        set root=(tftp,{ip})
        linux /vmlinuz ro inst.geoloc=0 console=ttyAMA0 console=tty0 rd.iscsi.waitnet=0 inst.ks=http://{ip}/ks/openEuler-ks.cfg
        initrd /initrd.img
}
```

#### 7. dhcp (dnsmasq)
```
dnf install dhcp -y
vi /etc/dhcp/dhcpd.conf
```
```
ddns-update-style interim;
ignore client-updates;
filename "grubaa64.efi"; 　　 # pxelinux 启动文件位置;
next-server 192.168.122.1;　　# (重要)TFTP Server 的IP地址;
subnet 192.168.122.0 netmask 255.255.255.0 {
option routers 192.168.122.1; # 网关地址
option subnet-mask 255.255.255.0; # 子网掩码
range dynamic-bootp 192.168.122.50 192.168.122.200; # 动态ip范围
default-lease-time 21600;
max-lease-time 43200;
}
```
```
systemctl enable --now dhcpd
```

### 四、pxe 条件
需要安装系统的机器，需要设置为 pxe（网络引导）启动方式（或保证机器内无任何操作系统），并将支持 pxe 的网卡与 pxe 服务器网络连通。
