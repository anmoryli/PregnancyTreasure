# 向量数据库评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统的向量数据库（Milvus）进行全面性能评估，确保RAG检索的质量、效率和可扩展性，保障AI问答服务的准确性和响应速度。

---

## 二、核心评估指标

### 2.1 检索性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 查询延迟(P50) | 50%请求的响应时间 | < 20ms | Milvus监控指标 |
| 查询延迟(P95) | 95%请求的响应时间 | < 100ms | Milvus监控指标 |
| 查询延迟(P99) | 99%请求的响应时间 | < 200ms | Milvus监控指标 |
| 查询QPS | 每秒查询数 | ≥ 100 | `milvus_proxy_search_latency_sum` |
| 向量比对耗时 | 单次向量比对时间 | < 1ms | 内部指标 |
| 结果返回耗时 | 结果序列化和传输时间 | < 10ms | 内部指标 |

### 2.2 检索质量指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 召回率(Recall@K) | 检索到的相关文档比例 | > 95% | 人工标注测试集 |
| 精确率(Precision@K) | 返回结果中相关文档比例 | > 90% | 人工标注测试集 |
| MRR(Mean Reciprocal Rank) | 第一个相关结果的排名倒数 | > 0.8 | 测试集评估 |
| NDCG(Normalized DCG) | 排序质量归一化指标 | > 0.85 | 测试集评估 |
| Hit Rate@K | TopK中命中正确答案的比例 | > 90% | 测试集评估 |
| 语义相似度阈值 | 检索结果的最小相似度 | > 0.7 | 向量余弦相似度 |

### 2.3 索引性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 索引构建时间 | 创建索引所需时间 | < 1小时/100万向量 | CREATE INDEX耗时 |
| 索引加载时间 | 加载索引到内存时间 | < 5分钟 | LOAD耗时 |
| 索引内存占用 | 索引占用的内存大小 | < 原始数据的50% | 内存监控 |
| 索引压缩率 | 索引大小/原始数据大小 | < 0.5 | `datacoord`指标 |
| 索引类型选择 | IVF_FLAT/HNSW/IVF_PQ | 根据场景选择 | 配置检查 |

### 2.4 数据管理指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 向量插入速率 | 每秒插入向量数 | ≥ 1000 | INSERT耗时统计 |
| 批量插入效率 | 批量插入吞吐量 | ≥ 5000/batch | 批量操作测试 |
| 数据持久化延迟 | 数据落盘延迟 | < 10秒 | `datacoord`指标 |
| 数据压缩效率 | 数据自动压缩比率 | > 30% | 磁盘监控 |
| Collection数量 | 集合数量 | < 100 | 管理API |

### 2.5 资源使用指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| CPU使用率 | 查询节点CPU占用 | < 70% | Prometheus指标 |
| 内存使用率 | 查询节点内存占用 | < 80% | Prometheus指标 |
| GPU使用率 | GPU加速时的占用 | < 80% | nvidia-smi |
| 磁盘IOPS | 磁盘读写速率 | < 阈值的80% | iostat |
| 网络带宽 | 节点间通信带宽 | < 阈值的70% | 网络监控 |

### 2.6 集群健康指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 节点可用性 | 各组件在线状态 | 100% | Milvus健康检查 |
| Segment分布均衡度 | 数据分布均匀程度 | > 90% | `querycoord`指标 |
| 副本同步状态 | 主从副本同步状态 | 同步 | `datacoord`指标 |
| 错误请求率 | 失败请求占比 | < 0.1% | 错误日志统计 |

---

## 三、评估方法

### 3.1 检索性能测试脚本

