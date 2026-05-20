#!/usr/bin/env python3
"""09 - RAG 端到端性能测试"""
import time, statistics, requests, json

RAG_BASE = "http://localhost:8004"
SPRING_BASE = "http://localhost:9677"

def rag_service_test():
    """RAG 服务各接口延迟"""
    print(f"\n## RAG 服务接口延迟 (各10次)")

    # 1. Embed 接口
    print(f"\n### POST /api/v1/embed (单条嵌入)")
    latencies = []
    for i in range(10):
        payload = {
            "user_id": -999,
            "text": f"性能测试孕期记录 #{i}: 今天去做了第{i+8}周产检，医生说宝宝发育得很好，各项指标都在正常范围内。",
            "source": "perf_test",
            "source_id": f"perf_embed_{i}"
        }
        start = time.perf_counter()
        resp = requests.post(f"{RAG_BASE}/api/v1/embed", json=payload, timeout=30)
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)
        if resp.status_code != 200:
            latencies[-1] = -1

    valid = [l for l in latencies if l >= 0]
    if valid:
        valid.sort()
        print(f"| 指标 | 值 |")
        print(f"|------|------|")
        print(f"| 测试次数 | {len(valid)} |")
        print(f"| P50 | {valid[int(len(valid)*0.50)]:.1f} ms |")
        print(f"| P95 | {valid[int(len(valid)*0.95)]:.1f} ms |")
        print(f"| 平均 | {statistics.mean(valid):.1f} ms |")
        print(f"| 最大 | {max(valid):.1f} ms |")

    # 2. Query 接口
    print(f"\n### POST /api/v1/query (向量检索)")
    queries = [
        "产检结果怎么样",
        "孕早期有什么需要注意的",
        "宝宝的发育情况",
    ]
    for q in queries:
        latencies = []
        result_count = 0
        for _ in range(10):
            payload = {
                "question": q,
                "user_id": 1,
                "top_k": 5,
                "include_global": True,
            }
            start = time.perf_counter()
            resp = requests.post(f"{RAG_BASE}/api/v1/query", json=payload, timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            latencies.append(elapsed)
            if resp.status_code == 200:
                data = resp.json()
                result_count = len(data.get('results', []))

        valid = [l for l in latencies if l >= 0]
        if valid:
            valid.sort()
            print(f"| \"{q}\" (top5) | P50={valid[int(len(valid)*0.50)]:.1f}ms | avg={statistics.mean(valid):.1f}ms | results={result_count} |")

    # 3. Delete 接口
    print(f"\n### DELETE /api/v1/delete (向量删除)")
    latencies = []
    for i in range(5):
        start = time.perf_counter()
        resp = requests.request("DELETE", f"{RAG_BASE}/api/v1/delete",
                               params={"source": "perf_test", "source_id": f"perf_embed_{i}"},
                               timeout=10)
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)
    valid = [l for l in latencies if l >= 0]
    if valid:
        print(f"| 指标 | 值 |")
        print(f"|------|------|")
        print(f"| P50 | {valid[int(len(valid)*0.50)]:.1f} ms |")
        print(f"| 平均 | {statistics.mean(valid):.1f} ms |")

def rag_chain_breakdown():
    """RAG 链路延迟分解"""
    print(f"\n## RAG 链路延迟分解")
    print("模拟: 问题 → Embedding → Milvus检索 → 结果组装")

    import random
    from openai import OpenAI
    import os

    api_key = os.getenv("DASHSCOPE_API_KEY", "")

    # Step 1: 问题 Embedding
    question = "我之前记录的产检结果怎么样？"
    embed_times = []
    for _ in range(10):
        if not api_key:
            break
        try:
            client = OpenAI(api_key=api_key, base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
            start = time.perf_counter()
            resp = client.embeddings.create(input=[question], model="text-embedding-v3")
            elapsed = (time.perf_counter() - start) * 1000
            embed_times.append(elapsed)
        except:
            pass

    # Step 2: Milvus 检索
    query_times = []
    for _ in range(10):
        try:
            payload = {"question": question, "user_id": 1, "top_k": 5, "include_global": True}
            start = time.perf_counter()
            resp = requests.post(f"{RAG_BASE}/api/v1/query", json=payload, timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            query_times.append(elapsed)
        except:
            pass

    # Step 3: 完整 RAG API 调用
    rag_times = []
    for _ in range(5):
        try:
            payload = {"question": question, "user_id": 1, "top_k": 5, "include_global": True}
            start = time.perf_counter()
            resp = requests.post(f"{RAG_BASE}/api/v1/query", json=payload, timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            rag_times.append(elapsed)
        except:
            pass

    print(f"\n| 步骤 | 操作 | 平均延迟 | P50 |")
    print(f"|------|------|---------|-----|")
    if embed_times:
        embed_times.sort()
        print(f"| 1 | 问题 Embedding (text-embedding-v3) | {statistics.mean(embed_times):.1f} ms | {embed_times[int(len(embed_times)*0.50)]:.1f} ms |")
    if query_times:
        query_times.sort()
        print(f"| 2 | Milvus 向量检索 (含 RAG 服务开销) | {statistics.mean(query_times):.1f} ms | {query_times[int(len(query_times)*0.50)]:.1f} ms |")
    if embed_times and query_times:
        total_avg = statistics.mean(embed_times) + statistics.mean(query_times)
        print(f"| **总计** | **Embedding + 检索** | **{total_avg:.1f} ms** | |")

def cleanup():
    """清理 RAG 测试数据"""
    print(f"\n## 清理 RAG 测试数据")
    try:
        # 通过 RAG delete 接口清理
        for i in range(10):
            requests.request("DELETE", f"{RAG_BASE}/api/v1/delete",
                           params={"source": "perf_test", "source_id": f"perf_embed_{i}"},
                           timeout=5)
        print(f"[OK] RAG perf_test 数据清理完成")
    except Exception as e:
        print(f"[WARN] 清理失败: {e}")

def main():
    print("=" * 70)
    print("RAG 端到端性能测试")
    print("=" * 70)

    # 检查 RAG 服务
    try:
        resp = requests.get(f"{RAG_BASE}/health", timeout=5)
        print(f"[OK] RAG 服务运行中")
    except:
        print(f"[ERROR] RAG 服务不可用")
        return

    rag_service_test()
    rag_chain_breakdown()
    cleanup()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
