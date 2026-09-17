# 一、说明
1. 正常情况下，通过ls命令看到的qcow2文件大小应该等于disk size（实际磁盘占用空间）
2. 但是通过Centos的Virtual Manager创建的虚拟机qcow2镜像大小似乎有点问题，通过ls看到的文件大小和qcow2镜像的virtual size大小差不多（创建时指定的磁盘大小）

# 二、通过qemu-img命令可将qcow2格式镜像文件大小压缩至disk size
    qemu-img convert -O qcow2 ${old}.qcow2 ${new}.qcow2
    