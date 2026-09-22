# vLLM Benchmarking CLI 文档学习笔记

> 来源: https://docs.vllm.ai/en/latest/benchmarking/cli/

---

## 数据集总览（vllm bench 支持的数据集）

### 1. 对话 / 通用文本（最常用）
| 数据集 | 说明 | 获取方式 |
|---|---|---|
| **ShareGPT** ⭐ | 真实多轮对话，vLLM 压测最经典、使用最广的默认数据集 | HuggingFace 下载 JSON |
| HuggingFace-MMBench (MT-Bench) | 多轮高质量对话评测集 | `philschmid/mt-bench` |
| HuggingFace-Other | LLaVA-OneVision、ShareGPT_Vicuna 等 | HuggingFace |
| Custom | 自定义 `data.jsonl`，生产环境常用真实流量采样 | 本地文件 |

### 2. 数学 / 代码 / 指令（推理类负载）
| 数据集 | 说明 |
|---|---|
| **HuggingFace-GSM8K** ⭐ | 小学数学题，测试短 prompt + 推理输出，常用于测推理吞吐 |
| **HuggingFace-HumanEval** ⭐ | 代码生成（HumanEval），输出较长，适合测 decode 性能 |
| HuggingFace-AIMO | AIME / NuminaMath 竞赛数学，长推理链，模拟 o1 类推理模型负载 |
| HuggingFace-InstructCoder | 代码编辑指令数据集 |

### 3. 随机合成（无需下载数据集，最常用作基线）
| 数据集 | 说明 |
|---|---|
| **Random** ⭐ | 合成随机 token，可精确控制输入/输出长度分布，调参和 CI 回归首选 |
| **RandomMultiModal** ⭐ | 合成图像/视频多模态负载 |
| RandomForReranking | 合成重排序（rerank）负载 |
| Prefix Repetition | 重复前缀，专门测试 **prefix caching** 效果 |
| **Sonnet (deprecated)** | 已弃用，旧版基于 Sonnet 诗歌的固定长度数据集，用 Random 替代 |

### 4. 多模态（图像 / 视频 / 音频）
| 数据集 | 说明 |
|---|---|
| ShareGPT4V (Image) | 图像+文本指令；**图像需单独下载**（如 COCO 2017 train） |
| ShareGPT4Video (Video) | 视频理解数据集 |
| HuggingFace-VisionArena | 图像对话评测（`lmarena-ai/VisionArena-Chat`） |
| HuggingFace-MMVU | 视频理解（`yale-nlp/MMVU`） |
| HuggingFace-ASR | 语音识别负载（LibriSpeech、VoxPopuli、GigaSpeech 等多数据集） |
| Custom Image / Custom Audio | 自定义多模态 jsonl |

### 5. 流量突发 / 专项
| 数据集 | 说明 |
|---|---|
| **BurstGPT** ⭐ | 带真实时间戳的请求日志（Azure 收集），含突发流量模式，适合测调度器抗突发能力 |
| Spec Bench | 投机解码（speculative decoding）专项评测 |
| SPEED-Bench | NVIDIA NeMo 的速度基准 |

---

## Online Benchmark（在线压测）

### 基本流程

1. 启动服务：

```bash
vllm serve NousResearch/Hermes-3-Llama-3.1-8B
```

2. 运行压测脚本：

```bash
# 下载数据集
# wget https://huggingface.co/datasets/anon8231489123/ShareGPT_Vicuna_unfiltered/resolve/main/ShareGPT_V3_unfiltered_cleaned_split.json
vllm bench serve \
  --backend vllm \
  --model NousResearch/Hermes-3-Llama-3.1-8B \
  --endpoint /v1/completions \
  --dataset-name sharegpt \
  --dataset-path <your data path>/ShareGPT_V3_unfiltered_cleaned_split.json \
  --num-prompts 10
```

### 输出结果解读

```
============ Serving Benchmark Result ============
Successful requests:                     10        # 成功请求数
Benchmark duration (s):                  5.78      # 压测总时长
Total input tokens:                      1369      # 输入 token 总数
Total generated tokens:                  2212      # 生成 token 总数
Request throughput (req/s):              1.73      # 请求吞吐
Output token throughput (tok/s):         382.89    # 输出 token 吞吐
Total token throughput (tok/s):          619.85    # 总 token 吞吐（输入+输出）
---------------Time to First Token----------------
Mean TTFT (ms):                          71.54     # 首 token 延迟（均值/中位数/P99）
Median TTFT (ms):                        73.88
P99 TTFT (ms):                           79.49
-----Time per Output Token (excl. 1st token)------
Mean TPOT (ms):                          7.91      # 每输出 token 耗时（不含首 token）
Median TPOT (ms):                        7.96
P99 TPOT (ms):                           8.03
---------------Inter-token Latency----------------
Mean ITL (ms):                           7.74      # token 间延迟
Median ITL (ms):                         7.70
P99 ITL (ms):                            8.39
==================================================
```

### ⚠️ 重要警告：Prefix Cache 导致结果虚高

对同一服务器**重复运行** `vllm bench serve` 时，可能会复用前缀缓存（prefix cache）中残留的 prompt，从而**虚高吞吐量**。需要注意：

- 这影响**任何可复现的数据集**；合成的 Random 数据集在固定 `--seed` 下也是可复现的（默认 seed 为 0）
- 即使单次运行内，prompt 之间的**共享前缀**也会造成缓存命中
- 解读缓存相关指标时必须结合具体负载场景

**如果不想让缓存影响结果**，可以：
- 更换 `--seed`
- 重置或重启服务器
- 使用 `vllm bench sweep serve`（它会在每轮运行之间自动重置服务器缓存）

---

### 延迟指标定义：TTFT / ITL / TPOT

#### 三个核心指标

