**<center><font color=#278CDC size=88>CentOS</font></center>**<br>

# 一、安装工具
    yum insatll -y dnsmasq syslinux

# 二、拷贝pxe的启动文件pxelinux.0
    mkdir /var/lib/tftp
    cp /usr/share/syslinux/pxelinux.0 /var/lib/tftp/
    
# 三、从iso中拷贝内核镜像和文件系统镜像
    mount CentOS-7-x86_64-Minimal-2009.iso /iso
    mkdir /var/tftp
    cp /iso/images/pxeboot/initrd.img /var/tftp
    cp /iso/images/pxeboot/vmlinuz /var/tftp
    
四、准备默认的菜单配置文件
    mkdir /var/lib/tftp/pxelinux.cfg/
    vi /var/lib/tftp/pxelinux.cfg/default
    
menu label ^1) Install CentOS 7 x64 with HTTP
kernel centos7/vmlinuz
append initrd=centos7/initrd.img method=http://192.168.0.1/centos7 devfs=nomount