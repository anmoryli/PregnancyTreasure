# 孕期宝——多模态情感记忆智能胎语时光系统智能知识引擎：RAG + 知识图谱融合架构技术白皮书

> **版本**: v2.0 | **更新日期**: 2026-04-12 | **适用系统**: 孕期宝——多模态情感记忆智能胎语时光系统 (YunQiBao) AI 孕期助手
>
> 本文档从系统工程视角，深入剖析孕期宝——多模态情感记忆智能胎语时光系统项目中**检索增强生成（RAG）**与**知识图谱（Knowledge Graph）**两大智能知识子系统的架构设计、核心算法、数据模型及融合策略。

---

## 目录

- [1. 引言与设计动机](#1-引言与设计动机)
- [2. 系统总体架构](#2-系统总体架构)
- [3. 数据层：多源异构数据统一建模](#3-数据层多源异构数据统一建模)
- [4. RAG 子系统：向量检索增强生成](#4-rag-子系统向量检索增强生成)
  - [4.1 数据写入流水线](#41-数据写入流水线)
  - [4.2 文本预处理与分块算法](#42-文本预处理与分块算法)
  - [4.3 向量化引擎](#43-向量化引擎)
  - [4.4 向量数据库：Milvus](#44-向量数据库milvus)
  - [4.5 嵌入任务队列：异步可靠性保障](#45-嵌入任务队列异步可靠性保障)
  - [4.6 检索引擎](#46-检索引擎)
  - [4.7 问题重写与意图识别](#47-问题重写与意图识别)
  - [4.8 上下文注入与智能图片追加](#48-上下文注入与智能图片追加)
  - [4.9 数据删除与同步一致性](#49-数据删除与同步一致性)
- [5. 知识图谱子系统：结构化知识推理](#5-知识图谱子系统结构化知识推理)
  - [5.1 图谱数据模型](#51-图谱数据模型)
  - [5.2 关系类型体系（27 种标准关系）](#52-关系类型体系27-种标准关系)
  - [5.3 存储引擎：Neo4j](#53-存储引擎neo4j)
  - [5.4 图操作模板：GraphTemplate](#54-图操作模板graphtemplate)
  - [5.5 服务层与条件加载策略](#55-服务层与条件加载策略)
  - [5.6 图算法：PageRank 与 Louvain](#56-图算法pagerank-与-louvain)
  - [5.7 AI 增强推理能力](#57-ai-增强推理能力)
  - [5.8 RESTful API 设计](#58-restful-api-设计)
- [6. RAG + 知识图谱融合策略](#6-rag--知识图谱融合策略)
  - [6.1 融合设计哲学](#61-融合设计哲学)
  - [6.2 融合架构模式](#62-融合架构模式)
  - [6.3 权限路由与相关性计算](#63-权限路由与相关性计算)
  - [6.4 知识增强检索流水线](#64-知识增强检索流水线)
- [7. 双系统协同写入机制](#7-双系统协同写入机制)
- [8. 性能优化与弹性设计](#8-性能优化与弹性设计)
- [9. 评估体系](#9-评估体系)
- [10. 部署架构](#10-部署架构)
- [附录 A：涉及的全部代码文件](#附录-a涉及的全部代码文件)
- [附录 B：关键配置参数](#附录-b关键配置参数)

---

## 1. 引言与设计动机

### 1.1 问题域分析

孕期宝——多模态情感记忆智能胎语时光系统是一款面向孕产妇及家庭的 AI 智能助手，其核心交互模式为**自然语言对话**。系统需要处理两类截然不同的知识需求：

| 知识类型 | 特征 | 示例 |
|---------|------|------|
| **非结构化知识** | 文本片段、用户记录、PDF 文档、图片描述，缺乏预定义模式 | "今天吃了菠菜和牛肉"的日记记录、产检报告 |
| **结构化知识** | 实体间关系、层级分类、因果推理链，具有明确的图结构 | "叶酸"与"神经管缺陷"之间的 PREVENTS 关系 |

传统单一知识方案无法同时高效处理这两种需求：

- **纯 RAG 方案**擅长语义匹配和模糊检索，但缺乏对实体关系的显式建模，无法回答"叶酸缺乏可能导致什么问题"这类需要关系推理的查询。
- **纯知识图谱方案**擅长关系查询和路径推理，但对非结构化文本的语义理解能力较弱，难以检索用户的自由文本记录。

### 1.2 融合架构的核心理念

孕期宝——多模态情感记忆智能胎语时光系统采用 **"向量负责相关性，图谱负责权限与关系"** 的双引擎融合架构：

```
┌─────────────────────────────────────────────────────────────────┐
│                    用户查询 (Natural Language Query)              │
└──────────────────────────┬──────────────────────────────────────┘
                           │
              ┌────────────┴────────────┐
              │    查询预处理 + 意图识别   │
              └────────────┬────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
    ┌────▼────┐     ┌─────▼─────┐     ┌─────▼─────┐
    │  Milvus  │     │   Neo4j   │     │   MySQL   │
    │ 向量检索  │     │ 图谱查询   │     │ 业务数据   │
    └────┬────┘     └─────┬─────┘     └─────┬─────┘
         │               │                 │
         │    ┌──────────┘                 │
         │    │  权限过滤 + 关系推理          │
         │    └──────────┐                 │
         │               │                 │
         └───────────────┼─────────────────┘
                         │
                ┌────────▼────────┐
                │  上下文融合组装   │
                └────────┬────────┘
                         │
                ┌────────▼────────┐
                │  LLM 生成回答    │
                └─────────────────┘
```

---

## 2. 系统总体架构

### 2.1 三层技术栈

系统采用 Java + Python + 专用数据库的三层分离架构：

```
┌─────────────────────────────────────────────────────────┐
│                    应用层 (Application Layer)              │
│  Spring Boot 3.2.2 + Java 17                            │
│  ├── AiController（AI 对话入口）                           │
│  ├── KnowledgeGraphController（图谱 REST API）             │
│  ├── EmbedTaskRunner（定时任务调度器）                      │
│  └── RagService（RAG HTTP 客户端）                         │
├─────────────────────────────────────────────────────────┤
│                    算法层 (Algorithm Layer)                │
│  Python FastAPI (port 8004)                              │
│  ├── 文本清洗 (clean_text)                                │
│  ├── 智能分块 (smart_chunk)                               │
│  ├── 向量化 (text-embedding-v3)                           │
│  ├── 查询重写 (qwen-plus)                                 │
│  └── 相似度检索 (cosine similarity + Milvus)              │
├─────────────────────────────────────────────────────────┤
│                    数据层 (Data Layer)                     │
│  ├── MySQL 8.0 ── 业务数据 + 嵌入任务队列                   │
│  ├── Milvus 2.x ── 向量索引 (1024-dim, IVF_FLAT)         │
│  └── Neo4j 5.x ── 知识图谱（条件加载，默认 OFF）             │
└─────────────────────────────────────────────────────────┘
```

### 2.2 组件通信协议

| 通信路径 | 协议 | 说明 |
|---------|------|------|
| 前端 → Spring Boot | HTTPS / REST | Next.js 通过 Nginx 反向代理访问后端 API |
| Spring Boot → Python RAG | HTTP REST | `RagService` 调用 `http://host:8004` 系列接口 |
| Spring Boot → Neo4j | Bolt Protocol | Neo4j Java Driver 直连，`GraphTemplate` 封装 Cypher |
| Spring Boot → Milvus | gRPC (via Python) | Milvus 由 Python 层直接操作，Java 层不直连 |
| Spring Boot → MySQL | JDBC / MyBatis | 业务数据持久化 + 嵌入任务队列表 |

---

## 3. 数据层：多源异构数据统一建模

### 3.1 数据来源分类

孕期宝——多模态情感记忆智能胎语时光系统的 RAG 系统从 5 种数据源提取知识：

| 数据源 | source 字段 | 描述 | 向量化内容 |
|--------|-----------|------|-----------|
| `memo` | 用户记录 | 用户主动创建的孕期日记、心情记录 | 记录文本内容 |
| `message` | 对话消息 | 用户与 AI 助手的对话历史 | 用户侧消息文本 |
| `pdf` | PDF 文档 | 上传的产检报告、育儿资料 | OCR/PDF 提取文本 |
| `image_desc` | 图片描述 | 上传图片的 AI 视觉描述 | 图片描述文本 |
| `knowledge_base` | 知识库 | 系统预置的孕期专业知识 (user_id=-1) | 知识条目文本 |

### 3.2 向量 Schema 设计

Milvus Collection 结构：

```
Collection: yunqi_embeddings
├── id            INT64 (PK, auto-id)
├── user_id       INT64 (用于权限隔离)
├── source        VARCHAR (数据来源类型)
├── source_id     VARCHAR (业务实体 ID)
├── text          VARCHAR (原始/清洗后文本)
├── chunk_text    VARCHAR (分块后文本)
├── embedding     FLOAT_VECTOR (1024-dim, text-embedding-v3)
├── created_at    INT64 (时间戳)
└── Index: IVF_FLAT (nlist=128, metric=COSINE)
```

### 3.3 数据隔离与权限模型

- **用户级隔离**：每个向量记录绑定 `user_id`，检索时过滤当前用户的数据
- **全局知识共享**：`knowledge_base` 类型的数据使用 `user_id = -1`，对全体用户可见
- **知识图谱权限**：通过 `CAN_VIEW`、`CAN_EDIT`、`BELONGS_TO_FAMILY` 等关系类型实现细粒度权限控制

---

## 4. RAG 子系统：向量检索增强生成

### 4.1 数据写入流水线

数据写入采用**异步任务队列**模式，确保写入可靠性：

```
用户操作 → 业务Service → RagService.embedAsync() → MySQL embed_task (PENDING)
                                                            │
                                               EmbedTaskRunner (@Scheduled 10s)
                                                            │
                                                   批量拉取 (batch=50)
                                                            │
                                                  ┌─────────┴─────────┐
                                                  │  Python RAG API    │
                                                  │  POST /embed       │
                                                  ├───────────────────┤
                                                  │  1. clean_text()   │
                                                  │  2. smart_chunk()  │
                                                  │  3. embed()        │
                                                  │  4. milvus.insert  │
                                                  └─────────┬─────────┘
                                                            │
                                               更新 embed_task → COMPLETED/FAILED
```

**关键设计**：
- 幂等性保证：`submitUpsert()` 通过 `(userId, source, sourceId)` 唯一约束去重
- 重试机制：最大重试 3 次，指数退避
- 状态机：PENDING → PROCESSING → COMPLETED / FAILED（可重新激活）

### 4.2 文本预处理与分块算法

#### 4.2.1 文本清洗（7 步流水线）

Python `clean_text()` 函数实现：

```python
def clean_text(text: str) -> str:
    # Step 1: Unicode 规范化 (NFKC)
    text = unicodedata.normalize('NFKC', text)

    # Step 2: 去除 URL 和邮箱（替换为语义标签）
    text = re.sub(URL_PATTERN, '[链接]', text)
    text = re.sub(EMAIL_PATTERN, '[邮箱]', text)

    # Step 3: HTML 标签剥离
    text = BeautifulSoup(text, 'html.parser').get_text()

    # Step 4: 多余空白压缩
    text = re.sub(r'\s+', ' ', text).strip()

    # Step 5: 特殊字符过滤（保留中文、英文、数字、常用标点）
    text = re.sub(r'[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\w\s.,;:!?\'\"()-]', '', text)

    # Step 6: 连续标点压缩
    text = re.sub(r'([。！？\.\?!])\1+', r'\1', text)

    # Step 7: 首尾空白截断
    text = text.strip()
    return text if len(text) >= 5 else ""
```

#### 4.2.2 智能分块算法

分块策略采用**滑动窗口 + 语义边界对齐**：

```python
def smart_chunk(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        # 语义边界对齐：优先在句号、换行等处切分
        if end < len(text):
            boundary = text.rfind('。', start, end)
            if boundary == -1:
                boundary = text.rfind('\n', start, end)
            if boundary > start + chunk_size * 0.3:
                end = boundary + 1

        chunks.append(text[start:end].strip())
        start = end - overlap  # 滑动窗口重叠

    return chunks
```

**参数设计**：
- `chunk_size = 500`：平衡检索粒度与上下文完整性
- `overlap = 100`：20% 重叠率，防止语义截断

### 4.3 向量化引擎

| 参数 | 值 | 说明 |
|------|-----|------|
| 模型 | `text-embedding-v3` | 阿里云 DashScope 旗舰嵌入模型 |
| 维度 | 1024 | 高维向量空间，提升语义区分度 |
| 归一化 | 余弦相似度 | 内置归一化，支持 COSINE 距离度量 |
| 批量 | 单次请求 | 逐文本嵌入（避免批量接口超时） |

### 4.4 向量数据库：Milvus

**索引配置**：

| 参数 | 值 | 说明 |
|------|-----|------|
| Collection | `yunqi_embeddings` | 向量集合名 |
| Index Type | `IVF_FLAT` | 倒排文件索引，平衡精度与速度 |
| nlist | 128 | 聚类中心数量 |
| Metric Type | `COSINE` | 余弦相似度 |
| nprobe | 16 | 查询时探测的聚类数 |

### 4.5 嵌入任务队列：异步可靠性保障

**任务实体** (`EmbedTask.java`)：

```
embed_task (MySQL Table)
├── id              BIGINT (PK, auto-increment)
├── user_id         BIGINT (用户 ID)
├── source          VARCHAR (memo | message | pdf | image_desc | knowledge_base)
├── source_id       VARCHAR (业务实体 ID)
├── action          VARCHAR (upsert | delete)
├── text_snapshot   TEXT (文本快照，用于重试)
├── status          VARCHAR (PENDING | PROCESSING | COMPLETED | FAILED)
├── retry_count     INT (当前重试次数)
├── max_retry       INT (最大重试次数, default=3)
├── error_msg       TEXT (失败原因)
├── created_at      DATETIME
└── updated_at      DATETIME
```

**调度器** (`EmbedTaskRunner.java`):
- `@Scheduled(fixedDelay = 10_000)`：每 10 秒执行一次
- 批量拉取：`LIMIT 50` 条 PENDING 任务
- 失败重试：重试次数 < max_retry 时自动重新激活为 PENDING
- HTTP 调用：通过 `RagService` 向 Python RAG 服务发送请求

### 4.6 检索引擎

**检索流程**（Python FastAPI `POST /retrieve`）：

```python
async def retrieve(request: RetrieveRequest):
    # 1. 查询重写（可选）
    query = await rewrite_query(request.query) if request.use_rewrite else request.query

    # 2. 查询向量化
    query_embedding = await dashscope_embeddings([query])

    # 3. Milvus 相似度检索
    results = milvus_collection.search(
        data=[query_embedding[0]],
        anns_field="embedding",
        param={"metric_type": "COSINE", "params": {"nprobe": 16}},
        limit=request.top_k or 5,
        expr=f"user_id == {request.user_id} || user_id == -1"  # 权限过滤
    )

    # 4. 构建检索结果
    return [
        {
            "text": hit.entity.get("chunk_text"),
            "source": hit.entity.get("source"),
            "source_id": hit.entity.get("source_id"),
            "score": hit.score,
            "distance": hit.distance
        }
        for hit in results[0]
    ]
```

**Java 层调用** (`RagService.java`)：

```java
// BASE_URL = "http://42.192.61.108:8004"
public List<RelevantChunk> getRelevant(Long userId, String query, int topK) {
    // HTTP POST → /retrieve
    // 参数: { user_id, query, top_k, use_rewrite }
    // 返回: List<{ text, source, source_id, score }>
}
```

### 4.7 问题重写与意图识别

系统使用 **qwen-plus** 大模型对用户查询进行两阶段处理：

#### 4.7.1 查询重写 (Query Rewriting)

将用户的口语化/隐含查询转换为明确、完整的检索语句：

```
用户原始查询: "最近有点头晕"
↓ qwen-plus 重写
检索查询: "孕期头晕的原因及应对方法 孕早期孕中期孕晚期"
```

#### 4.7.2 意图检测 (Intent Detection)

在 `AiController.java:1002-1058` 中实现 URL 提取与意图识别：

```java
// 1. 检测是否包含 URL → 触发网页内容提取
// 2. 检测是否需要 RAG 检索 → 调用 RagService.getRelevant()
// 3. 检测是否需要图谱查询 → 调用 KnowledgeGraphService
```

### 4.8 上下文注入与智能图片追加

#### 4.8.1 上下文注入

`AiController.java:674-690` 中的 RAG 上下文注入逻辑：

```java
// 1. 调用 RAG 检索相关内容
List<RelevantChunk> chunks = ragService.getRelevant(userId, userMessage, 5);

// 2. 组装为结构化上下文
StringBuilder context = new StringBuilder();
for (RelevantChunk chunk : chunks) {
    context.append("【").append(chunk.getSource()).append("】");
    context.append(chunk.getText()).append("\n\n");
}

// 3. 注入到 LLM 的 system prompt
String enhancedPrompt = systemPrompt + "\n\n参考信息：\n" + context;
```

#### 4.8.2 智能图片追加

`AiController.java:857-873` 中的图片相关内容追加：

```java
// RAG 检索后，额外检索 image_desc 类型的相关内容
// 将匹配到的图片描述信息追加到上下文中
// 使 AI 回答能够引用相关的图片证据
```

### 4.9 数据删除与同步一致性

**删除流程**：

```
业务删除操作 → RagService.deleteBySourceId(source, sourceId)
                      │
                      ├── 1. Python RAG API: DELETE /embed?source=...&source_id=...
                      │       └── Milvus: collection.delete(expr="source=='xxx' && source_id=='yyy'")
                      │
                      └── 2. embed_task: 插入 DELETE 类型任务（异步兜底）
                              └── 确保向量库与关系型数据的一致性
```

---

## 5. 知识图谱子系统：结构化知识推理

### 5.1 图谱数据模型

#### 5.1.1 节点继承体系

```
GraphNode (抽象基类)
│   字段: nodeId, name, description, primaryLabel, additionalLabels[],
│         properties{Map}, confidence, source, createdAt, updatedAt, createdBy, weight, active
│
├── UserNode          用户节点 (User:Person:Entity)
│   └── userId, username, userType(pregnant|spouse|family|doctor),
│       dueDate, pregnancyWeek, avatarUrl, status, lastActiveAt, tags[]
│
├── MemoNode          记录节点 (Memo:Record:Entity)
│   └── memoId, ownerId, memoType(text|voice|photo|file),
│       title, contentSummary, fullContent, pregnancyWeek,
│       tag, mood, category, visibilityMode(all|family|spouse|self),
│       resourceUrl, keywords[], entities[], sentiment, topics[]
│
├── ConceptNode       概念节点 (Concept:Knowledge:Entity)
│   └── conceptCode, conceptType(symptom|disease|food|nutrient|exercise|
│       medicine|test|trimester|risk_factor),
│       conceptLevel, parentConceptCode, synonyms[],
│       definition, applicablePregnancyWeeks, recommended,
│       recommendationLevel(A|B|C|D|X), riskLevel,
│       authoritySource, referenceLinks[], tags[]
│
└── FamilyNode        家庭节点 (Family:Group:Entity)
    └── familyId, familyName, creatorId, familyDescription,
        status, memberCount, dueDate, familyTags[], inviteCode
```

**设计亮点**：
- **多标签机制**：每个节点可同时拥有多个标签（如 `User:Person:Entity`），支持多维度分类查询
- **属性图模型**：`properties{Map}` 支持动态扩展任意键值对属性，无需修改 Schema
- **审计字段**：内置 `createdAt`/`updatedAt`/`createdBy`，支持数据变更追溯
- **置信度评分**：`confidence (0.0-1.0)` 标注 AI 推理结果的可信度

#### 5.1.2 关系实体

```
GraphRelation (extends GraphNode)
├── relationType      关系类型（对应 RelationType 枚举）
├── sourceNodeId      源节点 ID
├── targetNodeId      目标节点 ID
├── relationWeight    关系权重（关联强度）
├── validFrom         关系生效时间（时序关系支持）
├── validTo           关系失效时间
├── bidirectional     是否双向
├── evidence          关系证据来源
└── inferencePath     AI 推理链记录
```

### 5.2 关系类型体系（27 种标准关系）

系统定义了 27 种标准关系类型，分为 8 个语义域：

#### 5.2.1 用户-用户关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `SPOUSE_OF` | 配偶 | Y | 夫妻关系 |
| `FAMILY_MEMBER_OF` | 家庭成员 | Y | 血缘/姻亲关系 |
| `FOLLOWS` | 关注 | N | 用户关注关系 |
| `FRIEND_OF` | 好友 | Y | 好友关系 |

#### 5.2.2 用户-记录关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `CREATED` | 创建 | N | 用户创建记录 |
| `OWNS` | 拥有 | N | 用户拥有记录（所有权） |
| `CAN_VIEW` | 可见 | N | 记录可见权限 |
| `CAN_EDIT` | 可编辑 | N | 记录编辑权限 |

#### 5.2.3 用户-家庭关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `BELONGS_TO_FAMILY` | 属于家庭 | N | 用户归属家庭 |
| `CREATED_FAMILY` | 创建家庭 | N | 用户创建家庭 |

#### 5.2.4 记录-概念关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `MENTIONS` | 提及 | N | 记录中提到的概念 |
| `HAS_SYMPTOM` | 关联症状 | N | 记录关联的症状 |
| `CONSUMED` | 食用 | N | 记录中的食物 |
| `PERFORMED` | 进行 | N | 记录中的运动 |

#### 5.2.5 概念-概念关系域（核心知识）

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `IS_A` | 是一种 | N | 上下位关系（如：贫血 IS_A 疾病） |
| `PART_OF` | 部分 | N | 整体-部分关系 |
| `CAUSES` | 导致 | N | 因果关系 |
| `TREATS` | 治疗 | N | 治疗关系 |
| `PREVENTS` | 预防 | N | 预防关系 |
| `SIMILAR_TO` | 相似 | Y | 概念相似性 |
| `RELATED_TO` | 相关 | Y | 通用关联 |
| `CONTRAINDICATED_WITH` | 禁忌 | Y | 禁忌配伍（如食物/药物） |
| `RECOMMENDED_WITH` | 推荐搭配 | Y | 推荐组合 |
| `REQUIRES` | 需要 | N | 前置条件 |

#### 5.2.6 时序关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `PRECEDES` | 先于 | N | 时间先后 |
| `FOLLOWS_TIME` | 后于 | N | 时间顺序 |

#### 5.2.7 家庭-记录关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `SHARED_WITH_FAMILY` | 家庭共享 | N | 记录在家庭内共享 |

#### 5.2.8 AI 推理关系域

| 关系类型 | 中文 | 对称 | 说明 |
|---------|------|------|------|
| `INFERRED` | 推理得出 | N | AI 推理的新关系 |
| `SEMANTICALLY_SIMILAR` | 语义相似 | Y | 基于向量的语义相似性 |

### 5.3 存储引擎：Neo4j

#### 5.3.1 连接配置 (`Neo4jProperties.java`)

```yaml
graph:
  neo4j:
    enabled: false                          # 功能开关（默认关闭）
    uri: bolt://localhost:7687              # Bolt 协议连接
    username: neo4j
    password: password
    database: neo4j
    max-connection-pool-size: 50           # 连接池上限
    connection-timeout-ms: 30000           # 连接超时
    query-timeout-ms: 60000                # 查询超时
    async-write-enabled: true              # 异步写入
    async-write-queue-size: 10000          # 异步队列容量
    batch-size: 1000                       # 批量写入大小
    slow-query-threshold-ms: 1000          # 慢查询阈值
```

#### 5.3.2 条件加载设计

Neo4j 采用**条件加载 + 策略模式**，默认关闭：

```java
// 真实实现 — 仅当 graph.neo4j.enabled=true 时加载
@ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "true")
public class KnowledgeGraphServiceImpl implements KnowledgeGraphService { ... }

// 空实现 — 默认加载（Neo4j 未启用时的优雅降级）
@ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "false", matchIfMissing = true)
public class NoOpKnowledgeGraphServiceImpl implements KnowledgeGraphService { ... }
```

**设计优势**：
- 无 Neo4j 实例时系统正常运行，所有图谱方法返回空结果
- 零配置成本：新部署无需安装 Neo4j
- 热切换：修改配置项即可启用/禁用图谱功能

### 5.4 图操作模板：GraphTemplate

`GraphTemplate.java` 是对 Neo4j Java Driver 的统一封装，提供：

#### 5.4.1 核心能力

```java
public class GraphTemplate {
    private final Driver driver;
    private final Neo4jProperties properties;
    private final ExecutorService asyncExecutor;  // 异步线程池 (CPU*2)

    // === 基础操作 ===
    List<Map<String, Object>> query(String cypher, Map<String, Object> params);
    Optional<Map<String, Object>> queryOne(String cypher, Map<String, Object> params);
    int executeUpdate(String cypher, Map<String, Object> params);
    CompletableFuture<Integer> executeUpdateAsync(String cypher, Map<String, Object> params);

    // === 节点操作 ===
    String createNode(String label, Map<String, Object> properties);
    String createNode(String[] labels, Map<String, Object> properties);  // 多标签
    Optional<Map<String, Object>> findNodeById(String nodeId);
    boolean updateNode(String nodeId, Map<String, Object> properties);
    boolean deleteNode(String nodeId);  // DETACH DELETE（级联删除关系）

    // === 关系操作 ===
    boolean createRelation(String sourceNodeId, String targetNodeId, String relationType);
    boolean createRelation(String sourceNodeId, String targetNodeId, String relationType, Map<String, Object> properties);

    // === 路径查询 ===
    List<Map<String, Object>> findShortestPath(String startNodeId, String endNodeId, int maxDepth);
    List<Map<String, Object>> findAllPaths(String startNodeId, String endNodeId, int maxDepth);

    // === 子图展开 ===
    List<Map<String, Object>> expandSubgraph(String nodeId, int depth);  // APOC path expansion

    // === 批量操作 ===
    List<String> batchCreateNodes(String label, List<Map<String, Object>> propertiesList);
    void batchCreateRelations(List<RelationData> relations);

    // === 事务管理 ===
    <T> T execute(Function<Session, T> action);
    <T> T executeInTransaction(Function<Transaction, T> action);
}
```

#### 5.4.2 资源管理

- Session 自动管理：`execute()` 方法内 `try-with-resources` 确保释放
- 事务封装：`executeInTransaction()` 提供显式事务边界
- 异步线程池：守护线程模式，JVM 退出时自动关闭，30s 超时强制终止

### 5.5 服务层与条件加载策略

#### 5.5.1 服务接口方法分类

`KnowledgeGraphService.java` 接口定义了 5 类共 30+ 方法：

| 分类 | 方法数 | 核心方法 |
|------|--------|---------|
| 节点管理 | 7 | create*, find, update, delete, batchCreate |
| 关系管理 | 7 | create*Relation, delete, findOutgoing/Incoming |
| 查询操作 | 6 | findShortestPath, findAllPaths, expandSubgraph, findRelated, findByLabel/Property |
| AI 增强功能 | 4 | extractAndCreateEntities, inferPotentialRelations, calculateNodeSimilarity, recommendRelatedConcepts |
| 图分析 | 3 | calculateNodeImportance(PageRank), detectCommunities(Louvain), getGraphStatistics |
| 数据同步 | 4 | syncUser/Memo/FamilyFromMySQL, fullSyncFromMySQL |

#### 5.5.2 节点 ID 命名规范

```
User:     user_{userId}        如: user_1001
Memo:     memo_{memoId}        如: memo_5001
Concept:  concept_{conceptCode} 如: concept_folic_acid
Family:   family_{familyId}    如: family_2001
```

### 5.6 图算法：PageRank 与 Louvain

#### 5.6.1 节点重要度 — PageRank

```cypher
CALL gds.pageRank.stream({
    nodeProjection: 'Concept',
    relationshipProjection: 'ALL',
    maxIterations: 20,
    dampingFactor: 0.85
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).nodeId as nodeId, score
ORDER BY score DESC LIMIT 100
```

**应用场景**：识别孕期知识体系中的核心概念（如"叶酸"、"唐筛"等高频关联概念）。

#### 5.6.2 社区发现 — Louvain

```cypher
CALL gds.louvain.stream({
    nodeProjection: 'Concept',
    relationshipProjection: 'ALL'
})
YIELD nodeId, communityId
RETURN gds.util.asNode(nodeId).nodeId as nodeId, communityId
```

**应用场景**：自动发现概念聚类，如"营养补充类"、"孕期检查类"、"运动健身类"等知识社区。

### 5.7 AI 增强推理能力

#### 5.7.1 潜在关系推理

基于图结构的共现统计推理潜在关系：

```cypher
-- 发现与指定节点存在隐式关联的目标节点
MATCH (a {nodeId: $nodeId})-[*1..{depth}]-(b)
WHERE NOT (a)-[:INFERRED]->(b)
RETURN DISTINCT b.nodeId as targetId, count(*) as strength
ORDER BY strength DESC LIMIT 10
```

#### 5.7.2 节点相似度计算

基于 **Jaccard 相似度**（共同邻居比例）：

```cypher
MATCH (a {nodeId: $nodeId1}), (b {nodeId: $nodeId2})
WITH a, b,
     size((a)--()) as aDegree,
     size((b)--()) as bDegree,
     size((a)--()--(b)) as commonNeighbors
RETURN CASE
    WHEN (aDegree + bDegree - commonNeighbors) = 0 THEN 0.0
    ELSE toFloat(commonNeighbors) / (aDegree + bDegree - commonNeighbors)
END as similarity
```

#### 5.7.3 概念推荐

基于协同过滤和图结构的概念推荐：

```cypher
MATCH (n {nodeId: $nodeId})-[]-(m:Concept)
WITH m, count(*) as freq
ORDER BY freq DESC LIMIT 10
RETURN m
```

### 5.8 RESTful API 设计

知识图谱暴露完整的 RESTful API，统一在 `/api/v1/graph` 路径下：

| 分类 | 端点数 | 示例端点 |
|------|--------|---------|
| 健康检查 | 1 | `GET /health` |
| 节点 CRUD | 5 | `POST /nodes`, `GET /nodes/{id}`, `PUT /nodes/{id}`, `DELETE /nodes/{id}`, `GET /nodes?label=` |
| 关系管理 | 4 | `POST /relations`, `DELETE /relations`, `GET /nodes/{id}/outgoing`, `GET /nodes/{id}/incoming` |
| 路径查询 | 2 | `GET /paths/shortest`, `GET /paths/all` |
| 子图操作 | 2 | `GET /subgraph/{id}`, `GET /nodes/{id}/related` |
| AI 增强 | 4 | `POST /ai/extract-entities`, `GET /ai/infer-relations/{id}`, `GET /ai/similarity`, `GET /ai/recommend/{id}` |
| 图分析 | 3 | `GET /analysis/importance`, `GET /analysis/communities`, `GET /statistics` |
| 数据同步 | 4 | `POST /sync/user/{id}`, `POST /sync/memo/{id}`, `POST /sync/family/{id}`, `POST /sync/full` |
| 可视化 | 1 | `GET /visualization/{id}` |

**合计：26 个 API 端点**

---

## 6. RAG + 知识图谱融合策略

### 6.1 融合设计哲学

```
"图负责权限，向量负责相关性"
```

这一核心理念体现了双系统的**职责分离**：

| 维度 | RAG (Milvus) | 知识图谱 (Neo4j) | 融合价值 |
|------|-------------|-----------------|---------|
| **语义检索** | 强（向量相似度） | 弱 | RAG 承担主检索职责 |
| **关系推理** | 无 | 强（路径查询、图算法） | KG 承担推理职责 |
| **权限控制** | 简单（user_id 过滤） | 细粒度（CAN_VIEW/CAN_EDIT/BELONGS_TO_FAMILY） | KG 增强权限 |
| **数据结构** | 非结构化文本 | 结构化实体-关系 | 互补覆盖 |
| **实时性** | 近实时（异步队列） | 实时（Cypher 查询） | 场景适配 |

### 6.2 融合架构模式

系统采用**后融合（Late Fusion）**模式，即 RAG 和 KG 独立检索后在上下文组装层合并：

```
                用户查询
                   │
          ┌────────┴────────┐
          │   查询理解层     │
          │  (意图 + 改写)   │
          └───┬────────┬───┘
              │        │
     ┌────────▼──┐ ┌──▼────────┐
     │   RAG     │ │    KG      │
     │  检索引擎  │ │  查询引擎   │
     │           │ │            │
     │ Milvus:   │ │ Neo4j:     │
     │ 向量相似度 │ │ 路径/社区   │
     │ top-5     │ │ 子图展开    │
     └─────┬─────┘ └─────┬──────┘
           │             │
     ┌─────▼─────────────▼──────┐
     │     权限过滤层            │
     │  KG 提供 CAN_VIEW 关系    │
     │  过滤 RAG 返回的无权结果   │
     └──────────┬───────────────┘
                │
     ┌──────────▼───────────────┐
     │     上下文融合层           │
     │  合并 RAG chunks + KG    │
     │  关系路径 + 实体描述       │
     └──────────┬───────────────┘
                │
     ┌──────────▼───────────────┐
     │     LLM 生成层            │
     │  基于融合上下文生成回答    │
     └──────────────────────────┘
```

### 6.3 权限路由与相关性计算

#### 6.3.1 图谱驱动的权限路由

在知识图谱中，权限通过以下关系链表达：

```cypher
-- 查询用户 A 对记录 B 的权限
MATCH (user:User {nodeId: $userId})-[r:CAN_VIEW|CAN_EDIT]->(memo:Memo {nodeId: $memoId})
RETURN type(r) as permission

-- 查询家庭共享记录
MATCH (user:User {nodeId: $userId})-[:BELONGS_TO_FAMILY]->(family:Family)
      -[:SHARED_WITH_FAMILY]->(memo:Memo)
RETURN memo.nodeId as memoId
```

RAG 检索结果通过 KG 权限关系进行**后置过滤**：

```
RAG 返回 5 条结果 → KG 查询用户权限 → 过滤无权访问 → 剩余 N 条送入 LLM
```

#### 6.3.2 图增强的相关性重排

结合 KG 结构信息对 RAG 检索结果进行重排：

| 重排因素 | 权重 | 数据来源 |
|---------|------|---------|
| 向量相似度 | 0.6 | Milvus 检索分数 |
| PageRank 分数 | 0.2 | Neo4j GDS PageRank |
| 社区一致性 | 0.1 | Louvain 社区 ID 匹配 |
| 关系路径长度 | 0.1 | Neo4j 最短路径跳数 |

### 6.4 知识增强检索流水线

完整的知识增强检索流程：

```
Step 1: 查询预处理
  ├── URL/邮箱提取 → 网页内容抓取
  ├── 意图检测 → 判断是否需要 RAG / KG
  └── 查询重写 → qwen-plus 生成优化查询

Step 2: 双路检索
  ├── RAG 路径: query → embed → Milvus search → top-K chunks
  └── KG 路径:  query → Cypher → 子图/路径/社区 → 相关实体

Step 3: 权限过滤
  └── KG 权限关系 → 过滤 RAG 结果

Step 4: 上下文融合
  ├── RAG chunks → 结构化文本块
  ├── KG entities → 实体描述 + 关系路径
  └── 图片描述 → 相关 image_desc 匹配

Step 5: LLM 生成
  └── 融合上下文 + system prompt → qwen-plus 生成最终回答
```

---

## 7. 双系统协同写入机制

### 7.1 数据写入一致性

当用户创建一条记录（memo）时，系统协调写入三个存储：

```
用户创建记录
    │
    ├── 1. MySQL (同步)
    │   └── INSERT INTO memo (...) → memo_id
    │
    ├── 2. Milvus (异步)
    │   └── RagService.embedAsync(userId, "memo", memoId, text)
    │       └── INSERT INTO embed_task (status=PENDING)
    │           └── EmbedTaskRunner → Python RAG → Milvus INSERT
    │
    └── 3. Neo4j (异步，条件加载)
        └── KnowledgeGraphService.createMemoNode(memoId, ownerId, type, title, content)
            ├── CREATE (memo_node:Memo:Record:Entity {...})
            └── CREATE (user_node)-[:OWNS]->(memo_node)
```

### 7.2 数据删除一致性

```
用户删除记录
    │
    ├── 1. MySQL (同步)
    │   └── DELETE FROM memo WHERE id = memoId
    │
    ├── 2. Milvus (异步)
    │   └── RagService.deleteBySourceId("memo", memoId)
    │       ├── HTTP DELETE → Python RAG → Milvus DELETE
    │       └── embed_task (action=DELETE) 异步兜底
    │
    └── 3. Neo4j (同步，条件加载)
        └── KnowledgeGraphService.deleteNode("memo_" + memoId)
            └── MATCH (n {nodeId: ...}) DETACH DELETE n
```

### 7.3 MySQL → Neo4j 全量同步

系统提供全量同步接口，支持从 MySQL 批量重建知识图谱：

```java
public void fullSyncFromMySQL() {
    CompletableFuture.runAsync(() -> {
        // 1. 同步所有用户 → UserNode
        // 2. 同步所有记录 → MemoNode + OWNS 关系
        // 3. 同步所有家庭 → FamilyNode + BELONGS_TO_FAMILY 关系
        // 4. 建立 MENTIONS/HAS_SYMPTOM/CONSUMED 等关系
    });
}
```

---

## 8. 性能优化与弹性设计

### 8.1 RAG 性能优化

| 优化策略 | 实现方式 |
|---------|---------|
| 异步嵌入 | MySQL 任务队列 + 10s 定时调度，避免阻塞主流程 |
| 批量处理 | 每次 50 条任务批量执行 |
| 幂等去重 | (userId, source, sourceId) 唯一约束 |
| 失败重试 | 3 次重试 + 指数退避 |
| 查询改写 | 减少无效检索，提升检索命中率 |
| 权限预过滤 | Milvus expr 过滤 `user_id`，减少无效向量比对 |

### 8.2 知识图谱性能优化

| 优化策略 | 实现方式 |
|---------|---------|
| 连接池 | Neo4j Driver 连接池 (max=50) |
| 异步写入 | `asyncWriteEnabled=true`，队列容量 10000 |
| 批量操作 | `batchCreateNodes/Relations` 事务批量写入 |
| 慢查询监控 | `slowQueryThresholdMs=1000`，超阈值记录日志 |
| GDS 图算法 | Neo4j Graph Data Science 库的 PageRank/Louvain |
| 条件加载 | Neo4j 禁用时零开销 |
| 多标签索引 | 节点多标签支持多维查询优化 |

### 8.3 弹性降级策略

```
Neo4j 不可用
  └── NoOpKnowledgeGraphServiceImpl 降级
      └── 所有图谱方法返回空结果
          └── RAG 单引擎正常运行
              └── 系统核心对话功能不受影响

Milvus 不可用
  └── embed_task 进入 FAILED 状态
      └── 检索返回空结果
          └── LLM 基于 system prompt 回答
              └── 知识准确性下降但功能可用
```

---

## 9. 评估体系

### 9.1 RAG 评估指标

| 指标类别 | 具体指标 | 定义 |
|---------|---------|------|
| 检索质量 | Recall@K | 相关文档在前 K 条结果中的召回比例 |
| 检索质量 | MRR (Mean Reciprocal Rank) | 第一个相关结果的排名倒数的均值 |
| 检索质量 | NDCG@K | 考虑位置权重的归一化折损累计增益 |
| 生成质量 | Faithfulness | 生成内容与检索上下文的事实一致性 |
| 生成质量 | Answer Relevance | 生成回答与用户问题的相关性 |
| 生成质量 | BLEU / ROUGE | 生成文本与参考答案的重叠度 |
| 延迟 | E2E Latency | 从用户输入到回答返回的端到端延迟 |
| 延迟 | Embedding Latency | 单次向量化耗时 |
| 可靠性 | Task Success Rate | 嵌入任务成功率 |
| 可靠性 | Sync Consistency | 删除同步的一致性 |

### 9.2 知识图谱评估指标

| 指标类别 | 具体指标 | 定义 |
|---------|---------|------|
| 查询性能 | Query Latency | Cypher 查询响应时间 |
| 查询性能 | Path Finding Efficiency | 路径查询效率 |
| 图质量 | Node Coverage | 实体覆盖率（概念库完整度） |
| 图质量 | Relation Accuracy | 关系准确率 |
| 图质量 | Graph Connectivity | 图连通性 |
| AI 能力 | Entity Extraction F1 | 实体抽取 F1 值 |
| AI 能力 | Relation Inference Precision | 关系推理准确率 |
| AI 能力 | Community Quality | 社区发现质量 |

### 9.3 融合评估

| 融合指标 | 定义 |
|---------|------|
| Permission Accuracy | 权限过滤的准确性（无误过滤、无漏过滤） |
| Context Relevance | 融合上下文与查询的相关性 |
| Answer Completeness | 基于 RAG+KG 回答的完整性 |
| Fusion Latency Overhead | 融合引入的额外延迟 |

---

## 10. 部署架构

### 10.1 Docker Compose 容器编排

```yaml
services:
  backend:       # Spring Boot 3.2.2 + Java 17
    ports: ["8080:8080"]
    depends_on: [mysql, redis]

  frontend:      # Next.js 16.1.6 + React 19
    ports: ["3000:3000"]

  mysql:         # MySQL 8.0 (database: yunfu)
    ports: ["3306:3306"]
    volumes: ["mysql_data:/var/lib/mysql"]

  redis:         # Redis 7.x
    ports: ["6379:6379"]

# PM2 独立管理:
  # rag-service:  # Python FastAPI (port 8004)
  # neo4j:        # Neo4j 5.x (bolt://7687, http://7474) — 按需启动

nginx:           # 反向代理
  ports: ["80:80", "443:443"]
```

### 10.2 服务依赖矩阵

| 服务 | 依赖 | 必需 | 说明 |
|------|------|------|------|
| Spring Boot | MySQL, Redis | 是 | 核心业务运行时 |
| Spring Boot | Python RAG | 是（生产） | 向量检索能力 |
| Spring Boot | Neo4j | 否（条件加载） | 知识图谱能力 |
| Python RAG | Milvus | 是 | 向量存储 |
| Python RAG | DashScope API | 是 | Embedding + 查询重写 |

---

## 附录 A：涉及的全部代码文件

### A.1 RAG 子系统

| 文件 | 位置 | 职责 |
|------|------|------|
| `app.py` | `backend/src/main/resources/py/` | Python FastAPI RAG 服务（嵌入、检索、清洗、分块） |
| `RagService.java` | `backend/.../common/` | Java RAG HTTP 客户端 |
| `EmbedTask.java` | `backend/.../entity/` | 嵌入任务实体 |
| `EmbedTaskServiceImpl.java` | `backend/.../service/impl/` | 任务提交（幂等去重） |
| `EmbedTaskRunner.java` | `backend/.../scheduler/` | 定时任务调度器（10s/50条/3次重试） |
| `AiController.java` | `backend/.../controller/` | AI 对话入口（上下文注入、图片追加、意图识别） |

### A.2 知识图谱子系统

| 文件 | 位置 | 职责 |
|------|------|------|
| `GraphNode.java` | `graph/entity/` | 节点抽象基类（属性图模型） |
| `UserNode.java` | `graph/entity/` | 用户节点 |
| `MemoNode.java` | `graph/entity/` | 记录节点 |
| `ConceptNode.java` | `graph/entity/` | 概念节点 |
| `FamilyNode.java` | `graph/entity/` | 家庭节点 |
| `GraphRelation.java` | `graph/entity/` | 关系实体 |
| `RelationType.java` | `graph/entity/` | 27 种关系类型枚举 |
| `GraphPath.java` | `graph/entity/` | 路径实体 |
| `GraphSubgraph.java` | `graph/entity/` | 子图实体 |
| `KnowledgeGraphService.java` | `graph/service/` | 服务接口（30+ 方法） |
| `KnowledgeGraphServiceImpl.java` | `graph/service/` | 真实实现（Neo4j 启用时） |
| `NoOpKnowledgeGraphServiceImpl.java` | `graph/service/` | 空实现（Neo4j 禁用时） |
| `KnowledgeGraphController.java` | `graph/controller/` | REST API（26 端点） |
| `GraphTemplate.java` | `graph/config/` | Neo4j 操作模板 |
| `Neo4jProperties.java` | `graph/config/` | 连接配置属性 |
| `CreateNodeRequest.java` | `graph/dto/` | 创建节点请求 DTO |
| `CreateRelationRequest.java` | `graph/dto/` | 创建关系请求 DTO |
| `GraphQueryRequest.java` | `graph/dto/` | 图谱查询请求 DTO |
| `GraphQueryResponse.java` | `graph/dto/` | 图谱查询响应 DTO |
| `GraphVisualizationData.java` | `graph/dto/` | 可视化数据 DTO |

---

## 附录 B：关键配置参数

### B.1 RAG 配置

| 参数 | 值 | 位置 |
|------|-----|------|
| RAG 服务地址 | `http://42.192.61.108:8004` | `RagService.java` BASE_URL |
| 嵌入模型 | `text-embedding-v3` | Python `app.py` |
| 嵌入维度 | 1024 | Milvus Collection Schema |
| 分块大小 | 500 字符 | Python `smart_chunk()` |
| 重叠大小 | 100 字符 | Python `smart_chunk()` |
| 检索 top-K | 5 | Java `getRelevant()` |
| 调度间隔 | 10 秒 | `@Scheduled(fixedDelay=10_000)` |
| 批量大小 | 50 条 | `EmbedTaskRunner` |
| 最大重试 | 3 次 | `EmbedTask.maxRetry` |

### B.2 知识图谱配置

| 参数 | 值 | 位置 |
|------|-----|------|
| 功能开关 | `false` | `graph.neo4j.enabled` |
| URI | `bolt://localhost:7687` | `Neo4jProperties` |
| 连接池上限 | 50 | `maxConnectionPoolSize` |
| 查询超时 | 60s | `queryTimeoutMs` |
| 异步写入 | true | `asyncWriteEnabled` |
| 异步队列 | 10000 | `asyncWriteQueueSize` |
| 批量写入 | 1000 | `batchSize` |
| 慢查询阈值 | 1000ms | `slowQueryThresholdMs` |

---

> **文档维护说明**：本文档基于孕期宝——多模态情感记忆智能胎语时光系统项目源代码分析生成，覆盖 `backend/src/main/java/com/anmory/yunji/graph/` 全部 21 个文件及 RAG 相关核心代码。如架构发生变更，请同步更新。