- **TTFT（Time to First Token，首 token 延迟）**：从发送请求到收到第一个流式输出的时间。
- **ITL（Inter-token Latency，token 间延迟）**：相邻两次流式输出之间的时间间隔。报告中的 ITL 统计值是把所有成功请求的各个间隔汇总后计算的。
- **TPOT（Time per Output Token，每输出 token 耗时）**：对每个请求计算一次（**不含首个 token**），即把该请求的解码总时间分摊到每个输出 token 上，然后再跨请求聚合：

  ```
  TPOT = (请求完成时间 - 首token时间) / (输出token数 - 1)
  ```

#### 常规解码下：ITL ≈ TPOT

标准解码时，每次流式输出通常只含 1 个 token，因此 ITL 和 TPOT 基本一致。

#### 投机解码（Speculative Decoding）下：ITL 与 TPOT 出现差异

投机解码时，**一次流式输出可能包含多个 token**（例如一个 engine step 中接受了多个 draft token）：

- **ITL 只记录流式输出之间的间隔**，不会为同一次输出内的多个 token 补充零时长间隔
- **TPOT 则把解码时间平摊到每一个输出 token 上**

---

### 结果可视化（Results Visualization）

`vllm bench serve` 提供两个可视化参数，可用于调试和深入分析：

- **`--plot-timeline`**：生成**请求完成时间线**图（每个请求在压测过程中的完成情况）
- **`--plot-dataset-stats`**：生成**数据集统计图**（prompt / 输出 token 的长度分布）

#### 示例

```bash
vllm bench serve \
    --backend vllm \
    --model meta-llama/Llama-3.1-8B-Instruct \
    --endpoint /v1/completions \
    --dataset-name sharegpt \
    --dataset-path <your data path>/ShareGPT_V3_unfiltered_cleaned_split.json \
    --num-prompts 100 \
    --plot-timeline \
    --timeline-itl-thresholds 2,5 \
    --plot-dataset-stats \
    --save-result
```

参数说明：
- `--timeline-itl-thresholds 2,5`：为时间线图设置 ITL 阈值线（2ms 和 5ms），便于直观发现延迟毛刺/异常请求
- `--save-result`：保存结果（配合绘图输出使用）

**用途**：时间线图可以发现长尾请求和延迟尖峰；数据集统计图帮助确认负载的输入/输出长度分布是否符合预期（尤其在使用自定义数据集时）。

---

#### 数据集统计图（Dataset Statistics）
详见官网

### 典型压测场景示例

#### 1. VisionArena：多模态（VLM）压测

```bash
# 需要使用具备视觉能力的模型
vllm serve Qwen/Qwen2-VL-7B-Instruct

vllm bench serve \
  --backend openai-chat \                          # 注意：多模态用 chat 接口，backend 换成 openai-chat
  --model Qwen/Qwen2-VL-7B-Instruct \
  --endpoint /v1/chat/completions \                # 对应 chat completions 端点
  --dataset-name hf \
  --dataset-path lmarena-ai/VisionArena-Chat \     # HuggingFace 图像对话数据集
  --hf-split train \
  --num-prompts 1000
```

**要点**：VLM 压测与文本压测的差别在于 `--backend openai-chat` + `--endpoint /v1/chat/completions`（而非 `/v1/completions`），图像内容随消息传入。

#### 2. InstructCoder：投机解码（Speculative Decoding）压测

```bash
# 服务端启用 ngram 投机解码
vllm serve meta-llama/Meta-Llama-3-8B-Instruct \
    --speculative-config $'{"method": "ngram",
    "num_speculative_tokens": 5, "prompt_lookup_max": 5,
    "prompt_lookup_min": 2}'

# 压测（默认 completions 端点）
vllm bench serve \
    --model meta-llama/Meta-Llama-3-8B-Instruct \
    --dataset-name hf \
    --dataset-path likaixin/InstructCoder \
    --num-prompts 2048
```

**要点**：
- `--speculative-config` 启用 **ngram 投机解码**：用 prompt 中的 n-gram 匹配来预测 draft token（`prompt_lookup_min/max` 控制 n-gram 窗口，`num_speculative_tokens: 5` 表示每步最多猜 5 个）
- 投机解码压测时注意上文提到的 **ITL vs TPOT 差异**：一次输出可能包含多个被接受的 draft token，TPOT 更能反映真实逐 token 速度
- InstructCoder 是代码编辑数据集，代码改写场景下 ngram 匹配率高，适合展示投机解码收益

---

#### 3. Spec Bench：投机解码专项评测

```bash
# 服务端启用 ngram 投机解码
vllm serve meta-llama/Meta-Llama-3-8B-Instruct \
    --speculative-config $'{"method": "ngram",
    "num_speculative_tokens": 5, "prompt_lookup_max": 5,
    "prompt_lookup_min": 2}'

# 下载数据集
# wget https://raw.githubusercontent.com/hemingkx/Spec-Bench/refs/heads/main/data/spec_bench/question.jsonl

# 运行全部类别
vllm bench serve \
    --model meta-llama/Meta-Llama-3-8B-Instruct \
    --dataset-name spec_bench \
    --dataset-path "<YOUR_DOWNLOADED_PATH>/data/spec_bench/question.jsonl" \
    --num-prompts -1          # -1 表示运行全部数据

# 只运行特定类别（如 summarization）
vllm bench serve ... --spec-bench-category "summarization"
```

可用类别：`writing, roleplay, reasoning, math, coding, extraction, stem, humanities, translation, summarization, qa, math_reasoning, rag`

#### 4. SPEED-Bench：NVIDIA 的投机解码统一评测集

**数据集特点**：面向投机解码的统一、多样化数据集：
- **Qualitative split**：测量**接受率（acceptance rate）和接受长度（accept length）**——直接衡量投机解码猜得准不准
- **Throughput splits**：测量吞吐，按输入序列长度分 5 档：**1k / 2k / 8k / 16k / 32k**

