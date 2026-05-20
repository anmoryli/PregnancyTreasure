#!/usr/bin/env python3
"""05 - Embedding API 性能测试"""
import time, statistics, os
from openai import OpenAI

API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
MODEL = "text-embedding-v3"
DIM = 1024

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

def single_embedding_test():
    """单条 Embedding 延迟"""
    print(f"\n## 单条 Embedding 延迟 (20次)")
    texts = [
        "今天去做了第一次产检，医生说一切正常，宝宝发育得很好。",
        "孕12周的时候开始有轻微的恶心感，特别是早上起床后。",
        "上周去公园散步，拍了好多春天的照片，心情特别好。",
        "老公昨天给我准备了一碗酸辣汤，居然真的缓解了孕吐。",
        "记录一下今天的体重：62.5kg，比上周轻了0.3kg。",
    ]
    latencies = []
    dim_check = None
    for i in range(20):
        text = texts[i % len(texts)]
        start = time.perf_counter()
        resp = client.embeddings.create(input=[text], model=MODEL)
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)
        if dim_check is None:
            dim_check = len(resp.data[0].embedding)

    latencies.sort()
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 模型 | {MODEL} |")
    print(f"| 向量维度 | {dim_check} |")
    print(f"| 测试次数 | {len(latencies)} |")
    print(f"| 最小延迟 | {min(latencies):.1f} ms |")
    print(f"| P50 延迟 | {latencies[int(len(latencies)*0.50)]:.1f} ms |")
    print(f"| P95 延迟 | {latencies[int(len(latencies)*0.95)]:.1f} ms |")
    print(f"| 平均延迟 | {statistics.mean(latencies):.1f} ms |")
    print(f"| 最大延迟 | {max(latencies):.1f} ms |")
    print(f"| 吞吐量 | {len(latencies)/(sum(latencies)/1000):.1f} req/s |")

def batch_embedding_test():
    """批量 Embedding 延迟"""
    print(f"\n## 批量 Embedding 延迟")
    for batch_size in [5, 10, 20]:
        texts = [f"这是第{i}条孕期记录测试文本，用于批量embedding性能测试。" for i in range(batch_size)]
        start = time.perf_counter()
        resp = client.embeddings.create(input=texts, model=MODEL)
        elapsed = (time.perf_counter() - start) * 1000
        print(f"| batch={batch_size} | {elapsed:.1f} ms | {elapsed/batch_size:.1f} ms/条 |")

def text_length_test():
    """文本长度对延迟的影响"""
    print(f"\n## 文本长度对延迟的影响")
    lengths = [50, 200, 500, 1000, 2000, 5000]
    print(f"| 文本长度(字) | 延迟(ms) |")
    print(f"|-------------|----------|")
    for length in lengths:
        text = "这是一段用于测试embedding性能的孕期记录文本。" * (length // 30 + 1)
        text = text[:length]
        latencies = []
        for _ in range(3):
            start = time.perf_counter()
            client.embeddings.create(input=[text], model=MODEL)
            elapsed = (time.perf_counter() - start) * 1000
            latencies.append(elapsed)
        avg = statistics.mean(latencies)
        print(f"| {length} | {avg:.1f} |")

def main():
    print("=" * 70)
    print("Embedding API 性能测试")
    print("=" * 70)
    if not API_KEY:
        print("[ERROR] DASHSCOPE_API_KEY 环境变量未设置")
        return
    print(f"[OK] API Key 已配置, Base URL: {BASE_URL}")
    print(f"[OK] 模型: {MODEL}")
    single_embedding_test()
    batch_embedding_test()
    text_length_test()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