```python
#!/usr/bin/env python3
"""
Milvus 检索性能评估脚本
依赖: pymilvus, numpy, time, statistics
"""

import time
import statistics
from pymilvus import connections, Collection
import numpy as np

class MilvusPerformanceEvaluator:
    def __init__(self, host="localhost", port="19530", collection_name="knowledge_base"):
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.collection = None

    def connect(self):
        """连接Milvus"""
        connections.connect(host=self.host, port=self.port)
        self.collection = Collection(self.collection_name)
        self.collection.load()

    def search_latency_test(self, test_vectors, top_k=10, n_trials=100):
        """
        检索延迟测试
        :param test_vectors: 测试向量列表
        :param top_k: 返回结果数量
        :param n_trials: 测试次数
        :return: 延迟统计结果
        """
        latencies = []

        for i in range(n_trials):
            vector = test_vectors[i % len(test_vectors)]

            start_time = time.time()
            results = self.collection.search(
                data=[vector],
                anns_field="embedding",
                param={"metric_type": "COSINE", "params": {"nprobe": 16}},
                limit=top_k
            )
            end_time = time.time()

            latencies.append((end_time - start_time) * 1000)  # ms

        return {
            "p50": np.percentile(latencies, 50),
            "p95": np.percentile(latencies, 95),
            "p99": np.percentile(latencies, 99),
            "mean": statistics.mean(latencies),
            "min": min(latencies),
            "max": max(latencies),
            "raw_data": latencies
        }

    def qps_test(self, test_vectors, duration_seconds=60, top_k=10):
        """
        QPS压力测试
        :param test_vectors: 测试向量列表
        :param duration_seconds: 测试持续时间
        :param top_k: 返回结果数量
        :return: QPS结果
        """
        query_count = 0
        start_time = time.time()
        end_time = start_time + duration_seconds

        while time.time() < end_time:
            vector = test_vectors[query_count % len(test_vectors)]
            self.collection.search(
                data=[vector],
                anns_field="embedding",
                param={"metric_type": "COSINE", "params": {"nprobe": 16}},
                limit=top_k
            )
            query_count += 1

        actual_duration = time.time() - start_time
        return {
            "total_queries": query_count,
            "duration_seconds": actual_duration,
            "qps": query_count / actual_duration
        }

    def run_full_evaluation(self, test_vectors):
        """执行完整评估"""
        print("=" * 60)
        print("Milvus 性能评估报告")
        print("=" * 60)

        # 1. 延迟测试
        print("\n[1] 检索延迟测试...")
        latency_result = self.search_latency_test(test_vectors, n_trials=100)
        print(f"    P50延迟: {latency_result['p50']:.2f} ms")
        print(f"    P95延迟: {latency_result['p95']:.2f} ms")
        print(f"    P99延迟: {latency_result['p99']:.2f} ms")
        print(f"    平均延迟: {latency_result['mean']:.2f} ms")

        # 2. QPS测试
        print("\n[2] QPS压力测试...")
        qps_result = self.qps_test(test_vectors, duration_seconds=30)
        print(f"    总查询数: {qps_result['total_queries']}")
        print(f"    持续时间: {qps_result['duration_seconds']:.2f} 秒")
        print(f"    QPS: {qps_result['qps']:.2f}")

        return {
            "latency": latency_result,
            "qps": qps_result
        }


if __name__ == "__main__":
    evaluator = MilvusPerformanceEvaluator(
        host="localhost",
        port="19530",
        collection_name="knowledge_base"
    )
    evaluator.connect()

    # 生成测试向量 (768维, 与embedding模型匹配)
    test_vectors = [np.random.randn(768).tolist() for _ in range(100)]

    results = evaluator.run_full_evaluation(test_vectors)
```

### 3.2 检索质量评估脚本

