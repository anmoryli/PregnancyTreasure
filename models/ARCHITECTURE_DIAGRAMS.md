# 架构图（顶层抽象 · 简化版）

以下均为**顶层抽象**，不展开脚本名、阈值、量化等实现细节；细节见 `TECHNICAL_DOC.md`。

---

## 图 1 · 系统总览（一条主链路）

```mermaid
flowchart LR
  U[用户] --> A[应用 / 入口]
  A --> G["API 网关 / 后端服务\n(可选)"]
  G --> L["微调后的大模型\n(LLM)"]
  L --> R[用户回复]

  subgraph KB[外部知识]
    V[(向量库 / RAG)]
  end

  L <-- 可选检索 --> V
```

---

## 图 2 · 四层抽象（输入—处理—数据—输出）

```mermaid
flowchart TB
  subgraph IN[输入层]
    U1[用户]
    U2[应用端]
  end

  subgraph PROC[处理层]
    P1[微调 LLM]
    P2[检索增强 RAG]
  end

  subgraph DATA[数据层]
    D1[训练数据]
    D2[向量知识库]
  end

  subgraph OUT[输出层]
    O1[回答]
    O2["评估 / 监控\n(可选)"]
  end

  U1 --> U2 --> P1
  P2 --> P1
  D1 -. 支撑训练 .-> P1
  D2 -. 支撑检索 .-> P2
  P1 --> O1
  P1 --> O2
```

---

## 图 3 · 微调流水线（线性）

```mermaid
flowchart LR
  A[原始数据] --> B[清洗后数据]
  B --> C{训练 / 处理}
  C --> D[微调模型]
  D --> E[评估]
  E --> F[部署 / 上线]
```

---

## 图 4 · 请求路径：带 RAG 与不带 RAG

```mermaid
flowchart TB
  Q[用户问题] --> E[应用]

  E --> C{需要查知识库?}

  C -->|是| R[(向量库)]
  R --> M[LLM 生成]
  C -->|否| M

  M --> A[回答]
```

---

## 图 5 · 运维侧（日志与存储）

```mermaid
flowchart LR
  APP[应用] --> LLM[LLM 服务]
  APP --> LOG[日志 / 审计]
  APP --> STORE["业务存储\n(可选)"]
  LLM --> MON["监控 / 指标\n(可选)"]
```

---

## 图 6 · 顶层组件关系（一图看清）

```mermaid
flowchart TB
  subgraph Client[客户端]
    user((用户))
  end

  subgraph Edge[接入]
    api[网关 / 后端]
  end

  subgraph Core[核心能力]
    llm[微调 LLM]
    rag[RAG + 向量库]
  end

  subgraph Ops[支撑]
    log[日志与存储]
  end

  user --> api --> llm
  api --> rag
  rag --> llm
  llm --> user
  api --> log
```

---

## 与仓库的粗略对应（选读）

| 抽象模块 | 在本项目中大致对应 |
|----------|-------------------|
| 应用 / 入口 | 终端脚本、未来可接 API |
| 微调 LLM | Phi-3 基座 + LoRA 权重 |
| RAG / 向量库 | Chroma + 嵌入模型 |
| 训练数据 / 微调 | `dataset/`、`LLaMA-Factory` |
| 日志 / 监控 | 可自行接入，当前以控制台为主 |
