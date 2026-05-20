# 孕期宝——多模态情感记忆智能胎语时光系统 RAG（检索增强生成）系统技术详解

> 本文档面向初学者，从零开始解释孕期宝——多模态情感记忆智能胎语时光系统项目中 RAG 系统的完整设计，涵盖数据来源、文本处理、向量化、检索算法、上下文注入等全部环节。

---

## 目录

- [第一章 什么是 RAG](#第一章-什么是-rag)
- [第二章 整体架构概览](#第二章-整体架构概览)
- [第三章 数据从哪里来（数据来源）](#第三章-数据从哪里来数据来源)
- [第四章 文本预处理（数据清洗）](#第四章-文本预处理数据清洗)
- [第五章 文本分块（Chunking）](#第五章-文本分块chunking)
- [第六章 向量化（Embedding）](#第六章-向量化embedding)
- [第七章 向量数据库（Milvus）](#第七章-向量数据库milvus)
- [第八章 嵌入任务队列（可靠性保障）](#第八章-嵌入任务队列可靠性保障)
- [第九章 向量检索（Retrieval）](#第九章-向量检索retrieval)
- [第十章 问题重写（Query Rewriting）](#第十章-问题重写query-rewriting)
- [第十一章 上下文注入与 LLM 生成](#第十一章-上下文注入与-llm-生成)
- [第十二章 智能图片追加](#第十二章-智能图片追加)
- [第十三章 数据删除与同步](#第十三章-数据删除与同步)
- [第十四章 AI 主动检索（定时任务）](#第十四章-ai-主动检索定时任务)
- [第十五章 多源异构数据统一处理](#第十五章-多源异构数据统一处理)
- [第十六章 评估指标体系](#第十六章-评估指标体系)
- [第十七章 关键配置参数一览](#第十七章-关键配置参数一览)
- [附录 涉及的全部代码文件](#附录-涉及的全部代码文件)

---

## 第一章 什么是 RAG

### 1.1 一个生活化的比喻

想象你去图书馆找一本关于"孕期营养"的书：

1. **没有 RAG 的情况**：你直接问一个很聪明的朋友（AI 大模型），他靠记忆回答。但他可能记错了某些营养数据，或者根本不知道最新的孕期指南。
2. **有 RAG 的情况**：你先去图书馆的检索系统搜索"孕期营养"，系统帮你找到了 5 本最相关的书和文章，然后你把这些材料交给那个聪明的朋友，让他**结合这些材料**来回答你。

**RAG（Retrieval-Augmented Generation，检索增强生成）** 就是这样一种技术：

- **R**etrieval（检索）：先从知识库中找到与用户问题最相关的内容
- **A**ugmented（增强）：把这些内容作为"参考资料"提供给 AI
- **G**eneration（生成）：AI 基于这些参考资料，生成更准确、更有依据的回答

### 1.2 为什么孕期宝——多模态情感记忆智能胎语时光系统需要 RAG

孕期宝——多模态情感记忆智能胎语时光系统的 AI 助手如果只靠大模型自己的"记忆"，会有几个问题：

| 问题 | 说明 |
|------|------|
| **知识过时** | 大模型的训练数据有截止日期，最新的孕期指南它可能不知道 |
| **不了解用户** | 大模型不知道你之前记录了什么、你的孕周是多少、你最近心情如何 |
| **幻觉风险** | 大模型可能"编造"不存在的孕期知识，这对医疗健康场景是危险的 |
| **无法回溯** | 用户问"我之前拍的那张 B 超照片呢？"，大模型无法回答 |

RAG 通过检索用户的**个人记录**和**孕期知识库**，让 AI 的回答既专业又个性化。

### 1.3 孕期宝——多模态情感记忆智能胎语时光系统 RAG 的两大检索源

![图1：RAG 两大检索源](rag-diagrams/01-RAG检索源.png)

---

## 第二章 整体架构概览

### 2.1 三层架构

孕期宝——多模态情感记忆智能胎语时光系统的 RAG 系统由三个独立的层次组成：

![图2：RAG 三层架构](rag-diagrams/02-三层架构.png)

### 2.2 为什么要分三层

| 为什么不用 Java 直接操作 Milvus？ | 原因 |
|------|------|
| **语言生态** | Python 的 LangChain、PyPDFLoader、python-docx 等 NLP 工具链远比 Java 成熟 |
| **模型调用** | 通义千问 Embedding 模型的 Python SDK 更稳定 |
| **分块算法** | RecursiveCharacterTextSplitter 等 Python 文本处理库丰富 |
| **独立部署** | RAG 服务可以独立扩容，不影响主后端稳定性 |
| **技术解耦** | 替换 Embedding 模型或向量数据库时，只需改 Python 服务，Java 端无需变动 |

### 2.3 完整数据流

![图3：写入流程](rag-diagrams/03-写入流程.png)

![图4：检索流程](rag-diagrams/04-检索流程.png)

---

## 第三章 数据从哪里来（数据来源）

### 3.1 五大数据来源

孕期宝——多模态情感记忆智能胎语时光系统 RAG 系统处理的数据来自用户的日常使用行为，共有 **5 种类型**：

| 来源 | source 标识 | 数据内容 | 写入时机 |
|------|------------|---------|---------|
| **文字记录** | `memo` | 标题 + 正文内容 | 用户写日记、写信给宝宝、记录孕期感受时 |
| **语音记录** | `memo` | 标题 + `[URL]` + 音频地址 | 用户发送语音消息时（文字由语音转文字生成） |
| **照片记录** | `image_desc` | AI 图片描述 + 用户描述 + `[URL]` | 用户上传照片时，AI 先理解图片内容，再将描述文本嵌入 |
| **文件/PDF** | `memo` | PDF 提取的文本 + `[URL]` + 文件地址 | 用户上传 PDF 文件时，Java 端用 PDFBox 提取文字后嵌入 |
| **对话消息** | `message` | 用户发送的消息内容 | 每次 AI 对话中用户发送的文字消息（AI 回复不嵌入） |
| **产检报告** | `pdf` | 产检 PDF 提取的完整文本 | 用户上传产检报告 PDF，提取文字后嵌入 |
| **知识库百科** | 文件名 | 孕期指南 PDF/DOCX/MD 的分块内容 | 管理员手动触发 `/api/v1/embed-knowledge` 构建 |

### 3.2 每种数据的具体嵌入方式

#### 文字记录

```java
// MemoController.addText() - 第 170 行
if (content != null && !content.isBlank()) {
    // 将标题和正文拼接为一段完整文本
    String toEmbed = (saveTitle != null && !saveTitle.isBlank() ? saveTitle + "\n" : "") + content;
    embedTaskService.submitUpsert(userId, toEmbed, "memo", String.valueOf(memoId));
}
```

嵌入示例：`"第一次感受到胎动\n今天下午三点左右，我第一次清楚地感受到了宝宝的胎动..."`

#### 语音记录

```java
// MemoController.addVoice() - 第 303 行
embedTaskService.submitUpsert(userId, saveTitle + "\n[URL] " + voiceUrl, "memo", String.valueOf(memoId));
}
```

嵌入示例：`"宝宝今天踢我了\n[URL] https://cangqion-delong.oss-cn-beijing.aliyuncs.com/voice/123.mp3"`

`[URL]` 标签很重要，后面检索时会从这个标签中提取文件链接返回给用户。

#### 照片记录（AI 理解后嵌入）

照片本身不能直接嵌入向量库，需要先让 AI "看懂"照片：

```java
// MemoController.addPhoto() - 第 460-473 行
// 1. 异步调用 AI 图片理解服务
String aiDesc = imageUnderstandingService.understandImage(imageUrl, "请描述这张图片");

// 2. 拼接 AI 描述 + 用户描述 + 图片 URL
String toEmbed = "这是用户上传的图片，文字描述为" + aiDesc +
                 "，用户输入的文字描述为" + userDesc +
                 "，[URL] " + imageUrl;

// 3. 提交嵌入，source = "image_desc"（与文字记录区分）
embedTaskService.submitUpsert(uid, toEmbed, "image_desc", String.valueOf(mid));
```

嵌入示例：`"这是用户上传的图片，文字描述为一张孕妇用手指轻轻触碰隆起腹部的温馨照片，背景是暖色调的卧室，[URL] https://.../photo/456.jpg"`

#### 文件/PDF 记录

```java
// MemoController.addFile() - 第 396 行（PDF）
// Java 端用 Apache PDFBox 提取 PDF 文字
String extractedText = extractPdfText(file);
String withUrl = extractedText + "\n[URL] " + fileUrl;
embedTaskService.submitUpsert(uid, withUrl, "memo", String.valueOf(mid));

// 第 406 行（非 PDF 文件）
embedTaskService.submitUpsert(userId, fileText + "\n[URL] " + embedFileUrl, "memo", String.valueOf(memoId));
```

#### 产检报告

```java
// CheckReportServiceImpl - 第 61 行
if (extractedPdfText != null && !extractedPdfText.isBlank()) {
    embedTaskService.submitUpsert(userId, extractedPdfText, "pdf", String.valueOf(report.getReportId()));
}
```

产检报告的 PDF 文本会被完整嵌入，这样用户以后问"我上次产检结果怎么样？"时，AI 可以检索到具体的产检数据。

#### 对话消息

```java
// MessageServiceServiceImpl.save() - 第 41 行
if (embedInRag && !isAi && content != null && !content.isBlank()) {
    // 只嵌入用户消息，不嵌入 AI 回复
    // embedInRag = false 时跳过（检索轮次的消息不嵌入，避免污染）
    embedTaskService.submitUpsert(userId, content, "message", String.valueOf(msg.getMessageId()));
}
```

#### 知识库百科

```python
# Python RAG 服务 app.py - /api/v1/embed-knowledge
# 读取 knowledge/ 目录下的 PDF/DOCX/MD 文件
for file in files:
    chunks = load_and_split(file)  # 分块处理
    for chunk in chunks:
        cleaned = clean_text(chunk.page_content)
        vector = embedder.embeddings.create(model="text-embedding-v3", input=cleaned, dimensions=1024)
        entities.append({
            "vector": vector,
            "text": cleaned,
            "user_id": -1,  # 全局数据，所有用户可见
            "source": file.name,
            "source_id": "",
        })
```

---

## 第四章 文本预处理（数据清洗）

### 4.1 为什么需要清洗

用户上传的 PDF、OCR 识别的文字、从网页复制的内容，往往包含大量噪声：

- PDF 页眉页脚：`第 3 页 共 12 页`、`—— 3 ——`
- URL 链接：`https://example.com/very/long/path`
- 空行和多余空格：`\n\n\n   \n`
- 孤立的数字：`1`、`2026`、`04`

这些噪声如果不清理，会影响 Embedding 模型的理解，降低检索质量。

### 4.2 清洗算法（clean_text 函数）

```python
def clean_text(text: str) -> str:
    # 第一步：保护 URL（先替换为占位符，清洗后再还原）
    url_placeholder = {}
    for i, m in enumerate(re.finditer(r'https?://\S+', text)):
        placeholder = f"__URL_{i}__"
        url_placeholder[placeholder] = m.group(0)
        text = text[:m.start()] + placeholder + text[m.end():]

    # 第二步：去除 PDF 分页标记
    text = re.sub(r'[-—=]+\s*\d+\s*[-—=]+', ' ', text)   # —— 3 ——
    text = re.sub(r'第\s*\d+\s*页|共\s*\d+\s*页', ' ', text) # 第3页

    # 第三步：合并空行
    text = re.sub(r'\n\s*\n', '\n', text)

    # 第四步：去除多余空格
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\r', '', text)

    # 第五步：去除首尾空白
    text = text.strip()

    # 第六步：过滤空行和纯数字行
    lines = [line.strip() for line in text.split('\n')
             if line.strip() and not re.fullmatch(r'\d+', line.strip())]
    result = '\n'.join(lines)

    # 第七步：还原 URL
    for placeholder, original_url in url_placeholder.items():
        result = result.replace(placeholder, original_url)

    return result
```

### 4.3 清洗流程图

![图5：文本清洗流程](rag-diagrams/05-文本清洗流程.png)

---

## 第五章 文本分块（Chunking）

### 5.1 为什么需要分块

Embedding 模型对输入文本有长度限制（通常 8192 个 token）。一篇 50 页的孕期指南 PDF 有几万字，不可能一次性嵌入。

所以需要把长文档**切成小块（Chunk）**，每个小块独立生成一个向量。

### 5.2 分块策略

孕期宝——多模态情感记忆智能胎语时光系统使用 LangChain 的 `RecursiveCharacterTextSplitter`（递归字符分割器）：

```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,       # 每块最大 1500 个字符
    chunk_overlap=100,     # 相邻两块重叠 100 个字符
    length_function=len,   # 用字符数（不是 token 数）衡量长度
    separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""]
)
```

### 5.3 分隔符优先级详解

分隔符列表定义了**在哪里优先切分**：

![图6：文本分块与重叠](rag-diagrams/06-文本分块.png)

这种**递归**方式的好处是：尽量在语义完整的边界（段落、句子）处切分，避免把一句话从中间截断。

### 5.4 什么是 chunk_overlap（重叠）

```
假设 chunk_size=1500, chunk_overlap=100:

文档:  [=============== 第1块 ===============]
              [===重叠100字===]
                    [=============== 第2块 ===============]
                          [===重叠100字===]
                                [=============== 第3块 ===============]
```

为什么需要重叠？

- 如果一段重要信息恰好被切在两块的边界，没有重叠就会丢失上下文
- 重叠 100 字符确保边界附近的信息在两块中都存在，检索时不会漏掉

### 5.5 哪些数据需要分块，哪些不需要

| 数据类型 | 是否分块 | 原因 |
|---------|---------|------|
| 知识库 PDF/DOCX/MD | 需要 | 文档很长（几千到几万字），必须分块 |
| 用户文字记录 | **不需要** | 通常几百字，整段嵌入即可 |
| 语音转文字 | **不需要** | 同上 |
| 图片 AI 描述 | **不需要** | 描述文本很短（几十到几百字） |
| 产检 PDF 提取文本 | **不需要** | Java 端用 PDFBox 提取后，整段嵌入 |

短文本直接整段嵌入，上限为 **10000 个字符**（约 5000 个中文字）。

### 5.6 加载不同文件格式

```python
def load_and_split(file_path: Path) -> List[Document]:
    if file_path.suffix.lower() == ".pdf":
        # PDF: 用 PyPDFLoader 按页加载，每页一个 Document
        loader = PyPDFLoader(str(file_path))
        docs = loader.load()

    elif file_path.suffix.lower() == ".docx":
        # DOCX: 用 python-docx 读取所有段落，合并为一个 Document
        doc = DocxDocument(str(file_path))
        text = "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
        docs = [Document(page_content=text)]

    elif file_path.suffix.lower() == ".md":
        # Markdown: 直接读取文件内容
        text = file_path.read_text(encoding="utf-8")
        docs = [Document(page_content=text)]

    # 统一使用 RecursiveCharacterTextSplitter 分块
    chunks = splitter.split_documents(docs)
    return chunks
```

---

## 第六章 向量化（Embedding）

### 6.1 什么是 Embedding

**Embedding（向量化/嵌入）** 是把一段文字转换成一串数字的过程。

打个比方：

- 你看到一个苹果 → 你的大脑把它理解为一组特征（红色、圆形、甜的、脆的）
- AI 看到"第一次感受到胎动，好激动" → Embedding 模型把它转换为一组 1024 个数字

```
"今天感受到了宝宝的胎动，好开心！"
        │
        ▼  text-embedding-v3 模型
        │
[0.023, -0.156, 0.789, 0.012, -0.445, ..., 0.334]  ← 1024 个浮点数
```

### 6.2 为什么用数字表示文字

计算机不能直接"理解"文字，但它非常擅长做数学运算。

把文字变成数字后，我们就可以用**数学方法**来衡量两段文字的"相似度"：

```
文本 A 的向量: [0.1, 0.8, -0.3, 0.5]
文本 B 的向量: [0.2, 0.7, -0.2, 0.6]  ← 和 A 很像

内积相似度 = 0.1×0.2 + 0.8×0.7 + (-0.3)×(-0.2) + 0.5×0.6 = 0.87  ← 很高！

文本 C 的向量: [-0.5, 0.1, 0.9, -0.3]  ← 和 A 很不像

内积相似度 = 0.1×(-0.5) + 0.8×0.1 + (-0.3)×0.9 + 0.5×(-0.3) = -0.35  ← 很低！
```

**语义相近的文字，向量也会相近**。这就是向量检索的基础。

### 6.3 孕期宝——多模态情感记忆智能胎语时光系统使用的 Embedding 模型

| 参数 | 值 |
|------|-----|
| 模型名称 | `text-embedding-v3`（通义千问 Embedding 模型） |
| 模型提供商 | 阿里云 DashScope |
| 向量维度 | **1024 维** |
| API 地址 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| 调用方式 | OpenAI 兼容协议 |

### 6.4 调用方式

```python
# Python RAG 服务中的调用
vector = clients.embedder.embeddings.create(
    model="text-embedding-v3",
    input="要转换的文本内容",
    dimensions=1024  # 输出 1024 维向量
).data[0].embedding

# vector 就是一个长度为 1024 的列表
# 例如: [0.023, -0.156, 0.789, ..., 0.334]
```

### 6.5 为什么选 1024 维

向量维度是精度和性能的平衡：

| 维度 | 优点 | 缺点 |
|------|------|------|
| 512 | 存储小、检索快 | 表达能力弱，语义区分度低 |
| **1024** | **精度和性能均衡（项目选择）** | - |
| 2048 | 表达能力强 | 存储大、检索慢、API 更贵 |
| 4096 | 最强表达 | 太大，不实用 |

---

## 第七章 向量数据库（Milvus）

### 7.1 为什么需要专门的向量数据库

你可能会想：为什么不把向量直接存到 MySQL 里？

MySQL 可以存数字，但它**不擅长**做"找出最相似的 1000 维向量"这种运算。对于 100 万条 1024 维的向量，MySQL 做一次相似度搜索可能需要几十秒甚至几分钟。

**Milvus** 是专门为向量检索设计的数据库，它使用特殊的索引算法（如 IVF、HNSW），可以在**毫秒级别**内从数百万条向量中找到最相似的结果。

### 7.2 孕期宝——多模态情感记忆智能胎语时光系统 Milvus 的集合设计

孕期宝——多模态情感记忆智能胎语时光系统使用一个名为 `yunji_rag` 的 Milvus 集合，结构如下：

| 字段名 | 数据类型 | 说明 | 示例 |
|--------|---------|------|------|
| `id` | INT64 (主键) | 自增主键 | 12345 |
| `vector` | FLOAT_VECTOR (1024维) | 文本的向量表示 | [0.023, -0.156, ...] |
| `text` | VARCHAR (65535) | 原始文本内容 | "今天感受到了胎动..." |
| `user_id` | INT64 | 用户 ID（-1 表示全局百科） | 42 或 -1 |
| `source` | VARCHAR (256) | 数据来源标识 | "memo"、"image_desc" |
| `source_id` | VARCHAR (256) | 业务表主键 | "789" |
| `upload_time` | VARCHAR (64) | 上传时间 | "2026-04-12T15:30:00" |

### 7.3 索引配置

```python
idx = clients.milvus.prepare_index_params()
idx.add_index(
    field_name="vector",
    index_type="AUTOINDEX",      # Milvus 自动选择最优索引类型
    index_name="vector_idx",
    metric_type="IP",            # 内积相似度（Inner Product）
    params={}
)
```

**metric_type = "IP"（内积）** 是什么意思？

内积（Inner Product）是衡量两个向量相似度的数学公式。两个向量越相似，内积值越大。如果向量经过了归一化处理，内积就等价于余弦相似度（0 到 1 之间，1 表示完全相同）。

**AUTOINDEX** 让 Milvus 根据数据量自动选择索引算法：
- 数据少时，可能用 FLAT（暴力搜索，最精确）
- 数据多时，可能用 IVF_FLAT（倒排索引，快速近似搜索）

### 7.4 user_id 的隔离设计

Milvus 中的 `user_id` 字段实现了**数据隔离**：

```
yunji_rag 集合中的数据:

user_id = -1 (全局百科，所有人可见):
  [向量1] "孕期第12周，宝宝开始有心跳了..."
  [向量2] "叶酸是孕期必须补充的营养素..."
  [向量3] "孕中期（13-27周）是胎儿快速发育的阶段..."

user_id = 42 (用户42的私有数据):
  [向量4] "今天第一次感受到胎动，好开心..."
  [向量5] "产检一切正常，宝宝很健康..."

user_id = 88 (用户88的私有数据):
  [向量6] "孕吐终于减轻了，可以正常吃东西了..."
```

检索时通过 `filter=f"user_id == {uid}"` 确保用户只能检索到自己的数据和全局百科。

---

## 第八章 嵌入任务队列（可靠性保障）

### 8.1 为什么需要任务队列

直接在用户请求中同步调用 Embedding 会有问题：

| 问题 | 说明 |
|------|------|
| **响应变慢** | Embedding API 调用需要 100-500ms，用户等太久 |
| **失败丢失** | 网络抖动导致 Embedding 失败，数据就永久丢失了 |
| **无重试** | 临时故障时没有机制重试 |
| **不可追溯** | 不知道哪些数据成功嵌入了、哪些失败了 |

### 8.2 解决方案：MySQL 任务表 + 定时调度器

孕期宝——多模态情感记忆智能胎语时光系统设计了经典的**任务队列**模式：

```
业务服务          MySQL embed_task 表       定时调度器          Python RAG 服务
    │                    │                      │                      │
    │── submitUpsert ──→│                      │                      │
    │                    │ status: pending      │                      │
    │                    │                      │                      │
    │                    │◄── selectPending ───│ 每 10 秒             │
    │                    │                      │                      │
    │                    │                      │── embedSync ────────→│
    │                    │                      │                      │ Milvus insert
    │                    │                      │◄── success ─────────│
    │                    │ status: success      │                      │
```

### 8.3 任务状态机

![图7：任务状态机](rag-diagrams/07-任务状态机.png)

各状态含义：

| 状态 | 含义 |
|------|------|
| `pending` | 等待处理，调度器会拾取 |
| `waiting_enrich` | 等待 AI 丰富化（如图片需要先 AI 理解，理解完成后再激活） |
| `processing` | 正在处理中（调度器已拾取，正在调用 RAG 服务） |
| `success` | 处理成功 |
| `failed` | 最终失败（已重试 3 次） |

### 8.4 核心代码详解

#### 任务提交（EmbedTaskServiceImpl）

```java
public void submitUpsert(int userId, String text, String source, String sourceId) {
    // 1. 空文本直接跳过
    if (text == null || text.isBlank()) return;

    // 2. 幂等性：如果同一 source+source_id 已有待处理任务，更新文本快照即可
    //    避免用户快速编辑时产生大量重复任务
    EmbedTask existing = embedTaskMapper.selectPendingBySource(source, sourceId);
    if (existing != null) {
        embedTaskMapper.updateTextSnapshot(existing.getId(), truncate(text));
        return;
    }

    // 3. 新建任务
    EmbedTask task = new EmbedTask();
    task.setUserId(userId);
    task.setSource(source);       // "memo" / "message" / "pdf" / "image_desc"
    task.setSourceId(sourceId);   // 业务表主键
    task.setAction("upsert");     // "upsert" 或 "delete"
    task.setTextSnapshot(truncate(text));  // 截断到 10000 字符
    task.setStatus("pending");
    task.setRetryCount(0);
    task.setMaxRetry(3);          // 最多重试 3 次
    embedTaskMapper.insert(task);
}
```

#### 任务调度（EmbedTaskRunner）

```java
@Scheduled(fixedDelay = 10_000)  // 每 10 秒执行一次
public void processPendingTasks() {
    // 1. 批量查询待处理任务（最多 50 条，按创建时间排序）
    List<EmbedTask> tasks = embedTaskMapper.selectPending(50);

    for (EmbedTask task : tasks) {
        try {
            // 2. 标记为处理中
            embedTaskMapper.updateStatus(task.getId(), "processing");

            // 3. 根据 action 执行不同操作
            if ("delete".equals(task.getAction())) {
                // 删除：调用 RAG 服务删除向量
                ragService.deleteBySourceId(task.getSource(), task.getSourceId());
            } else {
                // 插入/更新：调用 RAG 服务嵌入向量
                ragService.embedSync(task.getUserId(), text, task.getSource(), task.getSourceId());
            }

            // 4. 标记为成功
            embedTaskMapper.updateStatus(task.getId(), "success");

        } catch (Exception e) {
            // 5. 失败处理：重试或标记最终失败
            int newRetry = task.getRetryCount() + 1;
            if (newRetry >= task.getMaxRetry()) {
                // 超过最大重试次数，标记为最终失败
                embedTaskMapper.markFailed(task.getId(), newRetry, e.getMessage());
            } else {
                // 记录重试次数，状态重置为 pending，下次调度会再次拾取
                embedTaskMapper.markRetry(task.getId(), newRetry, e.getMessage());
            }
        }
    }
}
```

### 8.5 数据库表结构

```sql
CREATE TABLE embed_task (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,                -- 用户ID
    source VARCHAR(20) NOT NULL,          -- 数据来源: memo/message/pdf/image_desc
    source_id VARCHAR(50) NOT NULL,       -- 业务表主键
    action VARCHAR(10) DEFAULT 'upsert',  -- 操作类型: upsert/delete
    text_snapshot TEXT NULL,              -- 文本快照（delete 时可为空）
    status VARCHAR(20) DEFAULT 'pending', -- 状态: pending/processing/success/failed/waiting_enrich
    retry_count INT DEFAULT 0,            -- 已重试次数
    max_retry INT DEFAULT 3,              -- 最大重试次数
    error_msg VARCHAR(500) NULL,          -- 失败原因
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_status_created (status, created_at),  -- 调度器查询用
    INDEX idx_source (source, source_id),           -- 幂等性检查用
    INDEX idx_user (user_id)                        -- 用户维度查询
);
```

---

## 第九章 向量检索（Retrieval）

### 9.1 检索的完整流程

当用户在 AI 对话中提问时，检索流程如下：

```
用户问题: "我之前拍的B超照片在哪？"
    │
    ▼
[步骤1] 问题重写（Query Rewriting）
    │  LLM 将口语化问题重写为更适合检索的表述
    │  "用户之前的B超照片记录和超声检查图片"
    │
    ▼
[步骤2] 向量化问题
    │  调用 text-embedding-v3 模型
    │  将重写后的问题转换为 1024 维向量
    │
    ▼
[步骤3] 双区检索
    │  ├── 区1: 在 user_id = 当前用户 的数据中搜索（私有数据）
    │  └── 区2: 在 user_id = -1 的数据中搜索（全局百科）
    │
    ▼
[步骤4] 合并排序
    │  将两个区的搜索结果合并
    │  按相似度分数从高到低排序
    │  取 top_k 条（默认 10 条）
    │
    ▼
[步骤5] 格式化返回
    │  返回: [
    │    "【相关片段 1，相似度：0.9234】\n...",
    │    "【相关片段 2，相似度：0.8876】\n...",
    │    ...
    │  ]
```

### 9.2 双区检索的详细算法

```python
def _search_rag_collection(q_vec, top_k, user_id_filter=None):
    all_hits = []

    if user_id_filter is not None and user_id_filter > 0:
        # 有用户ID：同时检索用户区和百科区
        for uid in [user_id_filter, GLOBAL_USER_ID]:  # GLOBAL_USER_ID = -1
            search_res = milvus.search(
                collection_name="yunji_rag",
                data=[q_vec],
                limit=min(top_k, 20),  # 每个区最多取 20 条
                filter=f"user_id == {uid}",  # 按 user_id 过滤
            )
            # 收集结果...

    else:
        # 无用户ID：只检索百科区
        search_res = milvus.search(
            collection_name="yunji_rag",
            data=[q_vec],
            filter=f"user_id == {GLOBAL_USER_ID}",
        )

    # 合并所有结果，按相似度降序排序，取 top_k 条
    all_hits.sort(key=lambda x: x["similarity_score"], reverse=True)
    return all_hits[:top_k]
```

**为什么每个区先取 20 条再合并？**

如果 top_k=10，用户区取 20 条 + 百科区取 20 条 = 最多 40 条候选，再取前 10 条。这确保了最终结果中用户私有数据和百科数据的比例是**按质量排序**的，而不是强制各占一半。

### 9.3 相似度分数的含义

Milvus 使用内积（IP）作为相似度度量，返回的 `distance` 值就是相似度分数：

| 分数范围 | 含义 |
|---------|------|
| > 0.8 | 非常相似，几乎就是同一件事 |
| 0.6-0.8 | 比较相关 |
| 0.4-0.6 | 有一定关联 |
| < 0.4 | 关联性较弱 |

---

## 第十章 问题重写（Query Rewriting）

### 10.1 为什么需要重写

用户的提问往往是口语化的、模糊的：

| 用户原话 | 直接检索的问题 | 重写后更适合检索 |
|---------|-------------|----------------|
| "我之前拍的B超照片呢？" | "我之前拍的B超照片呢？" | "用户之前的B超照片记录和超声检查图片" |
| "最近身体怎么样？" | "最近身体怎么样？" | "用户近期的身体健康状况和体检记录" |
| "有什么要注意的？" | "有什么要注意的？" | "孕期的注意事项和健康指南" |

直接用口语化问题去检索，可能匹配不到最相关的内容。通过 LLM 重写，可以让检索词更精准。

### 10.2 重写算法

```python
async def rewrite_query(q: str) -> str:
    prompt = f"将下面用户问题重写为适合向量检索的政策问题，只输出一句话：\n{q}"
    try:
        r = clients.llm.chat.completions.create(
            model="qwen-plus",          # 使用通义千问 Plus 模型
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,            # 低温度 = 更确定性的输出
            max_tokens=60               # 限制输出长度，只要一句话
        )
        return r.choices[0].message.content.strip()
    except:
        return q  # 如果 LLM 调用失败，降级使用原始问题
```

**关键参数解释：**

- `temperature=0.1`：温度越低，模型输出越确定、越保守。对于重写任务，我们希望结果稳定可靠，不需要创造性。
- `max_tokens=60`：重写结果应该是一句简洁的话，不需要长篇大论。

---

## 第十一章 上下文注入与 LLM 生成

### 11.1 检索结果如何注入到 AI 对话中

这是 RAG 最关键的一步：把检索到的参考资料"喂"给大模型。

```java
// AiController.chatStream() - 第 674-690 行
String ragContext = ragService.getRelevant(questionForStream, userId, true);

if (ragContext != null && !ragContext.isBlank()
    && !ragContext.contains("暂未找到")
    && !ragContext.contains("不可用")
    && !ragContext.contains("异常")) {

    // 将检索结果追加到 system prompt 中
    systemPrompt = systemPrompt
        + "\n\n参考以下相关内容（回答时可结合使用）：\n"
        + ragContext
        + "\n\n要求："
        + "1) 回复中绝对不要输出任何图片URL或![图片](...)语法"
        + "2) 若检索结果中包含图片信息，用文字告诉用户找到了相关照片"
        + "3) 文件链接用 Markdown 链接输出：[点击查看](文件URL)"
        + "4) 用户若在找/搜/查某类内容，请根据检索结果用文字说明";
}
```

### 11.2 最终发给 LLM 的 Prompt 结构

```
┌─────────────────────────────────────────────────┐
│ System Prompt（系统提示词）                        │
│                                                 │
│ 你是孕期宝——多模态情感记忆智能胎语时光系统 AI 助手，温暖、细腻、有同理心...         │
│                                                 │
│ ── 参考以下相关内容（回答时可结合使用）──           │
│                                                 │
│ 【相关片段 1，相似度：0.9234】                    │
│ 2026年4月10日 记录：今天第一次感受到了胎动...       │
│                                                 │
│ ========================================        │
│                                                 │
│ 【相关片段 2，相似度：0.8876】                    │
│ 产检报告：胎儿双顶径 56mm，股骨长 42mm...         │
│                                                 │
│ ========================================        │
│                                                 │
│ 要求：不输出图片URL...                            │
├─────────────────────────────────────────────────┤
│ User Message（用户消息）                          │
│                                                 │
│ 我最近身体怎么样？                                 │
└─────────────────────────────────────────────────┘
```

LLM 看到了用户的提问 + 检索到的相关记录，就能给出个性化的回答：

> "根据你最近的记录来看，4月10日你第一次感受到了宝宝的胎动，这真是太令人开心了！4月8日的产检报告也显示宝宝发育得很好，双顶径56mm、股骨长42mm都在正常范围内呢。最近的心情看起来也不错，继续保持好心情哦！"

### 11.3 什么情况下不调用 RAG

| 场景 | 是否调用 RAG | 原因 |
|------|-------------|------|
| 普通对话 | 调用 | 可能涉及用户过去的记录 |
| 情景演绎 | **不调用** | 情景演绎是 AI 扮演角色对话，不需要检索真实记录 |
| 检索结果为空 | 不注入 | RAG 返回"暂未找到"，则不加额外上下文，AI 自由回答 |
| RAG 服务异常 | 不注入 | 捕获异常后降级为普通对话，不影响用户体验 |

---

## 第十二章 智能图片追加

### 12.1 问题

当用户问"我之前拍的B超照片呢？"，RAG 会检索到包含图片 URL 的记录。但图片不应该直接出现在 AI 的文字回复中，而应该在回复结束后单独追加展示。

### 12.2 解决方案

```java
// 步骤1：从 RAG 检索结果中提取图片 URL
imageUrlsFromRag.addAll(extractImageUrlsFromRagContext(ragContext));

// 步骤2：判断用户是否真的想看照片
boolean userAskedForPhotos = userWantsToSeePhotos(safeQuestion);

// 步骤3：AI 回复流式结束后，按需追加图片
if (!streamFailed && userAskedForPhotos && !imageUrlsFromRag.isEmpty()) {
    for (String url : imageUrlsFromRag) {
        ragImageAppend.append("\n\n![图片](").append(url).append(")");
    }
}
```

### 12.3 图片 URL 提取算法

```java
private List<String> extractImageUrlsFromRagContext(String ragContext) {
    // 模式1: [URL] https://... 或 【URL】https://...
    Pattern urlLabel = Pattern.compile("(?:\\[URL\\]|【URL】)\\s*(https?://[^\\s\\]\\)]+)");

    // 模式2: 路径中包含 /photo/ 的链接
    Pattern photoUrl = Pattern.compile("(https?://[^\\s]*/photo/[^\\s]+)");

    // 模式3: 常见图片扩展名 (.jpg, .png, .webp 等)
    Pattern extUrl = Pattern.compile("(https?://[^\\s]+\\.(?:jpg|jpeg|png|gif|webp|bmp))");

    // 三种模式合并去重
}
```

### 12.4 用户意图识别

```java
private boolean userWantsToSeePhotos(String question) {
    String lower = question.toLowerCase();

    // 正则匹配各种表达方式：
    // "找/搜/查/看 图/照片/图片" → true
    // "图/照片/图片 找/搜/查/看" → true
    // "看下/看看/想看 图/照片" → true
    // "之前的/以前的 图/照片" → true
    // "图呢/照片呢/有图吗" → true

    if (lower.matches(".*(找|搜|查|看|要|发|给我|有没有|展示|显示|调出|翻出).*(图|照片|图片|相片|照).*"))
        return true;
    // ... 更多模式
    return false;
}
```

这个设计的巧妙之处：如果用户只是随便聊天说了一句"今天天气不错"，不会把检索到的照片硬塞进去，只有用户**明确表达要看照片**时才追加。

---

## 第十三章 数据删除与同步

### 13.1 问题

当用户删除了一条记录，MySQL 中的数据删除了，但 Milvus 中的向量还在。如果不清理，用户下次检索时可能会看到已删除的内容。

### 13.2 解决方案

```java
// MemoServiceImpl.deleteMemo() - 删除备忘录时
// 1. 提交删除任务
embedTaskService.submitDelete(memo.getUserId(), "memo", String.valueOf(memoId));

// 2. 如果是照片类型，还要删除 image_desc 的向量
if ("photo".equals(memo.getType())) {
    embedTaskService.submitDelete(memo.getUserId(), "image_desc", String.valueOf(memoId));
}
```

```python
# Python RAG 服务 - 删除向量
@app.delete("/api/v1/delete")
async def delete_vectors(source: str, source_id: str):
    # 按 source + source_id 过滤删除
    filter_expr = f'source == "{source}" and source_id == "{source_id}"'
    clients.milvus.delete(collection_name="yunji_rag", filter=filter_expr)
```

### 13.3 编辑记录时的处理

用户编辑一条记录时，采用**覆盖策略**（upsert）：

```
旧记录: "今天心情不错" → 向量A (memo, source_id=123)
    │
    ▼ 用户编辑
新记录: "今天心情非常好，宝宝也踢我了" → 向量B (memo, source_id=123)
```

新向量会覆盖旧向量（相同 source + source_id），因为 EmbedTaskServiceImpl 的 `submitUpsert` 会先查找是否有同 source_id 的 pending 任务，有则更新文本快照。

---

## 第十四章 AI 主动检索（定时任务）

除了用户主动提问触发检索外，孕期宝——多模态情感记忆智能胎语时光系统还有几个定时任务会**主动调用 RAG 检索**：

### 14.1 主动破冰（ProactiveIceBreak）

```java
// 每 3 天检测一次不活跃用户，发送关怀消息
@Scheduled(cron = "0 0 20 * * ?")  // 每天 20:00
public void checkAndSendIceBreak() {
    // 找到 3 天未活跃的孕妇用户
    // 调用 RAG 检索她最近的记录
    String rag = ragService.getRelevant("最近一周记录 心情 体重 日记", creatorUserId, true, 5);
    // 基于检索到的内容，生成个性化关怀消息
}
```

### 14.2 家庭任务生成

```java
// 生成本周家庭任务时，检索近期记录作为上下文
String rag = ragService.getRelevant("近期记录 孕周 产检 陪伴", creatorId, true, 5);
if (rag != null && !rag.contains("异常")) {
    recentSummary = rag.length() > 400 ? rag.substring(0, 400) : rag;
}
// 将 recentSummary 塞入任务生成提示词，使任务更贴合用户实际情况
```

---

## 第十五章 多源异构数据统一处理

### 15.1 "多源异构"是什么意思

**多源**：数据来自不同的功能模块（备忘录、对话、产检报告、图片理解等）

**异构**：数据格式各不相同（纯文本、语音转文字、图片描述、PDF 提取文本、带 URL 的混合文本）

### 15.2 统一处理方案

孕期宝——多模态情感记忆智能胎语时光系统通过 `embed_task` 表实现了多源异构数据的**统一入口**：

![图8：多源异构数据统一处理](rag-diagrams/08-多源异构统一处理.png)

### 15.3 各数据源的嵌入文本格式规范

| source | 嵌入文本格式 | 示例 |
|--------|------------|------|
| `memo` (文字) | `标题\n正文` | `"第一次胎动\n今天下午感受到了..."` |
| `memo` (语音) | `标题\n[URL] 音频链接` | `"宝宝踢我了\n[URL] https://...voice/123.mp3"` |
| `memo` (PDF) | `提取文本\n[URL] 文件链接` | `"产检报告正文...\n[URL] https://...file/report.pdf"` |
| `image_desc` | `AI描述，用户描述，[URL] 图片链接` | `"孕妇触碰腹部照片，B超检查记录，[URL] https://...photo/456.jpg"` |
| `message` | `消息原文` | `"今天去做了产检，一切正常"` |
| `pdf` (产检) | `PDF 提取的全文` | `"产检报告\n检查日期: ...\n胎儿双顶径: ..."` |

---

## 第十六章 评估指标体系

### 16.1 评估维度总览

孕期宝——多模态情感记忆智能胎语时光系统为 RAG 系统定义了 **6 大评估维度、30 项具体指标**：

| 维度 | P0 核心指标 | P1 重要指标 | P2 参考指标 |
|------|------------|------------|------------|
| **大模型响应** | TTFT < 500ms | 生成速度 > 20 tokens/s | 上下文窗口利用率 |
| **检索质量** | 召回率 > 90% | 精确率 > 85% | 文档覆盖率 |
| **生成质量** | 事实准确性 > 95% | 相关性 > 90% | 一致性 |
| **Embedding** | 单条 < 100ms | 批量 > 100 条/秒 | 轮廓系数 > 0.5 |
| **提示词效果** | 模板覆盖率 100% | A/B 测试提升 > 10% | 动态提示词命中率 |
| **流式响应** | SSE 连接成功率 > 99% | 首包延迟 < 1s | 重连成功率 |

### 16.2 关键指标解释（面向初学者）

#### TTFT（Time To First Token）

从用户发送问题到 AI 输出第一个字的时间。用户感觉的"响应速度"主要取决于这个指标。

```
用户发送问题 ──────────────────→ AI 输出第一个字
              ←──── TTFT ────→
```

#### 召回率（Recall@K）

知识库中有 100 条与用户问题相关的文档，检索返回了 K 条，其中有多少条是真正相关的。

```
知识库中有 10 条相关文档
检索返回了 10 条（top_k=10）
其中 9 条是真正相关的

召回率 = 9 / 10 = 90%
```

#### 精确率（Precision@K）

检索返回的 K 条结果中，有多少条是真正相关的。

```
检索返回了 10 条
其中 9 条是真正相关的，1 条不相关

精确率 = 9 / 10 = 90%
```

#### 生成速度（Tokens/Second）

AI 每秒能输出多少个 token（大约 0.5-1 个中文字）。

```
20 tokens/s ≈ 每秒 10-20 个中文字
```

#### 事实准确性

AI 的回答中有多少内容是事实正确的。对于孕期健康场景，这个指标至关重要——错误的孕期建议可能影响母婴健康。

---

## 第十七章 关键配置参数一览

### 17.1 Python RAG 服务配置

| 参数 | 值 | 所在文件 |
|------|-----|---------|
| 服务端口 | 8004 | app.py |
| Milvus 地址 | `http://localhost:19530` | app.py |
| Milvus Token | `root:Milvus` | app.py |
| 集合名称（百科） | `yunji` | app.py |
| 集合名称（RAG） | `yunji_rag` | app.py |
| 向量维度 | 1024 | app.py |
| 分块大小 | 1500 字符 | app.py |
| 分块重叠 | 100 字符 | app.py |
| Embedding 模型 | `text-embedding-v3` | app.py |
| 问题重写模型 | `qwen-plus` | app.py |
| 全局数据 user_id | -1 | app.py |
| 检索默认 top_k | 10 | app.py |
| 文本截断上限 | 10000 字符 | app.py |
| 检索结果文本截断 | 1500 字符 | app.py |

### 17.2 Java 后端配置

| 参数 | 值 | 所在文件 |
|------|-----|---------|
| RAG 服务地址 | `http://42.192.61.108:8004` | RagService.java |
| HTTP 连接超时 | 30 秒 | RagService.java |
| HTTP 读取超时 | 120 秒 | RagService.java |
| 调度扫描间隔 | 10 秒（fixedDelay） | EmbedTaskRunner.java |
| 批量处理大小 | 50 条 | EmbedTaskRunner.java |
| 最大重试次数 | 3 次 | EmbedTaskServiceImpl.java |
| LLM 模型 | `gpt-5.2` | application.yml |
| LLM API 地址 | `https://api.xty.app` | application.yml |

### 17.3 Milvus 集合配置

| 参数 | 值 |
|------|-----|
| 集合名称 | `yunji_rag` |
| 主键 | `id` (INT64, 自增) |
| 向量字段 | `vector` (FLOAT_VECTOR, 1024维) |
| 索引类型 | AUTOINDEX |
| 相似度度量 | IP（内积） |
| 一致性级别 | Strong（强一致性） |

---

## 附录 涉及的全部代码文件

### Python RAG 服务

| 文件 | 说明 |
|------|------|
| `backend/src/main/resources/py/app.py` | RAG 服务主程序（FastAPI，端口 8004） |

### Java 后端

| 文件 | 说明 |
|------|------|
| `common/RagService.java` | RAG HTTP 客户端（检索、嵌入、删除） |
| `entity/EmbedTask.java` | 嵌入任务实体类 |
| `service/EmbedTaskService.java` | 嵌入任务服务接口 |
| `service/impl/EmbedTaskServiceImpl.java` | 嵌入任务服务实现 |
| `mapper/EmbedTaskMapper.java` | 嵌入任务 MyBatis Mapper |
| `scheduler/EmbedTaskRunner.java` | 嵌入任务定时调度器 |
| `controller/AiController.java` | AI 对话控制器（RAG 集成、图片追加） |
| `controller/MemoController.java` | 记录控制器（各类记录的嵌入提交） |
| `service/impl/MemoServiceImpl.java` | 记录服务（删除时同步删除向量） |
| `service/impl/MessageServiceServiceImpl.java` | 消息服务（用户消息嵌入） |
| `service/impl/CheckReportServiceImpl.java` | 产检报告服务（PDF 嵌入） |
| `service/impl/ProactiveIceBreakServiceImpl.java` | 主动破冰服务（RAG 检索用户记录） |
| `service/impl/FamilyTaskServiceImpl.java` | 家庭任务服务（RAG 检索上下文） |

### SQL

| 文件 | 说明 |
|------|------|
| `resources/sql/migration_v39_embed_task.sql` | embed_task 建表 SQL |
| `resources/sql/db-all.sql` (第 392 行) | embed_task 表定义 |

### 文档

| 文件 | 说明 |
|------|------|
| `docs/evaluation/ai-rag-evaluation.md` | AI/RAG 评估方案（30 项指标） |
| `docs/evaluation/vector-database-evaluation.md` | 向量数据库评估方案（26 项指标） |
| `docs/03-技术文档.md` | 系统技术文档（RAG 架构部分） |
| `docs/外部数据扩展技术方案.md` | 外部数据源扩展规划 |
| `docs/多源异构数据处理详细文档.md` | 多源异构数据处理详细设计 |
| `resources/prompts/pregnancy.json` | 38 个 AI 提示词模板 |

---

**文档版本**: v1.0
**编写日期**: 2026-04-12
**基于代码版本**: commit 9b74308