```python
#!/usr/bin/env python3
"""
RAG 检索质量评估脚本
评估召回率、精确率、MRR、NDCG等指标
"""

import numpy as np
from typing import List, Dict, Tuple
from pymilvus import connections, Collection

class RetrievalQualityEvaluator:
    def __init__(self, collection_name="knowledge_base"):
        self.collection = Collection(collection_name)

    def recall_at_k(self, retrieved_ids: List[List[int]], relevant_ids: List[List[int]], k: int) -> float:
        """
        计算Recall@K
        :param retrieved_ids: 检索返回的ID列表
        :param relevant_ids: 相关文档ID列表
        :param k: Top K
        :return: Recall@K
        """
        recalls = []
        for ret_ids, rel_ids in zip(retrieved_ids, relevant_ids):
            ret_set = set(ret_ids[:k])
            rel_set = set(rel_ids)
            if len(rel_set) > 0:
                recall = len(ret_set & rel_set) / len(rel_set)
                recalls.append(recall)
        return np.mean(recalls)

    def precision_at_k(self, retrieved_ids: List[List[int]], relevant_ids: List[List[int]], k: int) -> float:
        """
        计算Precision@K
        """
        precisions = []
        for ret_ids, rel_ids in zip(retrieved_ids, relevant_ids):
            ret_set = set(ret_ids[:k])
            rel_set = set(rel_ids)
            if k > 0:
                precision = len(ret_set & rel_set) / k
                precisions.append(precision)
        return np.mean(precisions)

    def mrr(self, retrieved_ids: List[List[int]], relevant_ids: List[List[int]]) -> float:
        """
        计算MRR (Mean Reciprocal Rank)
        """
        rr_list = []
        for ret_ids, rel_ids in zip(retrieved_ids, relevant_ids):
            rel_set = set(rel_ids)
            for i, ret_id in enumerate(ret_ids):
                if ret_id in rel_set:
                    rr_list.append(1.0 / (i + 1))
                    break
            else:
                rr_list.append(0.0)
        return np.mean(rr_list)

    def ndcg_at_k(self, retrieved_ids: List[List[int]], relevant_ids: List[List[int]], k: int) -> float:
        """
        计算NDCG@K (Normalized Discounted Cumulative Gain)
        """
        def dcg_at_k(retrieved, relevant, k):
            dcg = 0.0
            rel_set = set(relevant)
            for i, ret_id in enumerate(retrieved[:k]):
                if ret_id in rel_set:
                    dcg += 1.0 / np.log2(i + 2)
            return dcg

        ndcgs = []
        for ret_ids, rel_ids in zip(retrieved_ids, relevant_ids):
            dcg = dcg_at_k(ret_ids, rel_ids, k)
            idcg = dcg_at_k(rel_ids, rel_ids, k)  # Ideal DCG
            if idcg > 0:
                ndcgs.append(dcg / idcg)
            else:
                ndcgs.append(0.0)
        return np.mean(ndcgs)

    def hit_rate_at_k(self, retrieved_ids: List[List[int]], relevant_ids: List[List[int]], k: int) -> float:
        """
        计算Hit Rate@K
        """
        hits = 0
        total = len(retrieved_ids)
        for ret_ids, rel_ids in zip(retrieved_ids, relevant_ids):
            ret_set = set(ret_ids[:k])
            rel_set = set(rel_ids)
            if ret_set & rel_set:
                hits += 1
        return hits / total if total > 0 else 0.0

    def run_evaluation(self, test_queries: List[Dict], k_values: List[int] = [1, 3, 5, 10]):
        """
        执行完整质量评估
        :param test_queries: 测试查询列表，每个包含query_vector和relevant_ids
        :param k_values: 要评估的K值列表
        """
        print("=" * 60)
        print("RAG 检索质量评估报告")
        print("=" * 60)

        # 执行检索
        retrieved_ids = []
        relevant_ids = []
        for query in test_queries:
            results = self.collection.search(
                data=[query["vector"]],
                anns_field="embedding",
                param={"metric_type": "COSINE", "params": {"nprobe": 16}},
                limit=max(k_values)
            )
            retrieved_ids.append([hit.id for hit in results[0]])
            relevant_ids.append(query["relevant_ids"])

        # 计算各指标
        print("\n指标评估结果:")
        print("-" * 40)

        for k in k_values:
            print(f"\n=== K = {k} ===")
            print(f"Recall@{k}:    {self.recall_at_k(retrieved_ids, relevant_ids, k):.4f}")
            print(f"Precision@{k}: {self.precision_at_k(retrieved_ids, relevant_ids, k):.4f}")
            print(f"Hit Rate@{k}:  {self.hit_rate_at_k(retrieved_ids, relevant_ids, k):.4f}")
            print(f"NDCG@{k}:      {self.ndcg_at_k(retrieved_ids, relevant_ids, k):.4f}")

        print(f"\nMRR:           {self.mrr(retrieved_ids, relevant_ids):.4f}")


if __name__ == "__main__":
    evaluator = RetrievalQualityEvaluator("knowledge_base")

    # 构建测试查询（需要准备标注数据）
    test_queries = [
        {
            "vector": [...],  # 查询向量
            "relevant_ids": [1, 5, 10]  # 相关文档ID
        },
        # ... 更多测试查询
    ]

    evaluator.run_evaluation(test_queries)
```

### 3.3 索引性能测试脚本

