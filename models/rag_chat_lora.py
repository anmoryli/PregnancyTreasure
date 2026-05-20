import torch
import os
import gc
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from peft import PeftModel
import chromadb
from sentence_transformers import SentenceTransformer

# ================= 1. 配置区域 =================
BASE_MODEL_PATH = r"F:\Phi3\phi3_model"
ADAPTER_PATH = r"F:\Phi3\saves\Phi-3-4B-4k-Instruct\lora\train_2026-04-11-19-57-36"

# 向量数据库配置
DB_PERSIST_DIR = r'vector_db/chroma_db'
COLLECTION_NAME = 'maternal_health_knowledge'

# 【关键】必须与导入时使用的模型完全一致！
EMBEDDING_MODEL_NAME = 'shibing624/text2vec-base-chinese'

# 【安全阈值】Chroma Cosine Distance: 0 (相同) ~ 2 (完全不同)
RETRIEVAL_DISTANCE_THRESHOLD = 0.80

# 【闲聊关键词】命中这些词将跳过检索，直接由模型回答
CHITCHAT_KEYWORDS = [
    "你是谁", "你会什么", "你能做什么", "你好", "介绍一下你自己",
    "thanks", "thank you", "谢谢", "再见", "拜拜", "Hello", "Hi"
]

# 【危险幻觉词库】如果生成内容包含这些词，强制拦截
HALLUCINATION_TRIGGERS = [
    "胎心羊", "软件商店", "零碘", "骨盆镁", "鼠标糖尿病", "凝胶合成",
    "薛仁胰岛素", "卡尔车司素", "白色零碘哑醇", "喷注", "泼满",
    "凌清阳", "支战列", "天垂", "扫清", "平平", "挣扎", "挣扎了",
    "彼", "大全", "都扫", "都平平", "扫清看", "希望能帮到你",
    "𝔗𝔵𝔬𝔱", "𝕭𝓷", "𝒯𝔅", "Special characters"
]

# ================= 2. 初始化组件 =================
print("正在连接向量数据库...")
try:
    client = chromadb.PersistentClient(path=DB_PERSIST_DIR)
    collection = client.get_collection(name=COLLECTION_NAME)
    print(f"数据库连接成功！集合中有 {collection.count()} 条知识。")
except Exception as e:
    print(f"数据库连接失败: {e}")
    exit(1)

print(f"正在加载 Embedding 模型 ({EMBEDDING_MODEL_NAME})...")
device = 'cuda' if torch.cuda.is_available() else 'cpu'
embed_model = SentenceTransformer(EMBEDDING_MODEL_NAME, device=device)
print(f"Embedding 模型就绪 (设备：{device})。")

print("正在加载 Phi-3 + LoRA 模型...")
bnb_config = None
if torch.cuda.is_available():
    free_mem = torch.cuda.mem_get_info()[0] / 1024 ** 3
    if free_mem < 12:
        from transformers import BitsAndBytesConfig

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16
        )
        print(f"显存剩余 {free_mem:.1f}GB，启用 4-bit 量化。")

try:
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_PATH,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=False,
        _attn_implementation="eager",
        torch_dtype=torch.float16
    )
    model = PeftModel.from_pretrained(model, ADAPTER_PATH, device_map="auto", is_trainable=False)
    print("模型加载完成。")
except Exception as e:
    print(f"模型加载失败: {e}")
    exit(1)

model.eval()
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=False)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    torch_dtype=torch.float16,
    device_map="auto",
    return_full_text=False,
    do_sample=False,
    max_new_tokens=600,          # 增大，防止截断
    max_length=None,
    pad_token_id=tokenizer.pad_token_id,
    eos_token_id=tokenizer.eos_token_id
)