> ⚠️ 该数据集受 NVIDIA Evaluation Dataset License 约束，使用前需确认许可是否适用；`prepare.py` 会自动从各源数据集抓取数据。

**准备数据**（一行命令）：

```bash
curl -LsSf https://raw.githubusercontent.com/NVIDIA-NeMo/Skills/refs/heads/main/nemo_skills/dataset/speed-bench/prepare.py | python3 -
```

可选参数：
- `--config`：只下载子集（`qualitative`、`throughput_1k/2k/8k/16k/32k`），默认全部
- `--output_dir`：指定下载目录，默认当前目录

**启动投机解码服务**（这里用 EAGLE3 方法 + 独立 draft 模型，区别于 ngram）：

```bash
vllm serve meta-llama/Llama-3.3-70B-Instruct \
    --speculative-config $'{"method": "eagle3",
    "num_speculative_tokens": 3,
    "model": "nvidia/Llama-3.3-70B-Instruct-Eagle3"}'
```

**运行 Qualitative split**（全部类别，或指定类别如 multilingual）：

```bash
vllm bench serve \
    --model meta-llama/Llama-3.3-70B-Instruct \
    --dataset-name speed_bench \
    --dataset-path "<YOUR_DOWNLOADED_PATH>/data/speed_bench" \
    --num-prompts -1 \
    [--speed-bench-category "multilingual"]
```

可用类别：`writing, roleplay, reasoning, math, coding, stem, humanities, multilingual, summarization, qa, rag`

**运行 Throughput split**（以 2k ISL 为例）：

```bash
vllm bench serve \
    --model meta-llama/Llama-3.3-70B-Instruct \
    --dataset-name speed_bench \
    --speed-bench-dataset-subset throughput_2k \
    --dataset-path "<YOUR_DOWNLOADED_PATH>/data/speed_bench/" \
    --num-prompts -1
```

Throughput split 可用类别：`high_entropy, mixed, low_entropy`：
- **high_entropy**：非结构化数据（如创意写作）——draft 难猜，投机解码收益低
- **low_entropy**：结构化数据（如代码）——draft 易猜，投机解码收益高

#### 投机解码评测小结

| 数据集 | 投机方法示例 | 关注指标 |
|---|---|---|
| InstructCoder | ngram | 代码编辑场景的加速效果 |
| Spec Bench | ngram | 13 类任务全面评测 |
| SPEED-Bench | EAGLE3（draft 模型） | 接受率/接受长度 + 各长度档吞吐 + 熵分层 |

---

#### 5. BFCL：工具调用（Tool-Calling）压测

**Berkeley Function Calling Leaderboard (BFCL)** 数据集用于在**真实工具调用流量**下测量服务延迟与吞吐：

- 每个请求携带**逐样本的 tools schema 和聊天历史**
- 服务端必须暴露 `/v1/chat/completions` 且启用 **auto-tool-choice parser**
- 压测客户端固定使用 `openai-chat` backend

**示例（gpt-oss-20b）**：

```bash
# 服务端：启用工具解析器
vllm serve openai/gpt-oss-20b \
    --enable-auto-tool-choice \
    --tool-call-parser openai \
    --reasoning-parser openai_gptoss

# 客户端
vllm bench serve \
    --backend openai-chat \
    --endpoint /v1/chat/completions \
    --model openai/gpt-oss-20b \
    --dataset-name hf \
    --dataset-path gorilla-llm/Berkeley-Function-Calling-Leaderboard \
    --bfcl-categories simple,live_simple,multiple \
    --num-prompts 200
```

**类别选择（`--bfcl-categories`）**：
- 逗号分隔的 BFCL v3 类别名（去掉 `BFCL_v3_` 前缀和 `.json` 后缀）
- 默认值：`simple,live_simple,multiple`
- 其他支持的单轮类别：`parallel, live_parallel, parallel_multiple, live_parallel_multiple, irrelevance, live_irrelevance, live_relevance, java, javascript, rest`
- **多轮（multi-turn）类别暂不支持**

**实现细节**：数据集类会对 BFCL 松散的 JSON Schema 方言做归一化（`dict→object`、`float→number`、`tuple→array`、`any→string`），以便现代 grammar 后端能接受转换后的工具定义。

---

### 进阶用法：采样参数 / Ramp-Up / 探测请求

#### 1. 自定义采样参数

使用 OpenAI 兼容 backend 时可指定可选采样参数：

```bash
vllm bench serve \
  --backend vllm \
  --model NousResearch/Hermes-3-Llama-3.1-8B \
  --endpoint /v1/completions \
  --dataset-name sharegpt \
  --dataset-path <your data path>/ShareGPT_V3_unfiltered_cleaned_split.json \
  --top-k 10 \
  --top-p 0.9 \
  --temperature 0.5 \
  --num-prompts 10
```

#### 2. Ramp-Up：渐增请求速率

支持在压测过程中**逐步提升请求速率**，用于压力测试或在给定延迟预算下**寻找服务器可承受的最大吞吐**。

两种策略：
- **`linear`**：请求速率从起始值**线性**增长到结束值
- **`exponential`**：请求速率**指数**增长

控制参数：
- `--ramp-up-strategy`：策略（`linear` / `exponential`）
- `--ramp-up-start-rps`：压测开始时的请求速率
- `--ramp-up-end-rps`：压测结束时的请求速率

#### 3. Probe Requests（探测请求）：测量负载干扰

**用途**：在主负载之外发送少量独立的"探测"请求，测量主负载对共享同一服务器的**无关流量的影响**。典型例子：几个带大图的请求在做多模态预处理时占住前端，导致并发的轻量请求被卡住。

**机制**：
- `--probe-request-rate` 设为正值（单位 req/s），即以该速率发送**单 token、纯文本**的探测请求
- 探测请求**不受 `--max-concurrency` 限制**
- 其延迟**单独上报**——探测请求的分位数直接反映主负载对无关请求造成的**干扰程度**

