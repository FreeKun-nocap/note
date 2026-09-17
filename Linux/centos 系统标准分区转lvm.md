## 1. 简介
centos 系统在装系统的时候，选择了标准分区，导致根分区挂载在裸盘的文件系统上。本文介绍在不影响系统的情况下，把系统转换到新的 lvm 磁盘。

## 2. 操作
#### 2.1 先分区为旧分区的样子，新的分区要比旧的分区大,一般是至少大2G
    # 分区新分区
    fdisk /dev/${new_disk}

#### 2.2 创建lvm
    pvcreate /dev/${new_root_partition}
    vgcreate centos  /dev/${new_root_partition}
    lvcreate -L ${partition_size} -n root centos

#### 2.3 迁移旧分区数据
    mkfs.ext4 /dev/centos/root
    dd if=/dev/sd? of=/dev/mapper/centos-root
    
    mkfs.ext4 /dev/sd?
    dd if=/dev/sd? of=/dev/sd?

#### 2.4 更新新分区的uuid（一般在chroot后，会失效，需要重新在更新一次）
    uuidgen | xargs tune2fs /dev/sd? -U
    uuidgen | xargs tune2fs /dev/mapper/centos-root -U

#### 2.5 挂载一个新的系统
    mkdir /mnt/NEW_ROOT_PARTITION
    mount /dev/centos/root  /mnt/NEW_ROOT_PARTITION
    mount /dev/sd? /mnt/NEW_ROOT_PARTITION/boot/
    mount --bind /dev/ /mnt/NEW_ROOT_PARTITION/dev/
    chroot /mnt/NEW_ROOT_PARTITION
    mount -t proc /proc /proc
    mount -t sysfs /sys /sys

#### 2.6 检查 /sys、/proc、/dev、/boot是否有内容，检查新分区的uuid是否和旧的不一样
    blkid  # 记住新分区的uuid，如果和旧的一样就重复步骤2.4

#### 2.7 创建一个新的启动镜像
    vgscan
    vgchange -ay
    mkinitrd -v /boot/initrd-`uname -r`.lvm.img `uname -r`

#### 2.8 初始化boot相关配置
    grub2-install /dev/sd?
    grub2-mkconfig -o /boot/grub/grub.cfg
    vi /etc/fstab  # 修改挂载表为新lvm分区
    vi /boot/grub2/grub.cfg  # 确认新boot的uuid不错,修改启动镜像为新镜像，将旧的无关的uuid去掉，以免启动报错，更改成rd.lvm.lv=centos/root rd.lvm.lv=centos/swap

#### 2.9 退出新系统
    sync
    umount /sys
    umount /proc
    exit
    sync

#### 2.10 bios中选择新的系统盘为启动盘
    poweroff
    