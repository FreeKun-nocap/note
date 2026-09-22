## 概述

vLLM 提供了全面的基准测试工具，用于性能测试与评估。

- **Benchmark CLI**：`vllm bench` CLI 工具及专用基准测试脚本，用于交互式性能测试。
- **Parameter Sweeps（参数扫描）**：自动针对多种配置运行 `vllm bench`，适用于优化与调参。
- **Performance Dashboard（性能看板）**：自动化 CI，在每次提交时发布基准测试结果。
- **Benchmark using vLLM Recipes**：使用 Recipe 转换工具，从 vLLM Recipes 生成用于基准测试的 `config.yaml` 和 `env.sh`。

---

## 生产环境基准测试推荐: GuideLLM

针对生产环境 vLLM 服务器的基准测试，官方推荐使用 **GuideLLM**。它是一个成熟的性能基准测试框架，具有以下特点：

- 提供实时进度更新（live progress updates）
- 自动生成测试报告
- 在数据集加载、请求格式化、负载模式（workload patterns）方面，比 `vllm bench serve` 更灵活

---

## 展开: GuideLLM 及其为何适合生产环境

### GuideLLM 是什么

GuideLLM（现已成为 vLLM 官方项目的一部分，仓库为 `vllm-project/guidellm`）是一个**面向 SLO 的 LLM 推理基准测试与评估工具**。它通过模拟与 OpenAI 兼容端点的端到端交互，评估语言模型在真实负载和配置下的表现。

### 为什么生产环境推荐 GuideLLM

1. **面向 SLO 的评估**：不仅测吞吐，还关注延迟分位数（TTFT、ITL、TPOT 等），可直接对照生产环境的 SLO 目标（如 "P99 TTFT < 500ms"）验证服务质量。
2. **更真实的负载模拟**：模拟真实的端到端交互模式（持续到达的请求流），比简单的固定并发压测更贴近生产流量。
3. **灵活性更强**（对比 `vllm bench serve`）：
   - 数据集加载：支持更多数据集类型与自定义数据
   - 请求格式化：支持多种请求 payload 格式（chat completions、completions 等）
   - 负载模式：支持恒定速率、泊松到达、并发数扫描等多种请求调度策略
4. **实时进度与自动报告**：压测过程中实时显示进度，结束后自动生成报告，便于生产验证与回归对比。
5. **生产部署支持**：有成熟的 Kubernetes / OpenShift 部署与压测实践文档。
6. **持续演进**：新版本（如 v0.7）已支持推理模型（reasoning）和 Agentic trace 的基准测试。

### 补充定位：何时用 vllm bench，何时用 GuideLLM

| 场景 | 推荐工具 |
|---|---|
| 快速、开箱即用的性能测试 / CI 回归 | `vllm bench` |
| 生产环境 SLO 验证、复杂负载模式、自定义数据集 | GuideLLM |

---
