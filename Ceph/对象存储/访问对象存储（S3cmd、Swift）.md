#### 一、S3
##### 1. 客户端安装S3cmd
```
yum install -y s3cmd
```

##### 2. 生成s3.cfg配置文件
```
s3cmd --configure  # 所有ip要加端口
```

![image](https://note.youdao.com/yws/res/5913/7E873A70330D4E78A3DB87F9A0837A49)

##### 3. 常用命令(-d 参数可调试)
- s3cmd mb s3://${bucket_name}  # 创建桶
- s3cmd ls [s3://${bucket_name}] # 查看桶
- s3cmd put /etc/hosts s3://${bucket_name}  # 向桶上传文件
- s3cmd rb s3://${bucket_name}  # 删除空的桶
- s3cmd get s3://${bucket}/${file_name}  # 下载单个文件
- s3cmd del s3://${bucket}/${file_name}  # 删除桶的内容
- s3cmd du -H s3://${bucket}/  # 获取桶占用的空间
- s3cmd info s3://${bucket}/${file_name}  # 查看桶文件信息

##### 4. 常见错误
- 403 (InvalidAccessKeyId)  # 1. 密码错误， 2. 重启对象网关服务

```
systemctl restart ceph-radosgw@rgw.${hostname}
```

- 403 (SignatureDoesNotMatch)

```
sed -i '/signature_v2/s/False/True/g' /root/.s3cfg
```

- 403 (RequestTimeTooSkewed) 
修改client的时区和时间与集群的一致，误差不能超过15分钟
- 416 (InvalidRange)

多加两块osd，重启ceph
```
ceph-deploy osd create ${hostname} --data /dev/${sda}
```

#### 二、Swift
##### 1. 安装Swift客户端
```
yum -y install python-setuptools
yum -y install python-pip
pip install --upgrade pip -i https://mirrors.aliyun.com/pypi/simple
pip install --upgrade setuptools -i https://mirrors.aliyun.com/pypi/simple
pip install python-swiftclient -i https://mirrors.aliyun.com/pypi/simple
```
##### 2. 查看桶示例
```
swift -A http://${endpoint}/auth -U ${swift-usernme}:swift -K '${secret_key}' list
```
##### 3.配置环境变量（简化命令参数）
```
vim /etc/profile
```
```
export ST_AUTH=http://{endpoint}/auth <br>
export ST_USER=${username}:swift  <br>
export ST_KEY=${secret_key}
```
```
source /etc/profile
```
之后的命令不需要在填以上参数

##### 4.常用命令
- swift list  # 查看桶
- swift post ${bucket_name}  # 创建桶
- swift delete ${bucket_name}  # 删除桶
- swift upload ${file_name}  # 上传文件或文件夹

#### 三、S3 Brower
https://s3browser.com/，前往下载最新版本

详见 S3Brower 操作文档