# ================= 3. RAG 检索函数 =================
def get_relevant_context(query, k=5):
    """检索相关上下文"""
    try:
        query_embedding = embed_model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False
        ).tolist()

        results = collection.query(
            query_embeddings=query_embedding,
            n_results=k,
            include=["documents", "metadatas", "distances"]
        )

        docs = results['documents'][0]
        metas = results['metadatas'][0]
        distances = results['distances'][0]

        if not docs:
            return ""

        print(f"   检索到 {len(docs)} 条结果:")
        for i, (doc, dist) in enumerate(zip(docs, distances)):
            stage = metas[i].get('pregnancy_stage', '通用')
            topic = metas[i].get('topic', metas[i].get('week_range', ''))
            preview = doc[:80] + "..." if len(doc) > 80 else doc
            print(f"   [{i+1}] 距离={dist:.3f} | [{stage}] {topic}")
            print(f"       内容: {preview}")

        valid_context_parts = []

        for i, doc in enumerate(docs):
            dist = distances[i]
            if dist > RETRIEVAL_DISTANCE_THRESHOLD:
                continue
            meta = metas[i]
            stage = meta.get('pregnancy_stage', '通用')
            source = meta.get('source', '未知')
            valid_context_parts.append(f"[{stage}|{source}]: {doc}")

        if len(valid_context_parts) == 0:
            print(f"   所有结果相似度低于阈值 (最大距离: {distances[0]:.2f})")
            return ""

        return "\n\n".join(valid_context_parts)

    except Exception as e:
        print(f"检索出错: {e}")
        return ""


# ================= 4. 提示词模板 =================
# 标准医学问答模板（详细版 - 避免模型乱说）
SYSTEM_PROMPT_TEMPLATE = """你是一位专业、温柔的产科医生。请根据下面的参考资料，用温暖的语气回答用户的问题。

**要求：**
1. 只使用参考资料中的信息，不要编造
2. 用序号或项目符号列出要点，结构清晰
3. 回答要实用、可操作
4. 适当引用信息来源
5. 如有不确定内容，请建议线下就医

---
参考资料：
{context}
---
用户问题：{query}

请回答：
"""

# 闲聊模板
CHITCHAT_PROMPT = """你是专业的产科医生助手。请用简短、温暖的语气回应。

用户问题：{query}
"""

# 拒答模板
FORCE_REFUSAL = "抱歉，目前的权威知识库中暂未收录该具体信息。为了您和宝宝的安全，请务必咨询线下主治医生，切勿轻信非专业建议或网络偏方。"

print("\n" + "=" * 50)
print("RAG + LoRA 系统启动成功！")
print("输入 'quit' 退出。")
print("=" * 50)

# ================= 5. 主对话循环 =================
while True:
    try:
        user_input = input("\n你: ")
    except (KeyboardInterrupt, EOFError):
        print("\n再见！祝好孕！")
        break

    if user_input.lower().strip() in ['quit', 'exit', 'q']:
        print("再见！")
        break
    if not user_input.strip():
        continue

    is_chitchat = any(keyword in user_input for keyword in CHITCHAT_KEYWORDS)

    if is_chitchat:
        print("正在回应...", end='\r')
        final_prompt = CHITCHAT_PROMPT.format(query=user_input)
    else:
        print("正在查阅知识库...", end='\r')
        context = get_relevant_context(user_input, k=5)

        if not context:
            final_prompt = FORCE_REFUSAL
        else:
            final_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context, query=user_input)
            print(f"   检索成功，上下文 {len(context)} 字符")

    messages = [{"role": "user", "content": final_prompt}]

    try:
        outputs = pipe(messages)
        response = outputs[0]['generated_text']

        if any(word in response for word in HALLUCINATION_TRIGGERS):
            response = FORCE_REFUSAL

        print(" " * 50, end='\r')
        print(f"医生: {response}")

    except Exception as e:
        print(" " * 50, end='\r')
        print(f"\n生成失败: {e}")
        if "CUDA out of memory" in str(e):
            torch.cuda.empty_cache()
            gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        gc.collect()