```python
#!/usr/bin/env python3
"""
Milvus 索引性能评估脚本
"""

import time
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility

class IndexPerformanceEvaluator:
    def __init__(self, host="localhost", port="19530"):
        connections.connect(host=host, port=port)

    def test_index_build_time(self, collection_name: str, index_type: str, params: dict):
        """
        测试索引构建时间
        :param collection_name: 集合名称
        :param index_type: 索引类型 (IVF_FLAT, HNSW, IVF_PQ等)
        :param params: 索引参数
        """
        collection = Collection(collection_name)

        # 获取数据量
        num_entities = collection.num_entities
        print(f"数据量: {num_entities} 向量")

        # 构建索引
        start_time = time.time()
        index_params = {
            "metric_type": "COSINE",
            "index_type": index_type,
            "params": params
        }
        collection.create_index(field_name="embedding", index_params=index_params)
        build_time = time.time() - start_time

        print(f"索引类型: {index_type}")
        print(f"构建时间: {build_time:.2f} 秒")
        print(f"构建速率: {num_entities / build_time:.2f} 向量/秒")

        return build_time

    def test_index_load_time(self, collection_name: str):
        """测试索引加载时间"""
        collection = Collection(collection_name)

        start_time = time.time()
        collection.load()
        load_time = time.time() - start_time

        print(f"加载时间: {load_time:.2f} 秒")
        return load_time

    def compare_index_types(self, collection_name: str):
        """比较不同索引类型的性能"""
        index_configs = [
            {"type": "IVF_FLAT", "params": {"nlist": 1024}},
            {"type": "IVF_SQ8", "params": {"nlist": 1024}},
            {"type": "HNSW", "params": {"M": 16, "efConstruction": 256}},
            {"type": "IVF_PQ", "params": {"nlist": 1024, "m": 8, "nbits": 8}},
        ]

        results = []
        for config in index_configs:
            print(f"\n{'='*40}")
            print(f"测试索引: {config['type']}")
            build_time = self.test_index_build_time(
                collection_name, config["type"], config["params"]
            )
            results.append({
                "index_type": config["type"],
                "build_time": build_time
            })

        return results
```

### 3.4 监控指标采集

```python
#!/usr/bin/env python3
"""
Milvus 监控指标采集脚本
通过Prometheus API获取指标
"""

import requests
from datetime import datetime

class MilvusMetricsCollector:
    def __init__(self, prometheus_url="http://localhost:9090"):
        self.prometheus_url = prometheus_url

    def query_prometheus(self, query: str) -> dict:
        """查询Prometheus指标"""
        url = f"{self.prometheus_url}/api/v1/query"
        params = {"query": query}
        response = requests.get(url, params=params)
        return response.json()

    def collect_proxy_metrics(self):
        """采集Proxy节点指标"""
        metrics = {}

        # 查询延迟
        result = self.query_prometheus(
            'histogram_quantile(0.99, rate(milvus_proxy_search_latency_bucket[5m]))'
        )
        metrics['search_latency_p99'] = result

        # QPS
        result = self.query_prometheus(
            'rate(milvus_proxy_search_latency_count[5m])'
        )
        metrics['search_qps'] = result

        # 错误率
        result = self.query_prometheus(
            'rate(milvus_proxy_search_latency_count{status="error"}[5m])'
        )
        metrics['error_rate'] = result

        return metrics

    def collect_datacoord_metrics(self):
        """采集DataCoord节点指标"""
        metrics = {}

        # 数据量
        result = self.query_prometheus('milvus_datacoord_collection_row_count')
        metrics['total_rows'] = result

        # Segment数量
        result = self.query_prometheus('milvus_datacoord_segment_num')
        metrics['segment_count'] = result

        return metrics

    def collect_querycoord_metrics(self):
        """采集QueryCoord节点指标"""
        metrics = {}

        # 查询节点数量
        result = self.query_prometheus('milvus_querycoord_querynode_num')
        metrics['querynode_count'] = result

        # 负载均衡状态
        result = self.query_prometheus('milvus_querycoord_balanced')
        metrics['is_balanced'] = result

        return metrics

    def generate_report(self):
        """生成监控报告"""
        print("=" * 60)
        print(f"Milvus 监控报告 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        print("\n[Proxy 节点指标]")
        proxy_metrics = self.collect_proxy_metrics()
        for name, value in proxy_metrics.items():
            print(f"  {name}: {value}")

        print("\n[DataCoord 节点指标]")
        data_metrics = self.collect_datacoord_metrics()
        for name, value in data_metrics.items():
            print(f"  {name}: {value}")

        print("\n[QueryCoord 节点指标]")
        query_metrics = self.collect_querycoord_metrics()
        for name, value in query_metrics.items():
            print(f"  {name}: {value}")
```

---

## 四、索引类型选择指南

### 4.1 索引类型对比

| 索引类型 | 检索速度 | 内存占用 | 构建速度 | 适用场景 |
|---------|---------|---------|---------|---------|
| FLAT | 慢 | 100% | 最快 | 小数据集(<10万), 需要精确检索 |
| IVF_FLAT | 中 | 100% | 快 | 中等数据集(10-100万), 平衡场景 |
| IVF_SQ8 | 快 | 25% | 快 | 大数据集, 内存受限场景 |
| HNSW | 最快 | 150%+ | 慢 | 高性能要求, 内存充足 |
| IVF_PQ | 最快 | 10% | 中 | 超大数据集, 内存严重受限 |
| ANNOY | 快 | 100% | 中 | 低维向量, 静态数据 |

