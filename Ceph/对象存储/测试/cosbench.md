### 1. 下载
```
wget https://github.com/intel-cloud/cosbench/releases/download/v0.4.2.c4/0.4.2.c4.zip
```

### 2. 安装依赖
```
yum install java-1.8.0-openjdk nmap
```


### 3. 编辑配置文件
```
vi conf/controller.conf
```
```
[controller]
drivers = 3
log_level = INFO
log_file = log/system.log
archive_dir = archive

[driver1]
name = driver1
url = http://192.168.24.170:18088/driver

[driver2]
name = driver2
url = http://192.168.24.171:18088/driver

[driver3]
name = driver3
url = http://192.168.24.172:18088/driver
```

### 4. 启动
#### 4.1 界面
```
sh start-controller.sh
```
#### 4.2 driver
```
sh start-driver.sh
```