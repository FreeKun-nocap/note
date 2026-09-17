# 一、Yum
### 1. 测试客户端与服务器连通性
    ping 192.168.5.81  # 本教程以 192.168.5.81 作为 iscsi 服务器地址

### 2. 安装 iscsi 客户端程序
    yum install -y iscsi-initiator-utils

### 3. 配置 iscsi 全局连接参数
    vim /etc/iscsi/initiatorname.iscsi

**返回值**
    # 将 InitiatorName 的值改为 iscsi 客户端名称
    InitiatorName=iqn.2022-08.com.wz:aaa

    vim /etc/iscsi/iscsid.conf

**返回值**

    ...
    **************修改前*****************
    #node.session.auth.authmethod = CHAP
    **************修改后*****************
    node.session.auth.authmethod = CHAP
    ************************************
    ...
    ********************修改前**********************
    #discovery.sendtargets.auth.username = username
    #discovery.sendtargets.auth.password = password
    ********************修改后**********************
    # 修改为自己的账号、密码
    discovery.sendtargets.auth.username = ...
    discovery.sendtargets.auth.password = ...
    ***********************************************

### 4. 启动 iscsi 客户端服务
    systemctl enable --now iscsid

### 5. 发现存储服务器目标(target)
    iscsiadm -m discovery -t st -p 192.168.5.81

**返回值**
    192.168.5.81:3260,1 iqn.2021-03.com.wuzhoucloud.iscsi-gw  -- 记录这个 target
    192.168.5.80:3260,2 iqn.2021-03.com.wuzhoucloud.iscsi-gw
    10.32.1.82:3260,3 iqn.2021-03.com.wuzhoucloud.iscsi-gw

### 6. 连接 iscsi 服务器
    # 这里 -T 后的参数，记得换成步骤5，记录的
    iscsiadm -m node -T iqn.2021-03.com.wuzhoucloud.iscsi-gw -p 192.168.5.81 --login

