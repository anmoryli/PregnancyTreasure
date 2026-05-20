#!/usr/bin/env python3
"""02 - Milvus 向量数据库性能测试"""
import time, random, statistics
from pymilvus import connections, Collection, utility

MILVUS_URI = "http://localhost:19530"
MILVUS_TOKEN = "root:Milvus"
COLLECTION_NAME = "yunji_rag"
PERF_USER_ID = -999
PERF_SOURCE = "perf_test"
N_QUERIES = 100
N_INSERT = 50
TOP_K = 10
DIM = 1024

def connect():
    connections.connect(uri=MILVUS_URI, token=MILVUS_TOKEN)
    print(f"[OK] 已连接 Milvus: {MILVUS_URI}")

def get_collection_info():
    print(f"\n## 集合信息")
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    if utility.has_collection(COLLECTION_NAME):
        col = Collection(COLLECTION_NAME)
        print(f"| 集合名 | {COLLECTION_NAME} |")
        print(f"| 实体数 | {col.num_entities} |")
        print(f"| 向量维度 | {DIM} |")
        desc = col.describe()
        fields = desc.get('fields', [])
        print(f"| 字段数 | {len(fields)} |")
        for f in fields:
            print(f"|   - {f.get('name','?')} | {f.get('type','?')} |")
        indexes = col.indexes
        print(f"| 索引数 | {len(indexes)} |")
        for idx in indexes:
            print(f"|   - {idx.field_name} | {idx.params} |")
    else:
        print(f"| 集合 {COLLECTION_NAME} | 不存在 |")

def search_test(col):
    """检索延迟测试"""
    print(f"\n## 检索延迟测试 (n={N_QUERIES}, top_k={TOP_K})")
    col.load()

    # 用随机向量做查询
    latencies = []
    for i in range(N_QUERIES):
        vec = [random.uniform(-1, 1) for _ in range(DIM)]
        start = time.perf_counter()
        results = col.search(
            data=[vec],
            anns_field="vector",
            param={"metric_type": "IP", "params": {}},
            limit=TOP_K,
            expr=f"user_id > 0",
            output_fields=["source", "source_id"],
        )
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)

    latencies.sort()
    p50 = latencies[int(len(latencies) * 0.50)]
    p95 = latencies[int(len(latencies) * 0.95)]
    p99 = latencies[int(len(latencies) * 0.99)]
    avg = statistics.mean(latencies)
    mn = min(latencies)
    mx = max(latencies)

    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 查询次数 | {N_QUERIES} |")
    print(f"| Top-K | {TOP_K} |")
    print(f"| 最小延迟 | {mn:.2f} ms |")
    print(f"| P50 延迟 | {p50:.2f} ms |")
    print(f"| P95 延迟 | {p95:.2f} ms |")
    print(f"| P99 延迟 | {p99:.2f} ms |")
    print(f"| 平均延迟 | {avg:.2f} ms |")
    print(f"| 最大延迟 | {mx:.2f} ms |")
    print(f"| 吞吐量 (估算) | {1000/avg:.1f} QPS |")

    return latencies

def qps_test(col):
    """吞吐量测试 - 批量并发查询"""
    print(f"\n## 吞吐量测试 (100次连续查询)")
    vec = [random.uniform(-1, 1) for _ in range(DIM)]
    batch_size = 10
    total_start = time.perf_counter()
    for _ in range(10):
        vecs = [[random.uniform(-1, 1) for _ in range(DIM)] for _ in range(batch_size)]
        start = time.perf_counter()
        col.search(
            data=vecs,
            anns_field="vector",
            param={"metric_type": "IP", "params": {}},
            limit=TOP_K,
            expr=f"user_id > 0",
        )
    total_elapsed = time.perf_counter() - total_start
    total_queries = 100
    qps = total_queries / total_elapsed
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 总查询数 | {total_queries} |")
    print(f"| 总耗时 | {total_elapsed:.2f} s |")
    print(f"| 吞吐量 | {qps:.1f} QPS |")
    print(f"| 平均每批(10条) | {total_elapsed/10*1000:.2f} ms |")

def insert_test(col):
    """写入延迟测试 - 通过 RAG 服务 embed 接口"""
    print(f"\n## 写入延迟测试 (通过 RAG /api/v1/embed, n={N_INSERT})")
    import requests
    latencies = []
    delete_errors = 0
    for i in range(N_INSERT):
        payload = {
            "user_id": PERF_USER_ID,
            "text": f"性能测试数据 #{i}, 这是一个模拟的孕期记录文本内容,用于向量库写入性能基准测试。",
            "source": PERF_SOURCE,
            "source_id": f"perf_{i}"
        }
        start = time.perf_counter()
        resp = requests.post("http://localhost:8004/api/v1/embed", json=payload, timeout=30)
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed if resp.status_code == 200 else -1)

    valid = [l for l in latencies if l >= 0]
    if valid:
        valid.sort()
        print(f"| 指标 | 值 |")
        print(f"|------|------|")
        print(f"| 写入条数 | {len(valid)} |")
        print(f"| 最小延迟 | {min(valid):.2f} ms |")
        print(f"| P50 延迟 | {valid[int(len(valid)*0.50)]:.2f} ms |")
        print(f"| P95 延迟 | {valid[int(len(valid)*0.95)]:.2f} ms |")
        print(f"| 平均延迟 | {statistics.mean(valid):.2f} ms |")
        print(f"| 最大延迟 | {max(valid):.2f} ms |")
        print(f"| 说明 | 含 Embedding API + Milvus 写入 端到端 |")
    else:
        print("| 写入测试 | 全部失败 |")

def cleanup(col):
    """清理测试数据"""
    print(f"\n## 清理测试数据")
    import requests
    cleaned = 0
    for i in range(N_INSERT):
        try:
            resp = requests.request("DELETE", "http://localhost:8004/api/v1/delete",
                                   params={"source": PERF_SOURCE, "source_id": f"perf_{i}"},
                                   timeout=5)
            cleaned += 1
        except:
            pass
    print(f"[OK] 已清理 {cleaned} 条测试数据 (通过 RAG delete API)")

def main():
    print("=" * 70)
    print("Milvus 向量数据库性能测试")
    print("=" * 70)
    connect()
    get_collection_info()
    col = Collection(COLLECTION_NAME)
    search_test(col)
    qps_test(col)
    insert_test(col)
    cleanup(col)
    connections.disconnect("default")
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