**示例**（大图多模态负载 + 高频探测）：

```bash
vllm bench serve \
    --model Qwen/Qwen2.5-VL-3B-Instruct \
    --backend openai-chat \
    --endpoint /v1/chat/completions \
    --dataset-name random-mm \
    --random-mm-bucket-config '{(2048, 2048, 1): 1.0}' \   # 全部请求使用 2048x2048 的 1 张图
    --request-rate 4 \
    --probe-request-rate 20
```

---

### 负载模式配置（Load Pattern Configuration）

`vllm bench serve` 通过三个关键参数控制请求生成与并发行为，模拟真实负载：

#### 三个核心参数

| 参数 | 作用 | 默认值 |
|---|---|---|
| `--request-rate` | 目标请求生成速率（req/s）。设为 `inf` 测最大吞吐；设为有限值则做受控负载模拟 | `inf`（所有请求立即发出） |
| `--burstiness` | 用 Gamma 分布控制流量波动性（>0）。**值越小越突发，值越大越均匀** | `1.0`（天然泊松流量） |
| `--max-concurrency` | 限制并发在途请求数，模拟背压（如负载均衡器/网关的并发上限）；不设则无限制 | `None`（无限制） |

**参数联动规则**：
- `--burstiness` 只在 `--request-rate` 为有限值时生效
- 设了 `--max-concurrency` 时，建议把 `client_queue_time` 加入 `--percentile-metrics`，以报告请求在客户端并发限制处排队等待的时间
- 有限 `--request-rate` 下，`e2el_including_client_queue` 报告"调度相对"的端到端延迟；`--request-rate=inf` 时不报告（所有请求在压测开始时同时到达）

#### burstiness 的数学含义

Gamma 分布的形状参数（shape）= burstiness 值，变异系数（CV）= 1/√burstiness：

| burstiness | CV | 流量特征 | 适用场景 |
|---|---|---|---|
| 0.1 | ≈ 3.16 | 高度突发 | 压力测试 |
| 1.0 | 1.0 | 天然泊松 | 真实模拟 |
| 5.0 | ≈ 0.45 | 均匀间隔 | 受控负载测试 |

#### 按使用场景的推荐配置

| 使用场景 | burstiness | request-rate | max-concurrency | 说明 |
|---|---|---|---|---|
| **最大吞吐** | N/A | 无限 | 有限 | **最常用**：模拟"用户无限需求 + 负载均衡器限并发" |
| 真实测试 | 1.0 | 中等 (5-20) | 无限 | 天然泊松流量，测基线性能 |
| 压力测试 | 0.1-0.5 | 高 (20-100) | 无限 | 突发模式，考验韧性 |
| 延迟画像 | 2.0-5.0 | 低 (1-10) | 无限 | 均匀负载，时序分析一致性好 |
| 容量规划 | 1.0 | 可变 | 有限 | 带真实约束测资源上限 |
| SLA 验证 | 1.0 | 目标速率 | SLA 上限 | 类生产约束的合规测试 |

#### 最大吞吐模式详解（生产压测最常用）

`--request-rate=inf --max-concurrency=<limit>` 之所以是最常用配置，因为它模拟真实部署架构：

1. 用户尽可能快地发请求（无限速率）
2. 负载均衡器/API 网关控制最大并发连接数
3. 系统运行在并发上限处，**暴露真实吞吐容量**
4. `--burstiness` 无效（速率为无限时不控制请求到达时间）

该模式用于确定生产负载均衡器的**最优并发配置**。

#### 结合 KV Cache 指标做容量规划

vLLM 启动时会报告 KV cache 配置，直接影响负载测试参数：

```
GPU KV cache size: 15,728,640 tokens
Maximum concurrency for 8,192 tokens per request: 1920
```

- **GPU KV cache size**：所有并发请求合计可缓存的 token 总量
- **Maximum concurrency**：给定 `max_model_len` 下的理论最大并发数
- **计算公式**：`max_concurrency = kv_cache_size / max_model_len`

应用方式：
- **容量规划**：`--max-concurrency` 设为报告值的 **80-90%**，测试真实资源约束
- **SLA 验证**：直接用报告的最大并发数作为 SLA 上限，使合规测试匹配生产容量
- **真实测试**：接近理论上限时监控内存用量，了解可持续的请求速率
- **速率估算**：用 KV cache 大小估算特定负载/序列长度下的可持续请求速率

---

## Offline Throughput Benchmark（离线吞吐测试）

离线测试不启动 HTTP 服务，直接调用 vLLM 引擎（`vllm bench throughput`），省去网络开销，适合测引擎本身的吞吐上限。

### 1. 基本示例（Sonnet 数据集）

```bash
vllm bench throughput \
  --model NousResearch/Hermes-3-Llama-3.1-8B \
  --dataset-name sonnet \
  --dataset-path vllm/benchmarks/sonnet.txt \
  --num-prompts 10
```

输出：

```
Throughput: 7.15 requests/s, 4656.00 total tokens/s, 1072.15 output tokens/s
Total num prompt tokens:  5014
Total num output tokens:  1500
```

### 2. VisionArena：VLM 离线测试

```bash
vllm bench throughput \
  --model Qwen/Qwen2-VL-7B-Instruct \
  --backend vllm-chat \                 # 离线模式用 vllm-chat backend（对应在线模式的 openai-chat）
  --dataset-name hf \
  --dataset-path lmarena-ai/VisionArena-Chat \
  --num-prompts 1000 \
  --hf-split train
```

输出（注意：**prompt token 数现在包含图像 token**）：

```
Throughput: 2.55 requests/s, 4036.92 total tokens/s, 326.90 output tokens/s
Total num prompt tokens:  14527        # 图像也计入 prompt tokens
Total num output tokens:  1280
```

