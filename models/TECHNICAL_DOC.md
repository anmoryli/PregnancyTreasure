# Phi3 产科医生助手技术文档

本文档面向二次开发者，描述本仓库的整体架构、数据与训练流水线、RAG 向量库、推理运行方式与常见问题排查。

## 项目概览

- **目标**：基于微软 `Phi-3` 指令模型，通过 **LoRA/QLoRA 微调**构建“产科医生助手”，并提供两种推理形态：
  - **纯 LoRA 聊天**（不接知识库）：`chat_terminal.py`
  - **RAG + LoRA**（接入本地向量库）：`rag_chat_lora.py`
- **主要技术栈**
  - **LLM 推理/训练**：`transformers` + `peft` +（可选）`bitsandbytes` 4-bit
  - **微调框架**：`LLaMA-Factory/`（作为子目录引入）
  - **向量检索**：`ChromaDB`（本地持久化）+ `sentence-transformers`（Embedding）

## 目录结构（顶层）

仓库根目录关键文件（不含 `LLaMA-Factory/` 的内部结构）：

- **模型与推理**
  - `phi3.py`：从 Hugging Face 下载 Phi-3 基座模型到 `./phi3_model/`
  - `run_phi3.py`：验证官方模型能否在当前环境跑通（含 4-bit 量化尝试）
  - `test_infer.py`：强制离线、本地加载方式验证 `phi3_model/` 是否可推理
  - `chat_terminal.py`：**Phi-3 + LoRA** 终端多轮对话（保留最近 5 轮历史）
  - `rag_chat_lora.py`：**RAG（Chroma）+ Embedding + Phi-3 + LoRA** 终端问答
- **数据准备（训练 / 知识库）**
  - `download_and_convert.py`：从 HF 下载 `PregnancyBotConvo` 并转成 ShareGPT 风格 `jsonl`
  - `translate_and_prepare.py`：术语映射/本地化的“示例脚本”（当前主要是操作提示，未实现完整翻译）
  - `clean_data.py`：对 `jsonl` 做领域过滤与可疑项标记
  - `preprocess_data.py`：把 `jsonl` 转为标准 `json` 列表，并**推断/增强元数据**
  - `import_to_vector_db.py`：将 `pregnancy_kb_processed.json` 向量化导入 ChromaDB
  - `ingest_data.py`：早期/实验性 CSV→Chroma 的脚本（当前包含冗余/占位逻辑，参考用途）
  - `fix_and_convert.py`：对合并数据 `dataset/zhenghe.jsonl` 做缺字段修复 + 转训练 `messages`
  - `zhengduan.py`：诊断合并数据中 “content 为空/JSON 错误” 导致的数据流失
  - `zhenghe.py`：将 `wanchengzhenghe.jsonl` 转成“百炼”训练数据 `bailian_final.jsonl`
- **目录**
  - `dataset/`：数据目录（训练/知识库原始与中间产物）
  - `phi3_model/`：基座模型目录（下载到本地的 HF snapshot）
  - `saves/`：LoRA 训练输出目录（checkpoint、adapter 等）
  - `vector_db/`：ChromaDB 持久化目录（默认 `vector_db/chroma_db/`）

## 环境与依赖

### Python / GPU

- **Python**：建议 `>= 3.10`
- **GPU**：NVIDIA CUDA（建议显存 \(\ge 8\)GB；显存不足时可启用 4-bit）

### 依赖安装

根目录 `requirements.txt` 固定了依赖版本（包含 CUDA 12.1 的 PyTorch 轮子索引）。

在 PowerShell 中：

```bash
pip install -r requirements.txt
```

> 注意：`bitsandbytes` 在 Windows 上可能出现安装/运行兼容性差异；如果不可用，可回退到 FP16（但更吃显存）。

## 关键配置项（路径与一致性要求）

### 本地基座模型与 LoRA 权重路径

`chat_terminal.py` 与 `rag_chat_lora.py` 都使用类似配置：

- **BASE_MODEL_PATH**：基座模型（本地）目录，例如 `F:\Phi3\phi3_model`
- **ADAPTER_PATH**：LoRA 训练输出目录，例如 `F:\Phi3\saves\Phi-3-4B-4k-Instruct\lora\train_...`

### 向量库配置（RAG 模式）

`rag_chat_lora.py` 的关键常量：

- **DB_PERSIST_DIR**：`vector_db/chroma_db`
- **COLLECTION_NAME**：`maternal_health_knowledge`
- **EMBEDDING_MODEL_NAME**：`BAAI/bge-m3`
- **RETRIEVAL_DISTANCE_THRESHOLD**：默认 `0.55`（Chroma cosine distance；越小越相似）

**强一致性要求**：

- `import_to_vector_db.py` 的 `EMBEDDING_MODEL_NAME` 必须与 `rag_chat_lora.py` 完全一致，否则会出现“同一句话检索结果很差/阈值过滤后无结果”的现象。

## 运行与使用

### 1）下载基座模型（可选）

使用 `phi3.py` 下载到 `./phi3_model/`：

```bash
python phi3.py
```

### 2）纯 LoRA 聊天（不接知识库）

编辑 `chat_terminal.py` 顶部路径后运行：

```bash
python chat_terminal.py
```

实现要点：

- 4-bit 量化加载基座模型（`BitsAndBytesConfig(load_in_4bit=True, nf4, double_quant)`）
- **不合并** LoRA 权重：通过 `PeftModel.from_pretrained(...)` 包装推理
  - 该仓库明确避免 `merge_and_unload`，因为 **对 4-bit 模型合并容易导致精度严重损失/乱码/大量 0**
