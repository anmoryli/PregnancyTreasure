"""
Phi-3 OBGYN API 代理服务
处理 RAG 检索，然后调用后端 vLLM 服务
"""

import os
import torch
import chromadb
import requests
from sentence_transformers import SentenceTransformer
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn

# ================= 1. 配置区域 =================
# vLLM 后端服务地址
VLLM_BASE_URL = "http://localhost:8000/v1"
VLLM_MODEL_NAME = "phi3-obgyn"

# 向量数据库配置
DB_PERSIST_DIR = r'vector_db/chroma_db'
COLLECTION_NAME = 'maternal_health_knowledge'
EMBEDDING_MODEL_NAME = 'shibing624/text2vec-base-chinese'

# 检索阈值
RETRIEVAL_DISTANCE_THRESHOLD = 0.80

# 闲聊关键词
CHITCHAT_KEYWORDS = [
    "你是谁", "你会什么", "你能做什么", "你好", "介绍一下你自己",
    "thanks", "thank you", "谢谢", "再见", "拜拜", "Hello", "Hi"
]

# 危险幻觉词库
HALLUCINATION_TRIGGERS = [
    "胎心羊", "软件商店", "零碘", "骨盆镁", "鼠标糖尿病", "凝胶合成",
    "薛仁胰岛素", "卡尔车司素", "白色零碘哑醇", "喷注", "泼满",
    "凌清阳", "支战列", "天垂", "扫清", "平平", "挣扎", "挣扎了"
]

# 生成参数
MAX_TOKENS = 512
TEMPERATURE = 0.7

# ================= 2. 全局变量 =================
embed_model = None
collection = None