### 3. InstructCoder：投机解码离线测试

```bash
VLLM_WORKER_MULTIPROC_METHOD=spawn \
vllm bench throughput \
    --dataset-name=hf \
    --dataset-path=likaixin/InstructCoder \
    --model=meta-llama/Meta-Llama-3-8B-Instruct \
    --input-len=1000 \
    --output-len=100 \
    --num-prompts=2048 \
    --async-engine \                   # 使用异步引擎，更接近在线服务行为
    --speculative-config $'{"method": "ngram",
    "num_speculative_tokens": 5, "prompt_lookup_max": 5,
    "prompt_lookup_min": 2}'
```
```
Throughput: 104.77 requests/s, 23836.22 total tokens/s, 10477.10 output tokens/s
Total num prompt tokens:  261136
Total num output tokens:  204800
```

**要点**：
- `--async-engine`：离线测试默认可能走同步路径，加此参数用异步引擎调度（可配合投机解码等高级特性）
- `VLLM_WORKER_MULTIPROC_METHOD=spawn`：多进程方式设为 spawn（投机解码/多 GPU 场景需要）
- `--input-len` / `--output-len`：直接指定输入/输出长度，可覆盖/截断数据集样本
- 离线模式同样支持 `--speculative-config`

### 4. random-mm：合成多模态数据集（离线）

无需外部数据集即可生成合成多模态输入做吞吐测试。**注意必须用 `--backend vllm-chat`，图像 token 才能被正确计数**。

```bash
vllm bench throughput \
  --model Qwen/Qwen2-VL-7B-Instruct \
  --backend vllm-chat \
  --dataset-name random-mm \
  --num-prompts 100 \
  --random-input-len 300 \                # 文本输入长度
  --random-output-len 40 \                # 输出长度
  --random-mm-base-items-per-request 2 \  # 每请求基础媒体条数
  --random-mm-limit-mm-per-prompt '{"image": 3, "video": 0}' \  # 每请求媒体上限
  --random-mm-bucket-config '{(256, 256, 1): 0.7, (720, 1280, 1): 0.3}'
```

**关键参数**：
- `--random-mm-bucket-config`：按 `(宽, 高, 张数)` 元组定义图像尺寸桶及占比——本例 70% 请求用 256×256 小图，30% 用 720×1280 大图，可精确模拟真实尺寸分布
- `--random-mm-base-items-per-request` + `--random-mm-limit-mm-per-prompt`：控制每请求媒体数量的基准值与上限

## 在线 vs 离线对比

| | `vllm bench serve` | `vllm bench throughput` |
|---|---|---|
| 路径 | HTTP 请求（OpenAI API） | 直接调用引擎 |
| 测量对象 | 端到端（含网络、前端预处理） | 引擎本身吞吐 |
| 延迟指标 | TTFT/ITL/TPOT 完整报告 | 仅吞吐 |
| backend | `vllm` / `openai-chat` | `vllm` / `vllm-chat` |
| 用途 | 生产模拟、SLO 验证 | 快速测引擎上限、算法对比 |

---

## 结构化输出压测（Structured Output Benchmark）

测试结构化输出生成（JSON / grammar / regex）的性能——结构化输出会启用 grammar 约束解码，对性能影响显著，值得单独压测。

**服务端**：

```bash
vllm serve NousResearch/Hermes-3-Llama-3.1-8B
```

**客户端**：使用专用脚本 `benchmarks/benchmark_serving_structured_output.py`（尚未完全并入 `vllm bench`）：

```bash
# 1. JSON Schema
python3 benchmarks/benchmark_serving_structured_output.py \
  --backend vllm \
  --model NousResearch/Hermes-3-Llama-3.1-8B \
  --dataset json \
  --structured-output-ratio 1.0 \    # 结构化输出请求占比（1.0 = 全部）
  --request-rate 10 \
  --num-prompts 1000

# 2. Grammar（语法规则生成）
python3 benchmarks/benchmark_serving_structured_output.py ... \
  --dataset grammar \
  --structure-type grammar \
  --request-rate 10 \
  --num-prompts 1000

# 3. Regex（正则约束）
python3 benchmarks/benchmark_serving_structured_output.py ... \
  --dataset regex \
  --request-rate 10 \
  --num-prompts 1000

# 4. Choice（枚举选项约束）
python3 benchmarks/benchmark_serving_structured_output.py ... \
  --dataset choice \
  --request-rate 10 \
  --num-prompts 1000

# 5. XGrammar Benchmark 数据集（XGrammar 官方测试集）
python3 benchmarks/benchmark_serving_structured_output.py ... \
  --dataset xgrammar_bench \
  --request-rate 10 \
  --num-prompts 1000
```

**要点**：
- `--structured-output-ratio`：控制带结构化约束的请求占比，可模拟"部分请求需要 JSON"的真实混合负载
- 数据集类型：`json` / `grammar` / `regex` / `choice` / `xgrammar_bench`
- 结构化输出因 grammar 编译和逐 token 约束，TTFT 和 TPOT 通常明显高于普通生成，是生产 JSON 模式必须评估的开销

---

## 长文档问答基准测试（Long Document QA Benchmark）

测试**长文档问答 + prefix caching** 的性能——多个问题共享同一长文档前缀，是前缀缓存收益最典型的场景。

### 基本测试

```bash
python3 benchmarks/benchmark_long_document_qa_throughput.py \
  --model meta-llama/Llama-2-7b-chat-hf \
  --enable-prefix-caching \
  --num-documents 16 \        # 文档数量
  --document-length 2000 \    # 每篇文档长度（token）
  --output-len 50 \
  --repeat-count 5             # 每个问题重复次数
```

### 三种重复模式（--repeat-mode）

