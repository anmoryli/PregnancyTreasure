import pandas as pd
import chromadb
from sentence_transformers import SentenceTransformer
import os

# =================配置区域=================
CSV_FILE = 'pregnancy_data.csv'
DB_PATH = './chroma_db_pregnancy'
MODEL_NAME = 'BAAI/bge-large-zh-v1.5'  # 中文效果最好的开源嵌入模型之一
# =========================================

print(f"1. 正在加载嵌入模型 ({MODEL_NAME})...")
# 如果本地没有，会自动下载
embedding_model = SentenceTransformer(MODEL_NAME)

print("2. 正在读取并清洗 CSV 数据...")
df = pd.read_csv(CSV_FILE)

# 【关键步骤】数据清洗：填充空的“大阶段”列
# 你的数据中，只有第一行有"孕早期"，后面是空的。我们需要把它填上。
current_stage = ""
stages = []
for index, row in df.iterrows():
    # 如果第二列（索引1，假设列名没读出来或者为空）有值，更新 current_stage
    # 注意：根据你的CSV，第二列是空的时候代表延续上一行的阶段
    # 这里我们简单判断：如果该行属于 1-12 周 -> 孕早期，13-28 -> 孕中期，29-40 -> 孕晚期
    week_start = int(str(row.iloc[0]).split('-')[0]) if '-' in str(row.iloc[0]) else int(row.iloc[0])

    if 1 <= week_start <= 12:
        current_stage = "孕早期"
    elif 13 <= week_start <= 28:
        current_stage = "孕中期"
    elif 29 <= week_start <= 40:
        current_stage = "孕晚期"

    stages.append(current_stage)

df['大阶段'] = stages

# 初始化数据库
print(f"3. 正在连接向量数据库 ({DB_PATH})...")
client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_or_create_collection(
    name="pregnancy_guidelines",
    metadata={"hnsw:space": "cosine"}
)

docs = []
metadatas = []
ids = []

print("4. 正在构建知识块并写入...")

for index, row in df.iterrows():
    # 提取各列数据 (根据你提供的 CSV 顺序)
    # 列顺序: 序号, (空/大阶段), 细分周期, 核心生理, 典型表现, 注意事项, 禁忌, 来源, 备注
    # 注意：pandas 读取后，如果表头缺失，可能需要用 iloc 或者重新指定 header
    # 假设你的 CSV 第一行就是数据，没有表头？
    # 不，看你的内容第一行像是数据。让我们假设你没有表头行，或者手动指定列名

    # 为了稳健，我们直接按位置取值，并手动映射列名逻辑
    # 你的 CSV 看起来没有第一行表头，直接是数据。
    # 如果有表头，请删除 header=None
    pass

# 重新读取以确保列名正确，假设第一行是数据而非表头（看你提供的文本不像有标准表头）
# 让我们手动指定列名，防止读取错误
col_names = ['序号', '大阶段_raw', '细分周期', '核心生理', '典型表现', '注意事项', '禁忌事项', '数据来源', '备注']
df = pd.read_csv(CSV_FILE, header=None, names=col_names)

# 再次修正大阶段逻辑
final_stages = []
for index, row in df.iterrows():
    week_str = str(row['细分周期'])
    # 提取起始周数
    start_week = int(week_str.split('-')[0])

    if start_week <= 12:
        stage = "孕早期"
    elif start_week <= 28:
        stage = "孕中期"
    else:
        stage = "孕晚期"
    final_stages.append(stage)

df['大阶段'] = final_stages

docs = []
metadatas = []
ids = []

for index, row in df.iterrows():
    # 构造高质量的检索文本 (Prompt Context)
    # 把分散的信息拼成一段通顺的话，方便模型理解
    content = f"""
    [孕周阶段]: {row['细分周期']} ({row['大阶段']})
    [生理变化]: {row['核心生理']}
    [常见症状]: {row['典型表现']}
    [医生建议]: {row['注意事项']}
    [严格禁忌]: {row['禁忌事项']}
    [特别警示]: {row['备注']}
    [权威来源]: {row['数据来源']}
    """

    # 构造元数据 (用于过滤)
    start_w = int(str(row['细分周期']).split('-')[0])
    end_w = int(str(row['细分周期']).split('-')[1].replace('周', ''))

    meta = {
        "stage": row['大阶段'],
        "week_start": start_w,
        "week_end": end_w,
        "source": str(row['数据来源']),
        "has_warning": True if "禁止" in str(row['禁忌事项']) else False
    }

    docs.append(content)
    metadatas.append(meta)
    ids.append(f"week_{start_w}_{end_w}")

# 如果集合里已经有数据，先清空（避免重复添加）
try:
    client.delete_collection("pregnancy_guidelines")
except:
    pass
collection = client.create_collection("pregnancy_guidelines", metadata={"hnsw:space": "cosine"})

# 批量写入
collection.add(
    documents=docs,
    metadatas=metadatas,
    ids=ids
)

print(f"✅ 成功！已将 {len(docs)} 条孕期指南数据存入向量数据库。")
print(f"📂 数据库位置：{os.path.abspath(DB_PATH)}")
print("💡 提示：接下来可以在推理代码中连接此数据库进行 RAG 检索。")