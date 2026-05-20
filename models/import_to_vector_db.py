import json
import os
import gc
from sentence_transformers import SentenceTransformer
import chromadb

# ================= 配置区域 =================
INPUT_FILE = r'dataset/zhenghe_kb_for_vectordb.jsonl'
DB_PERSIST_DIR = r'vector_db/chroma_db'
COLLECTION_NAME = 'maternal_health_knowledge'

# 使用更轻量的中文嵌入模型，减少内存占用
EMBEDDING_MODEL_NAME = 'shibing624/text2vec-base-chinese'

# 减小批次大小，CPU模式下建议 8-16
BATCH_SIZE = 8

# 进度文件（用于断点续传）
PROGRESS_FILE = r'vector_db/import_progress.json'
# =========================================

def load_progress():
    """加载进度"""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"last_processed": -1, "total_count": 0}

def save_progress(last_processed, total_count):
    """保存进度"""
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump({"last_processed": last_processed, "total_count": total_count}, f)

# ================= 1. 加载数据 =================
print(f"📂 正在加载数据：{INPUT_FILE} ...")
if not os.path.exists(INPUT_FILE):
    print(f"❌ 错误：找不到文件 {INPUT_FILE}")
    exit(1)

# ================= 1. 加载数据 (jsonl格式：每行一个JSON对象) =================
print(f"📂 正在加载数据：{INPUT_FILE} ...")
if not os.path.exists(INPUT_FILE):
    print(f"❌ 错误：找不到文件 {INPUT_FILE}")
    exit(1)

data_list = []
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            data_list.append(json.loads(line))

total_items = len(data_list)
print(f"✅ 成功加载 {total_items} 条数据。")

# ================= 2. 加载进度 =================
progress = load_progress()
start_index = progress["last_processed"] + 1
print(f"📍 断点续传：从第 {start_index} 条开始处理")

# ================= 3. 初始化 Embedding 模型 =================
print(f"🤖 正在加载 Embedding 模型：{EMBEDDING_MODEL_NAME} ...")
try:
    model = SentenceTransformer(
        EMBEDDING_MODEL_NAME,
        device='cpu',
        trust_remote_code=True
    )
    print(f"✅ 模型加载完成 (设备：CPU)。")
except Exception as e:
    print(f"❌ 模型加载失败：{e}")
    exit(1)

# ================= 4. 初始化向量数据库 =================
print(f"💾 正在初始化向量数据库 (路径：{DB_PERSIST_DIR}) ...")
os.makedirs(DB_PERSIST_DIR, exist_ok=True)

client = chromadb.PersistentClient(path=DB_PERSIST_DIR)

# 如果从头开始，删除旧集合
if start_index == 0:
    try:
        client.delete_collection(COLLECTION_NAME)
        print("🗑️ 已清空旧集合。")
    except:
        pass

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)

existing_count = collection.count()
print(f"📊 集合中已有 {existing_count} 条数据。")

# ================= 5. 批量向量化并导入 =================
print(f"🚀 开始向量化并导入 (共 {total_items} 条)...")

# ID去重计数器
id_counter = {}

for i in range(start_index, total_items, BATCH_SIZE):
    batch_data = data_list[i: min(i + BATCH_SIZE, total_items)]

    ids = []
    documents = []
    metadatas = []

    for item in batch_data:
        try:
            original_id = str(item.get('id', 'unknown'))
            if original_id in id_counter:
                id_counter[original_id] += 1
                doc_id = f"{original_id}_{id_counter[original_id]}"
            else:
                id_counter[original_id] = 1
                doc_id = original_id

            topic = item.get('topic', '') or ''
            content = item.get('content', '') or ''
            text_content = f"[{topic}] {content}"

            meta = {
                "original_id": original_id,
                "type": item.get('type', 'unknown'),
                "source": item.get('source', 'unknown'),
                "target_audience": item.get('target_audience', 'general'),
                "pregnancy_stage": item.get('pregnancy_stage', 'all_stages'),
                "region_level": item.get('region_level', 'national')
            }

            ids.append(doc_id)
            documents.append(text_content)
            metadatas.append(meta)

        except Exception as item_err:
            print(f"⚠️ 处理单条数据出错: {item_err}")
            continue

    if not documents:
        continue

    # 生成向量
    try:
        embeddings = model.encode(
            documents,
            normalize_embeddings=True,
            show_progress_bar=False,
            batch_size=4  # 再减小内部批次
        ).tolist()

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
    except Exception as e:
        print(f"❌ 批次 {i} 处理失败: {e}")
        # 保存进度后退出，方便用户排查
        save_progress(i - 1, total_items)
        print("💾 已保存进度，可修复问题后重新运行。")
        del embeddings
        gc.collect()
        exit(1)

    # 清理内存
    del embeddings
    gc.collect()

    # 保存进度
    last_idx = i + len(batch_data) - 1
    save_progress(last_idx, total_items)

    # 进度打印
    processed = last_idx + 1
    pct = (processed / total_items) * 100
    print(f"   进度：{processed}/{total_items} ({pct:.1f}%)")

# 清理进度文件
if os.path.exists(PROGRESS_FILE):
    os.remove(PROGRESS_FILE)

print("\n✅ 数据导入全部完成！")
print(f"📍 数据库位置：{os.path.abspath(DB_PERSIST_DIR)}")
print(f"📊 集合总条数：{collection.count()}")

# ================= 6. 测试检索 =================
print("\n--- 🧪 快速检索测试 ---")
test_queries = [
    "金寨县的孕妇建档有什么要求？",
    "孕早期唐氏筛查怎么做？",
    "妊娠期糖尿病的诊断标准"
]

for query in test_queries:
    print(f"\n❓ 问题：{query}")
    try:
        query_embedding = model.encode([query], normalize_embeddings=True).tolist()
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=2,
            include=["documents", "metadatas", "distances"]
        )

        if results['documents'] and results['documents'][0]:
            for j, doc in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][j]
                dist = results['distances'][0][j]
                print(f"   [Top-{j+1}] 相似度: {1-dist:.4f} | {meta['original_id']}")
        else:
            print("   ⚠️ 未找到相关结果。")
    except Exception as e:
        print(f"   ❌ 检索出错: {e}")

print("\n💡 完成！")