| 模式 | 行为 | 特点 |
|---|---|---|
| `random`（默认） | 随机打乱 prompt 顺序 | 模拟真实乱序流量，缓存命中不连续 |
| `tile` | 整个 prompt 列表按序重复 | 一轮全部问完再重复下一轮 |
| `interleave` | 每个问题连续重复 | 同一问题紧挨着重复，缓存命中率最高 |

```bash
# random 模式（默认）
python3 benchmarks/benchmark_long_document_qa_throughput.py ... \
  --num-documents 8 --document-length 3000 --repeat-count 3 --repeat-mode random

# tile 模式
python3 benchmarks/benchmark_long_document_qa_throughput.py ... \
  --num-documents 8 --document-length 3000 --repeat-count 3 --repeat-mode tile

# interleave 模式
python3 benchmarks/benchmark_long_document_qa_throughput.py ... \
  --num-documents 8 --document-length 3000 --repeat-count 3 --repeat-mode interleave
```

**要点**：该脚本的核心负载是"长文档（shared prefix）+ 多个问题（不同后缀）"，通过对比不同 repeat-mode 和开/关 `--enable-prefix-caching` 可以量化前缀缓存对长上下文场景的收益。

## Prefix Caching 基准测试

测试自动前缀缓存（automatic prefix caching）的效率。

### 1. 固定 Prompt 测试（专用脚本）

```bash
python3 benchmarks/benchmark_prefix_caching.py \
  --model meta-llama/Llama-2-7b-chat-hf \
  --enable-prefix-caching \
  --num-prompts 1 \
  --repeat-count 100 \            # 同一 prompt 重复 100 次
  --input-length-range 128:256    # 输入长度随机范围
```

思路：1 个 prompt 重复 100 次，第二次起应全部命中缓存，可对比开启/关闭 prefix caching 的吞吐差异。

### 2. ShareGPT 数据集测试

```bash
python3 benchmarks/benchmark_prefix_caching.py \
  --model meta-llama/Llama-2-7b-chat-hf \
  --dataset-path /path/ShareGPT_V3_unfiltered_cleaned_split.json \
  --enable-prefix-caching \
  --num-prompts 20 \
  --repeat-count 5 \              # 每条 prompt 重复 5 次
  --input-length-range 128:256
```

思路：真实对话数据 + 重复，模拟多轮会话/共享系统提示词的场景。

### 3. Prefix Repetition 数据集（在线压测，已并入 vllm bench）

```bash
vllm bench serve \
  --backend openai \
  --model meta-llama/Llama-2-7b-chat-hf \
  --dataset-name prefix_repetition \
  --num-prompts 100 \
  --prefix-repetition-prefix-len 512 \      # 共享前缀长度
  --prefix-repetition-suffix-len 128 \      # 每请求唯一后缀长度
  --prefix-repetition-num-prefixes 5 \      # 共 5 个不同的前缀
  --prefix-repetition-output-len 128
```

**参数含义**：100 个请求分给 5 个 512-token 的共享前缀，每个请求追加 128-token 唯一后缀——精确构造可控比例的缓存命中负载（此处命中率约为 512/640 = 80% 的输入可命中）。

**两种路径对比**：
- `benchmarks/benchmark_prefix_caching.py`：离线脚本，直接对比开/关缓存的差异
- `--dataset-name prefix_repetition`（在线）：可在 HTTP 端到端路径上，用可控的缓存命中模式压测

---

## 回放带时间戳的 Trace（Replay Timed Traces）

**用途**：回放带真实时间戳的请求 trace（如生产环境采集的流量日志），按原始到达时间重现负载——比合成负载更真实的压测方式。

### 示例：MoonshotAI（Mooncake）trace 回放

**启动服务**：

```bash
vllm serve Qwen/Qwen3.5-2B --host 127.0.0.1 --port 8000
```

**下载示例 trace 并压测**：

```bash
# curl -L -o conversation_trace.jsonl \
#   https://raw.githubusercontent.com/kvcache-ai/Mooncake/main/FAST25-release/traces/conversation_trace.jsonl

vllm bench serve \
  --model Qwen/Qwen3.5-2B \
  --dataset-name=timed_trace \
  --num-prompts 100 \
  --host 127.0.0.1 --port 8000 \
  --dataset-path ./conversation_trace.jsonl \
  --ignore-eos \
  --self-timed \
  --timed-trace-chunk-hash-size 512 \
  --timed-trace-sec-multiplier 0.001
```

效果：按 trace 文件中的原始时间戳回放前 100 行请求。

**参数说明**：
- `--dataset-name=timed_trace`：使用 trace 回放数据集
- `--self-timed`：按 trace 自带的时间戳调度请求到达（而非固定速率）
- `--ignore-eos`：忽略 EOS，让输出达到固定长度（避免输出长度不可控影响对比）
- `--timed-trace-chunk-hash-size 512`：trace 块的哈希分块大小（影响 prefix cache 命中模拟粒度）
- `--timed-trace-sec-multiplier 0.001`：时间倍率（此例将毫秒时间戳换算为秒，即 0.001s/ms）；也可用于压缩/拉伸回放时间

---

## Hashing 基准测试

`benchmarks/` 下两个独立脚本（无需启动服务器），用于对比 prefix caching 所用的哈希算法，帮助在生产启用前缀缓存前做选型。

### 1. `benchmark_hash.py`：微基准

测量三种实现对代表性 `(bytes, tuple[int])` 负载的**单次调用延迟**：

```bash
python benchmarks/benchmark_hash.py --iterations 20000 --seed 42
```

### 2. `benchmark_prefix_block_hash.py`：端到端块哈希基准

运行完整的 prefix-cache 哈希流水线（`hash_block_tokens`），处理大量伪造 block 并报告**吞吐**：

```bash
python benchmarks/benchmark_prefix_block_hash.py --num-blocks 20000 --block-size 32 --trials 5
```

### 支持的算法

`sha256`、`sha256_cbor`、`xxhash`、`xxhash_cbor`。可选依赖需手动安装：

