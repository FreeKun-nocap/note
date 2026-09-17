#### 一、 名称解释

| 分支命名    | 说明        | 代码来源                                 | 代码去向                    | 特点                               |
| ------- | --------- | ------------------------------------ | ----------------------- | -------------------------------- |
| master  | 主分支       | 由 develop 和 hotfix 分支合并              | tag                     | 不允许直接修改代码，不存在 commmit 信息         |
| develop | 开发分支      | 由 master 分支创建、feature 分支合并、小部分开发人员代码 | 创建 release 和 feature 分支 | 不建议直接修改代码，feature 合并时的 commit 信息 |
| feature | 新功能分支     | 由 develop 分支创建、开发人员代码                |                         | 详细的 commit 信息                    |
| release | 预发布(测试)分支 | 由 develop 和 fix 合并，小部分开发人员 bug 修复代码  | 合并到 master 和 develop 分支 | 原则上创建后，不允许 develop 第二次合并         |
| hotfix  | 热更新分支     | 由 master 分支创建、开发人员 bug 修复代码          | 合并到 master 和 develop 分支 |                                  |
| fix     | 更新分支      | 由 release 创建、开发人员 bug 修复代码           | 合并到 release 分支          | 详细的 commit 信息                    |

#### 二、 流程介绍

##### 1. 开发流程

```mermaid
sequenceDiagram
    master->>develop: 创建分支
    develop->>feature: 创建分支
    feature->>develop: 合并分支
    develop->>release: 创建分支
    release->>fix: 创建分支
    fix->>release: 合并分支
    release->>master: 合并分支
    release->>develop: 合并分支
```

##### 2. 热更新流程

```mermaid
sequenceDiagram
    master->>hotfix: 创建分支
    hotfix->>master: 合并分支
    master->>develop: 合并分支
```

#### 三、tag

解释：为某个 commit 打标签，目的是记录某个 commmit 的历史状态
命名规范：v1.0(版本名称) + .1(tag编号) = v1.0.1
每一次 hotfix 合并，tag 编号+1，例：v1.0.2

#### 四、commit 规范

| 类型       | 说明                 |
| -------- | ------------------ |
| feat     | 新功能                |
| fix      | 修复 bug             |
| docs     | 修改文档               |
| style    | 格式                 |
| refactor | 重构                 |
| perf     | 性能测试代码             |
| test     | 测试用例               |
| chore    | 改变构建流程、或者增加依赖库、工具等 |

    标题行：50个字符以内，描述主要变更内容

    主体内容：更详细的说明文本。
    需要描述的信息包括:
    1. 原因
    2. 逻辑
    3. 是否存在副作用、风险?
