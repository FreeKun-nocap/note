#### 1. 修改  /etc/network/interfaces
#### 2. ifreload -a
#### 3. 修改 /etc/hosts、/etc/pve/corosync.conf
#### 4. 重启服务
```
systemctl restart pveproxy
systemctl restart pve-cluster
systemctl restart pvedaemon
```