```bash
uv pip install xxhash cbor2
```

若某算法依赖缺失，脚本会跳过该算法继续运行。

---

## 请求优先级基准测试（Request Prioritization Benchmark）

测试 vLLM **请求优先级调度**（`priority` scheduling policy）的性能。

### 基本测试

```bash
python3 benchmarks/benchmark_prioritization.py \
  --model meta-llama/Llama-2-7b-chat-hf \
  --input-len 128 \
  --output-len 64 \
  --num-prompts 100 \
  --scheduling-policy priority
```

### 每 Prompt 多序列

```bash
python3 benchmarks/benchmark_prioritization.py \
  --model meta-llama/Llama-2-7b-chat-hf \
  --input-len 128 \
  --output-len 64 \
  --num-prompts 100 \
  --scheduling-policy priority \
  --n 2        # 每个请求生成 2 条序列（对应 OpenAI 的 n 参数）
```

**要点**：服务端需以 `--scheduling-policy priority` 运行对应调度策略；此基准用于验证高优先级请求是否获得更低的延迟。优先级调度与 FCFS（默认）的差异在混合优先级负载下最明显。

## 多模态压测（Multi-Modal Benchmark）

### 1. 图像（ShareGPT4V，真实数据）

```bash
# 服务端：允许每请求 1 张图，开放本地媒体路径
vllm serve Qwen/Qwen2.5-VL-7B-Instruct \
  --dtype bfloat16 \
  --limit-mm-per-prompt '{"image": 1}' \
  --allowed-local-media-path /path/to/sharegpt4v/images

# 客户端
vllm bench serve \
  --backend openai-chat \
  --model Qwen/Qwen2.5-VL-7B-Instruct \
  --dataset-name sharegpt \
  --dataset-path /path/to/ShareGPT4V/sharegpt4v_instruct_gpt4-vision_cap100k.json \
  --num-prompts 100 \
  --save-result --result-dir ~/vllm_benchmark_results --save-detailed \
  --endpoint /v1/chat/completions
```

### 2. 视频（ShareGPT4Video，真实数据）

与图像同理：服务端 `--limit-mm-per-prompt '{"video": 1}'` + 视频媒体路径；客户端用 ShareGPT4Video 的混合 jsonl 数据集，其余参数一致。

### 3. random-mm：合成图像压测（无外部数据集）

**backend 选择**：
- 在线压测：`--backend openai-chat` + `/v1/chat/completions`
- 离线压测：`--backend vllm-chat`

**服务端示例**：

```bash
vllm serve Qwen/Qwen2.5-VL-3B-Instruct \
  --dtype bfloat16 \
  --max-model-len 16384 \
  --limit-mm-per-prompt '{"image": 3, "video": 0}' \
  --mm-processor-kwargs max_pixels=1003520
```

**压测示例 1**：固定数量 + 单一分辨率 + 固定输出长度：

```bash
vllm bench serve \
  --backend openai-chat \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --endpoint /v1/chat/completions \
  --dataset-name random-mm \
  --num-prompts 100 \
  --max-concurrency 10 \
  --random-prefix-len 25 \
  --random-input-len 300 \
  --random-output-len 40 \
  --random-range-ratio 0.2 \
  --random-mm-base-items-per-request 2 \
  --random-mm-limit-mm-per-prompt '{"image": 3, "video": 0}' \
  --random-mm-bucket-config '{(224, 224, 1): 1.0}' \
  --request-rate inf \
  --ignore-eos \
  --seed 42
```

> 推荐加 `--ignore-eos` 模拟真实响应长度（否则模型可能生成极短输出），输出长度由 `--random-output-len` 控制。

**示例 2**：变化每请求媒体数量 + 混合分辨率桶：

```bash
  --random-mm-base-items-per-request 2 \
  --random-mm-num-mm-items-range-ratio 0.5 \
  --random-mm-limit-mm-per-prompt '{"image": 4, "video": 0}' \
  --random-mm-bucket-config '{(256, 256, 1): 0.7, (720, 1280, 1): 0.3}'
```

#### random-mm 参数详解

| 参数 | 含义 |
|---|---|
| `--random-mm-base-items-per-request` | 每请求多模态条目的基准数量 |
| `--random-mm-num-mm-items-range-ratio` | 条目数量在 `[floor(n·(1−r)), ceil(n·(1+r))]` 闭区间内均匀变化；r=0 固定，r=1 允许 0 条 |
| `--random-mm-limit-mm-per-prompt` | 每模态硬上限，如 `'{"image": 3, "video": 0}'` |
| `--random-mm-bucket-config` | `(H, W, T) → 概率` 字典；概率为 0 的项移除，其余归一化。**T=1 表示图像，T>1 表示视频（视频采样暂不支持）** |

#### 采样行为细节

1. 先由基准数量 + range-ratio 均匀采样出每请求条目数 k，再 clamp 到各模态上限之和
2. 每个条目按归一化概率抽取一个桶 (H, W, T)，并跟踪各模态已添加数量
3. 若某模态达到上限，该模态的所有桶被排除、剩余概率重新归一化（属边界行为；可用大上限避免，但过大可能与引擎的 `--limit-mm-per-prompt` 冲突报错）
4. **若基准数量在给定上限下无法满足，工具直接报错而非静默截断**
5. 生成的请求为 OpenAI Chat 格式：prompt 保持文本，多模态内容通过 `multi_modal_data` 附加

---

## 多模态处理器基准测试（MM Processor Benchmark）

**`vllm bench mm-processor`**：测量多模态输入处理流水线**各阶段延迟**（含 encoder 前向传播），用于剖析 VLM 的**预处理瓶颈**。

### 测量的阶段