- 简易多轮记忆：保留最近 `MAX_HISTORY_TURNS = 5` 轮对话（避免上下文过长导致 OOM）

### 3）构建知识库向量数据库（RAG 需要）

推荐的知识库加工流水线（从 `jsonl` 到 ChromaDB）：

1. **清洗（可选）**：`clean_data.py`
   - 输入：`dataset/pregnancy_kb_clean.jsonl`
   - 输出：`dataset/cleaned_2.jsonl`
2. **预处理并增强元数据**：`preprocess_data.py`
   - 输入：`dataset/pregnancy_kb_clean.jsonl`
   - 输出：`dataset/pregnancy_kb_processed.json`（标准 JSON 列表）
   - 处理：推断 `region_level / target_audience / pregnancy_stage` 等字段，并在 `content` 开头插入地域标签（如“【国家级】”）
3. **导入向量库**：`import_to_vector_db.py`
   - 输入：`dataset/pregnancy_kb_processed.json`
   - 输出：本地 ChromaDB（默认 `vector_db/chroma_db/`）
   - Embedding：`BAAI/bge-m3`（会首次自动下载）

执行：

```bash
python preprocess_data.py
python import_to_vector_db.py
```

> `import_to_vector_db.py` 会在导入后做 3 个检索问题的快速自检，并打印相似度（\(1 - distance\)）。

### 4）RAG + LoRA 聊天（接入知识库）

确保已经完成“构建向量库”，并修改 `rag_chat_lora.py` 的路径与 DB 配置后运行：

```bash
python rag_chat_lora.py
```

RAG 运行时策略（核心逻辑）：

- **闲聊跳过检索**：命中 `CHITCHAT_KEYWORDS` 时直接生成
- **阈值过滤**：检索返回的 `distances` 若大于 `RETRIEVAL_DISTANCE_THRESHOLD` 会被丢弃
- **无资料即拒答**：当过滤后没有上下文时，使用 `FORCE_REFUSAL_PROMPT` 强制拒答，避免“靠模型记忆编造医疗建议”
- **二次保险拦截**：若输出含明显幻觉触发词 `HALLUCINATION_TRIGGERS`，强制替换为安全提示

## 训练（LoRA/QLoRA）说明

本仓库将 `LLaMA-Factory/` 作为子目录引入，训练流程以 LLaMA-Factory 的配置驱动为主（详见其 README 与 `examples/`）。

### 训练数据格式

仓库中的多个脚本最终都会转成类似结构（ShareGPT 风格的 `messages`）：

```json
{"messages":[
  {"role":"system","content":"..."},
  {"role":"user","content":"..."},
  {"role":"assistant","content":"..."}
]}
```

例如：

- `download_and_convert.py`：把 HF 数据集转为 ShareGPT `jsonl`
- `fix_and_convert.py`：对 `dataset/zhenghe.jsonl` 修复后输出可训练 `jsonl`

### 训练输出

LoRA 训练产物默认位于根目录 `saves/` 下的时间戳训练目录（例如 `saves/Phi-3-4B-4k-Instruct/lora/train_.../`）。

推理阶段通过：

- `BASE_MODEL_PATH` 加载基座
- `ADAPTER_PATH` 动态加载 LoRA Adapter

## 数据处理脚本说明（补充）

### `translate_and_prepare.py`

当前脚本定位更像“流程提示与术语映射表模板”，其 `translate_text()` 目前直接返回原文，并未实现稳定的自动翻译（医疗场景不建议低质量机器翻译直接入训）。

### `zhengduan.py` / `fix_and_convert.py` / `zhenghe.py`

这组脚本用于“合并数据集”的质量诊断、修复与多平台格式输出：

- `zhengduan.py`：统计 `content` 为空、JSON 解析失败等问题来源
- `fix_and_convert.py`：自动补齐缺失 `id/topic/content`，对空正文生成安全兜底内容，并输出可训练 `messages`
- `zhenghe.py`：将修复后的数据转换为“百炼”训练数据（添加类型指令、随机提问模板）

## 常见问题（Troubleshooting）

### 1）`CUDA out of memory`

- 减小 `max_new_tokens`（`chat_terminal.py` / `rag_chat_lora.py` 中可调）
- 减少历史轮数（`chat_terminal.py` 的 `MAX_HISTORY_TURNS`）
- 优先启用 4-bit（`bitsandbytes` 可用时）
- 重启进程释放显存碎片；本项目已在循环中调用 `torch.cuda.empty_cache()` + `gc.collect()` 做缓解

### 2）输出出现大量 `0` 或乱码

- 典型原因：**对 4-bit 量化模型合并 LoRA 权重**导致精度崩坏
- 本仓库推理脚本默认不合并；请检查你是否在其它分支/脚本里调用了 `merge_and_unload`

### 3）RAG 总是“无相关参考资料”

重点排查：

- `import_to_vector_db.py` 与 `rag_chat_lora.py` 的 `EMBEDDING_MODEL_NAME` 是否一致
- `DB_PERSIST_DIR / COLLECTION_NAME` 是否指向同一个库
- 阈值是否过严：`RETRIEVAL_DISTANCE_THRESHOLD` 可适当调大（代价是更容易引入不相关片段）

## 安全与免责声明（开发者视角）

医疗场景建议默认“保守”：

- **无资料即拒答**：RAG 未命中时不要让模型自由发挥
- **输出拦截**：对明显无意义词、伪造药物名、或高风险建议做拦截/提醒
- **线上使用**：若要提供 Web/API 服务（依赖中包含 `fastapi/uvicorn/sse-starlette`），建议增加审计日志、用户提示与紧急就医指引