### 4.2 孕期宝——多模态情感记忆智能胎语时光系统推荐配置

```python
# 孕期宝——多模态情感记忆智能胎语时光系统 RAG 知识库索引配置推荐

# 配置1: 高性能场景 (内存充足)
HIGH_PERFORMANCE_CONFIG = {
    "index_type": "HNSW",
    "metric_type": "COSINE",
    "params": {
        "M": 32,              # 连接数，越大精度越高但内存越大
        "efConstruction": 256  # 构建时搜索范围
    }
}

# 配置2: 平衡场景 (推荐)
BALANCED_CONFIG = {
    "index_type": "IVF_FLAT",
    "metric_type": "COSINE",
    "params": {
        "nlist": 1024  # 聚类中心数
    }
}

# 配置3: 内存受限场景
MEMORY_EFFICIENT_CONFIG = {
    "index_type": "IVF_PQ",
    "metric_type": "COSINE",
    "params": {
        "nlist": 1024,
        "m": 8,       # 子向量数
        "nbits": 8    # 每子向量比特数
    }
}

# 搜索参数配置
SEARCH_PARAMS = {
    "HNSW": {"metric_type": "COSINE", "params": {"ef": 64}},
    "IVF_FLAT": {"metric_type": "COSINE", "params": {"nprobe": 16}},
    "IVF_PQ": {"metric_type": "COSINE", "params": {"nprobe": 16}}
}
```

---

## 五、评估评分标准

### 5.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| 检索延迟 | 25% | P99<100ms | P99<200ms | P99<500ms | P99≥500ms |
| 检索质量 | 30% | Recall@10>95% | Recall@10>90% | Recall@10>80% | Recall@10≤80% |
| 索引效率 | 15% | 构建快, 压缩率高 | 构建正常 | 构建较慢 | 构建超时 |
| 资源使用 | 15% | CPU<50%, 内存<60% | CPU<70%, 内存<80% | CPU<85%, 内存<90% | CPU或内存>90% |
| 集群健康 | 15% | 100%可用, 负载均衡 | 100%可用 | 单节点异常 | 多节点异常 |

### 5.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | 向量检索系统运行良好 | 保持现状，定期巡检 |
| 🟡 中风险 | 70-84 | 部分指标需优化 | 调整索引参数，优化查询 |
| 🟠 高风险 | 60-69 | 性能下降明显 | 扩容或重建索引 |
| 🔴 严重风险 | <60 | 存在严重性能问题 | 紧急处理，考虑架构调整 |

---

## 六、优化建议

### 6.1 检索延迟优化

```
1. 索引优化
   - 选择合适的索引类型 (HNSW > IVF_FLAT > FLAT)
   - 调整索引参数 (nlist, M, efConstruction)
   - 定期重建索引以优化分布

2. 查询优化
   - 减少返回字段 (只返回必要字段)
   - 批量查询替代单条查询
   - 调整nprobe参数 (精度与速度平衡)

3. 硬件优化
   - 增加内存减少磁盘IO
   - 使用SSD提升加载速度
   - 考虑GPU加速
```

### 6.2 检索质量优化

```python
# 提升召回率的策略

# 1. 调整搜索参数
search_params = {
    "metric_type": "COSINE",
    "params": {"nprobe": 32}  # 增加nprobe提高召回率
}

# 2. 使用混合检索
def hybrid_search(query_vector, keyword, top_k=10):
    # 向量检索
    vector_results = collection.search(
        data=[query_vector],
        anns_field="embedding",
        param={"metric_type": "COSINE", "params": {"nprobe": 16}},
        limit=top_k * 2
    )

    # 关键词过滤
    filtered_results = [
        r for r in vector_results[0]
        if keyword in r.entity.get("content", "")
    ]

    return filtered_results[:top_k]

# 3. 重排序策略
def rerank_results(query, results, reranker):
    """使用重排序模型提升精度"""
    pairs = [(query, r.entity.get("content")) for r in results]
    scores = reranker.predict(pairs)

    # 按重排序分数排序
    reranked = sorted(zip(results, scores), key=lambda x: x[1], reverse=True)
    return [r[0] for r in reranked]
```

### 6.3 内存优化

