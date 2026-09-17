### 来源
[https://docs.min.io/warp/administration/core-concepts/](https://docs.min.io/warp/administration/core-concepts/)

### 测试类型
#### 单次测试
单次操作测试一次只关注一种类型的存储操作。这些测试有助于您了解特定工作负载的基准性能。
下表列出了常见的测试类型。

| 测试类型 | 措施 | 用例 |
| --- | --- | --- |
| `PUT` | 上传性能 | 备份系统、数据采集工作流程 |
| `GET` | 下载性能 | 内容分发、数据检索场景 |
| `DELETE` | 清理性能 | 生命周期管理运营 |
| `LIST` | 目录浏览性能 | 文件管理应用程序 |

```
# Test upload performance
warp put --duration 5m --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY
# Test download performance
warp get --duration 5m --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY
# Test object listing
warp list --duration 5m --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY# Test single object deletion
warp delete --objects 10000 --concurrent 50 --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY
```

#### 混合测试
混合工作负载测试结合了多种操作类型，以模拟真实应用程序的行为。大多数生产应用程序都会执行读取、写入和元数据操作的混合操作。

配置操作分布以匹配您的应用程序模式。例如，读取密集型应用程序可能使用 70% 的`GET`操作、20% 的`STAT`操作和 10% 的`PUT`操作。写入密集型备份应用程序则可能采用相反的分布方式。

```
# Read-heavy workload
warp mixed --get-distrib 70 --stat-distrib 20 --put-distrib 10 --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY
# Write-heavy workload
warp mixed --get-distrib 20 --stat-distrib 10 --put-distrib 70 --access-key YOUR_ACCESS_KEY --secret-key YOUR_SECRET_KEY
```

### 测试参数
#### 测试时长
-   简短测试（1-5分钟）适用于初步评估。
-   更长时间的测试（10-30分钟）可以提供更可靠的性能数据。
-   长时间测试（1 小时以上）有助于识别持续负载下的性能下降情况。

测试时间少于5分钟可能无法提供可靠的结果。

#### 物体大小
-   小对象（1KB-100KB）测试元数据性能。
-   中等大小的对象（1MB-10MB）测试均衡工作负载。
-   测试大型对象（100MB以上）的流媒体性能。

#### 并发级别
`concurrent`测试并发性是服务器数量乘以服务器性能指标的值。

更高的并发数会暴露系统限制和最大吞吐量。请根据预期的应用程序负载调整该值。过高的并发数可能会使存储系统不堪重负，并产生不切实际的结果。

#### 首字节延迟

首字节延迟衡量的是从请求发起到接收到第一个响应字节所需的时间。该指标反映了数据传输开始前的存储系统响应速度。

首字节延迟低表明请求处理效率高，网络开销小。首字节延迟高可能表明网络问题、存储系统负载过重或处理瓶颈。

GET 操作测试中会出现首字节延迟，并表现出首字节到达时间 (TTFB) 的特性。

### 了解结果
#### 吞吐量
小尺寸物体的吞吐量可能远低于预期。在这种情况下，应关注每秒物体数量，而不是吞吐量。

#### 延迟
个位数毫秒级的延迟表明对于小型对象而言性能卓越。亚秒级的延迟适用于大多数应用程序。数秒级的延迟可能表明存在性能问题或系统过载。

#### 百分位数
百分位指标显示了所有操作的性能一致性。中位数（`P50`）显示了典型性能。较高的百分位数（`P90`，`P99`）显示了影响某些操作的最差性能。
有关百分位数的确切定义和示例，请看下文

```txt
P50: 13 ms | P90: 20 ms | P99: 40 ms
```

百分位数之间的小差距表明性能稳定。较大的差距表明性能不稳定，偶尔会出现运行缓慢的情况。该`P99`指标适用于测试对延迟敏感的应用程序的性能，因为运行缓慢的异常值会影响用户体验。

### 对象存储专业测试参考
[https://docs.min.io/warp/administration/benchmarks/specialized-tests/](https://docs.min.io/warp/administration/benchmarks/specialized-tests/)

### 其他
export WARP_CLEAR_CONCURRENT=128 可以让 warp 清理数据的时候并发
