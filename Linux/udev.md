##### 1. 调整 udev 日志等级
```
vi /etc/udev/udev.conf
```
```
# 修改日志等级
udev_log=debug
```
udev 日志可以在 /var/log/messages 查看

##### 2. 编写规则
```
# 创建一个 udev 规则，在 /etc/udev/rules.d/
vi /etc/udev/rules.d/1-persistent-osd.rules
```
```
KERNEL=="sd*",ACTION=="add",SUBSYSTEM=="block",RUN+="/usr/local/src/test.sh"
```

##### 3. 重启服务
```
systemctl restart systemd-udevd
```