# ================= 3. FastAPI 应用 =================
app = FastAPI(
    title="Phi-3 OBGYN API",
    description="产科医生助手 API - RAG + vLLM 后端",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================= 4. 数据模型 =================
class ChatRequest(BaseModel):
    message: str
    enable_rag: bool = True
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None

class ChatResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = None
    usage: Optional[dict] = None

class HealthResponse(BaseModel):
    status: str
    vllm_connected: bool
    vector_db_count: Optional[int] = None
    gpu_available: bool

# ================= 5. RAG 检索函数 =================
def get_relevant_context(query, k=5):
    """检索相关上下文"""
    if collection is None:
        return "", []
    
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
            return "", []

        valid_context_parts = []
        sources = []

        for i, doc in enumerate(docs):
            dist = distances[i]
            if dist > RETRIEVAL_DISTANCE_THRESHOLD:
                continue
            meta = metas[i]
            stage = meta.get('pregnancy_stage', '通用')
            source = meta.get('source', '未知')
            valid_context_parts.append(f"[{stage}|{source}]: {doc}")
            sources.append({
                "stage": stage,
                "source": source,
                "distance": float(dist),
                "preview": doc[:100] + "..." if len(doc) > 100 else doc
            })

        if len(valid_context_parts) == 0:
            return "", []

        return "\n\n".join(valid_context_parts), sources

    except Exception as e:
        print(f"检索出错: {e}")
        return "", []

# ================= 6. 提示词构建 =================
def build_prompt(message: str, enable_rag: bool = True):
    """构建输入提示"""
    is_chitchat = any(keyword in message for keyword in CHITCHAT_KEYWORDS)
    
    if is_chitchat:
        return f"""你是一位专业、温暖的产科医生助手。请用简短、温暖的语气回应。
用户问题：{message}
"""
    
    if not enable_rag:
        return f"""你是一位专业、温柔的产科医生。请根据你的知识回答用户的问题。
用户问题：{message}
"""
    
    context, _ = get_relevant_context(message, k=5)
    
    if not context:
        return f"""你是一位专业、温柔的产科医生。请用温暖的语气回答。

用户问题：{message}

请回答：
"""
    
    return f"""你是一位专业、温柔的产科医生。请根据下面的参考资料，用温暖的语气回答用户的问题。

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
用户问题：{message}

请回答：
"""

# ================= 7. vLLM 调用函数 =================
def call_vllm(prompt: str, max_tokens: int = 512, temperature: float = 0.7):
    """调用 vLLM 后端服务"""
    try:
        response = requests.post(
            f"{VLLM_BASE_URL}/completions",
            json={
                "model": VLLM_MODEL_NAME,
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stop": ["</s>", "<|end|>"]
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="无法连接到 vLLM 后端服务，请确保服务已启动")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ================= 8. 初始化 =================
@app.on_event("startup")
async def startup_event():
    global embed_model, collection
    
    print("=" * 50)
    print("正在初始化 RAG + vLLM API 代理...")
    print("=" * 50)
    
    # 初始化向量数据库
    print("1. 连接向量数据库...")
    try:
        client = chromadb.PersistentClient(path=DB_PERSIST_DIR)
        collection = client.get_collection(name=COLLECTION_NAME)
        print(f"   数据库连接成功！集合中有 {collection.count()} 条知识。")
    except Exception as e:
        print(f"   数据库连接失败: {e}")
        collection = None
    
    # 初始化 Embedding 模型
    print("2. 加载 Embedding 模型...")
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    try:
        embed_model = SentenceTransformer(EMBEDDING_MODEL_NAME, device=device)
        print(f"   Embedding 模型就绪 (设备：{device})。")
    except Exception as e:
        print(f"   Embedding 模型加载失败: {e}")
        embed_model = None
    
    print("=" * 50)
    print("API 代理服务启动成功！")
    print(f"vLLM 后端地址: {VLLM_BASE_URL}")
    print(f"API 访问地址: http://localhost:8001/docs")
    print("=" * 50)

# ================= 9. API 路由 =================
@app.get("/", response_model=dict)
async def root():
    """根路由"""
    return {
        "service": "Phi-3 OBGYN API Proxy",
        "version": "1.0.0",
        "vllm_backend": VLLM_BASE_URL,
        "docs": "/docs"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    # 检查 vLLM 连接
    vllm_connected = False
    try:
        resp = requests.get(f"{VLLM_BASE_URL}/models", timeout=5)
        vllm_connected = resp.status_code == 200
    except:
        pass
    
    db_count = collection.count() if collection else None
    
    return HealthResponse(
        status="healthy" if vllm_connected else "degraded",
        vllm_connected=vllm_connected,
        vector_db_count=db_count,
        gpu_available=torch.cuda.is_available()
    )

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """对话接口"""
    try:
        # 构建提示
        prompt = build_prompt(request.message, request.enable_rag)
        
        # 获取 sources（用于 RAG 模式）
        sources = []
        if request.enable_rag and embed_model is not None and collection is not None:
            _, sources = get_relevant_context(request.message, k=3)
        
        # 调用 vLLM
        max_tokens = request.max_tokens or MAX_TOKENS
        temperature = request.temperature if request.temperature is not None else TEMPERATURE
        
        result = call_vllm(prompt, max_tokens, temperature)
        
        # 提取回复
        if 'choices' in result and len(result['choices']) > 0:
            response = result['choices'][0]['text']
        else:
            response = str(result)
        
        # 幻觉检测
        if any(word in response for word in HALLUCINATION_TRIGGERS):
            response = "抱歉，目前的权威知识库中暂未收录该具体信息。为了您和宝宝的安全，请务必咨询线下主治医生，切勿轻信非专业建议或网络偏方。"
            sources = []
        
        # 提取 usage
        usage = result.get('usage', None)
        
        return ChatResponse(
            response=response,
            sources=sources if sources else None,
            usage=usage
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat/simple")
async def chat_simple(message: str, enable_rag: bool = True):
    """简化对话接口"""
    if not message:
        raise HTTPException(status_code=400, detail="message 不能为空")
    
    result = await chat(ChatRequest(message=message, enable_rag=enable_rag))
    return result

# ================= 10. 启动服务 =================
if __name__ == "__main__":
    print("启动 API 代理服务...")
    print("确保 vLLM 后端服务已启动 (端口 8000)")
    print()
    
    uvicorn.run(
        "vllm_api_proxy:app",
        host="0.0.0.0",
        port=8001,
        reload=False,
        workers=1
    )