| 阶段字段 | 说明 |
|---|---|
| `get_mm_hashes_secs` | 多模态输入哈希耗时 |
| `get_cache_missing_items_secs` | 处理器缓存查找耗时 |
| `apply_hf_processor_secs` | HuggingFace processor 耗时（通常是主要瓶颈） |
| `merge_mm_kwargs_secs` | 合并多模态 kwargs 耗时 |
| `apply_prompt_updates_secs` | 更新 prompt tokens 耗时 |
| `preprocessor_total_secs` | 预处理总耗时 |
| `encoder_forward_secs` | encoder 模型前向传播耗时 |
| `num_encoder_calls` | 每请求 encoder 调用次数 |

另外还报告每请求的端到端延迟（TTFT + decode）。

### 示例

```bash
# 1. 合成数据（random-mm）
vllm bench mm-processor \
  --model Qwen/Qwen2-VL-7B-Instruct \
  --dataset-name random-mm \
  --num-prompts 50 \
  --random-input-len 300 --random-output-len 40 \
  --random-mm-base-items-per-request 2 \
  --random-mm-limit-mm-per-prompt '{"image": 3, "video": 0}' \
  --random-mm-bucket-config '{(256, 256, 1): 0.7, (720, 1280, 1): 0.3}'

# 2. HuggingFace 数据集
vllm bench mm-processor \
  --model Qwen/Qwen2-VL-7B-Instruct \
  --dataset-name hf \
  --dataset-path lmarena-ai/VisionArena-Chat \
  --hf-split train \
  --num-prompts 100

# 3. 预热 + 自定义分位数 + JSON 输出
vllm bench mm-processor \
  --model Qwen/Qwen2-VL-7B-Instruct \
  --dataset-name random-mm \
  --num-prompts 200 \
  --num-warmups 5 \
  --random-input-len 300 --random-output-len 40 \
  --random-mm-base-items-per-request 1 \
  --metric-percentiles 50,90,95,99 \
  --output-json results.json
```

**参数要点**：`--num-warmups` 预热（排除首次运行的编译/加载影响）、`--metric-percentiles` 选择报告分位数（默认 p99）、`--output-json` 保存结果。

---

## Embedding 模型压测

压测 embedding（pooling）类模型时，端点与 backend 都与生成式模型不同：

### 1. 纯文本 Embedding

- `--backend openai-embeddings` + `--endpoint /v1/embeddings`（Embeddings API，而非 completions）

```bash
# 服务端
vllm serve jinaai/jina-embeddings-v3 --trust-remote-code

# 客户端（ShareGPT 文本数据即可）
vllm bench serve \
  --model jinaai/jina-embeddings-v3 \
  --backend openai-embeddings \
  --endpoint /v1/embeddings \
  --dataset-name sharegpt \
  --dataset-path <your data path>/ShareGPT_V3_unfiltered_cleaned_split.json
```

### 2. 多模态 Embedding

backend 按模型选择：

| 模型 | backend |
|---|---|
| CLIP | `--backend openai-embeddings-clip` |
| VLM2Vec | `--backend openai-embeddings-vlm2vec` |
| 其他模型 | 需自行在 `vllm/benchmarks/lib/endpoint_request_func.py` 中添加实现以匹配指令格式 |

**CLIP 示例**：

```bash
vllm serve openai/clip-vit-base-patch32

# 文本数据（ShareGPT）
vllm bench serve \
  --model openai/clip-vit-base-patch32 \
  --backend openai-embeddings-clip \
  --endpoint /v1/embeddings \
  --dataset-name sharegpt \
  --dataset-path <...>/ShareGPT_V3_unfiltered_cleaned_split.json

# 图文数据（VisionArena）
vllm bench serve \
  --model openai/clip-vit-base-patch32 \
  --backend openai-embeddings-clip \
  --endpoint /v1/embeddings \
  --dataset-name hf \
  --dataset-path lmarena-ai/VisionArena-Chat
```

**VLM2Vec 示例**（注意服务端需要 pooling runner + 专用 chat template）：

```bash
vllm serve TIGER-Lab/VLM2Vec-Full --runner pooling \
  --trust-remote-code \
  --chat-template examples/pooling/embed/template/vlm2vec_phi3v.jinja

vllm bench serve \
  --model TIGER-Lab/VLM2Vec-Full \
  --backend openai-embeddings-vlm2vec \
  --endpoint /v1/embeddings \
  --dataset-name sharegpt \
  --dataset-path <...>/ShareGPT_V3_unfiltered_cleaned_split.json
```

**要点小结**：embedding 压测三件套 = `--backend openai-embeddings[-clip|-vlm2vec]` + `--endpoint /v1/embeddings` + 文本或多模态数据集；VLM2Vec 这类模型服务端还要 `--runner pooling` 和专用 chat template。

---

## Reranker 压测

压测 rerank 模型：`--backend vllm-rerank` + `--endpoint /v1/rerank`（Reranker API）。目前唯一支持的数据集是 `--dataset-name random-rerank`。

```bash
# 服务端
vllm serve BAAI/bge-reranker-v2-m3

# 客户端
vllm bench serve \
  --model BAAI/bge-reranker-v2-m3 \
  --backend vllm-rerank \
  --endpoint /v1/rerank \
  --dataset-name random-rerank \
  --tokenizer BAAI/bge-reranker-v2-m3 \
  --random-input-len 512 \
  --num-prompts 10 \
  --random-batch-size 5
```

**请求构造方式**：生成 `num_prompts / random_batch_size` 个 rerank 请求，每个带 `random_batch_size` 个文档、每文档约 `random_input_len` token。上例 = 2 个请求 × 5 文档 × ~512 token。

**注意：用 embedding 模型跑 rerank 端点时**：
- `/v1/rerank` 对 embedding 模型也可用，此时需加 `--no_reranker`
- 这种情况下 query 会被服务端当作一条独立 prompt 处理，因此客户端实际发送 `random_batch_size - 1` 个文档来抵消 query 占用的位置；吞吐的 token 统计也做了相应调整

---