```python
# 内存优化策略

# 1. 使用量化索引
quantized_index = {
    "index_type": "IVF_PQ",
    "params": {"nlist": 1024, "m": 8, "nbits": 8}
}

# 2. 分段加载
def load_segments_progressively(collection, segments):
    """分段加载，减少内存峰值"""
    for segment in segments:
        collection.load(segment_ids=[segment])
        # 等待加载完成
        time.sleep(1)

# 3. 数据分区
def create_partitions_by_category(collection, categories):
    """按业务分类创建分区，按需加载"""
    for category in categories:
        collection.create_partition(partition_name=f"category_{category}")
```

---

## 七、评估报告模板

### 向量数据库性能评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**Milvus版本**: 2.x
**部署模式**: 单机/集群

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| 检索延迟 | XX | 🟢/🟡/🟠/🔴 |
| 检索质量 | XX | 🟢/🟡/🟠/🔴 |
| 索引效率 | XX | 🟢/🟡/🟠/🔴 |
| 资源使用 | XX | 🟢/🟡/🟠/🔴 |
| 集群健康 | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. 检索性能详情

```
查询QPS: XX
P50延迟: XX ms
P95延迟: XX ms
P99延迟: XX ms
平均延迟: XX ms
```

#### 3. 检索质量详情

```
Recall@10: XX%
Precision@10: XX%
MRR: XX
NDCG@10: XX
Hit Rate@10: XX%
```

#### 4. 资源使用详情

```
向量数量: XX
索引大小: XX GB
内存使用: XX GB (XX%)
CPU使用: XX%
```

#### 5. 发现的问题

| 序号 | 问题描述 | 严重程度 | 影响范围 |
|-----|---------|---------|---------|
| 1 | XXX | 高/中/低 | XXX |

#### 6. 优化建议

| 序号 | 优化建议 | 预期效果 | 优先级 |
|-----|---------|---------|-------|
| 1 | XXX | XXX | P0/P1/P2 |

---

## 八、监控告警配置

### Prometheus 告警规则

```yaml
groups:
  - name: milvus_alerts
    rules:
      - alert: MilvusSearchLatencyHigh
        expr: histogram_quantile(0.99, rate(milvus_proxy_search_latency_bucket[5m])) > 0.2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Milvus检索延迟过高"
          description: "P99延迟: {{ $value | humanizeDuration }}"

      - alert: MilvusQueryNodeDown
        expr: milvus_querycoord_querynode_num < expected_querynode_num
        labels:
          severity: critical
        annotations:
          summary: "Milvus查询节点下线"
          description: "当前查询节点数: {{ $value }}"

      - alert: MilvusMemoryUsageHigh
        expr: milvus_querynode_mem_usage_percent > 0.9
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Milvus内存使用率过高"
          description: "内存使用率: {{ $value | humanizePercentage }}"

      - alert: MilvusIndexBuildFailed
        expr: milvus_datacoord_index_task_count{state="failed"} > 0
        labels:
          severity: warning
        annotations:
          summary: "Milvus索引构建失败"
          description: "失败任务数: {{ $value }}"
```

---

## 九、孕期宝——多模态情感记忆智能胎语时光系统RAG性能基线

### 9.1 业务性能要求

| 业务场景 | 向量维度 | 预估数据量 | QPS要求 | P99延迟要求 |
|---------|---------|----------|--------|------------|
| 孕期知识问答 | 768 | 10万 | 50 | < 200ms |
| 产检单分析 | 768 | 5万 | 20 | < 300ms |
| 健康建议 | 768 | 3万 | 30 | < 200ms |

### 9.2 推荐Collection配置

```python
# 孕期宝——多模态情感记忆智能胎语时光系统知识库Collection配置

def create_knowledge_collection(collection_name="knowledge_base"):
    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="doc_id", dtype=DataType.INT64),  # 原文档ID
        FieldSchema(name="chunk_id", dtype=DataType.INT64),  # 分块ID
        FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=2000),  # 文本内容
        FieldSchema(name="doc_type", dtype=DataType.VARCHAR, max_length=50),  # 文档类型
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768)  # 向量
    ]

    schema = CollectionSchema(
        fields=fields,
        description="孕期宝——多模态情感记忆智能胎语时光系统知识库向量存储"
    )

    collection = Collection(name=collection_name, schema=schema)

    # 创建索引
    index_params = {
        "metric_type": "COSINE",
        "index_type": "IVF_FLAT",
        "params": {"nlist": 1024}
    }
    collection.create_index(field_name="embedding", index_params=index_params)

    return collection
```

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
