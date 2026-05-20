# AI/RAG 服务评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统的 AI 和 RAG（检索增强生成）服务进行全面评估，确保大模型响应的质量、准确性和效率，保障用户在孕期知识问答、健康建议等场景下的良好体验。

---

## 二、核心评估指标

### 2.1 大模型响应指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 首字延迟(TTFT) | 首个token生成时间 | < 500ms | 日志统计 |
| 平均生成速度 | tokens/秒 | > 20 tokens/s | 日志统计 |
| 端到端延迟 | 完整响应时间 | < 5s (短回复), < 30s (长回复) | 日志统计 |
| 上下文窗口利用率 | 实际使用/最大上下文 | 30%-70% | 统计分析 |
| 输出token分布 | 回复长度分布 | 符合预期 | 统计分析 |
| 错误率 | API调用失败率 | < 0.1% | 错误日志 |

### 2.2 RAG 检索质量指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 检索召回率 | 相关文档被检索的比例 | > 90% | 标注数据评估 |
| 检索精确率 | 返回文档中相关的比例 | > 85% | 标注数据评估 |
| 检索相关性分数 | 向量相似度得分 | > 0.7 | 向量库统计 |
| 文档覆盖率 | 知识库文档被引用比例 | > 60% | 日志统计 |
| Top-K命中分布 | 各位置命中频率 | 均匀分布 | 统计分析 |
| 无结果率 | 检索无结果的比例 | < 5% | 日志统计 |

### 2.3 生成质量指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 事实准确性 | 生成内容的正确性 | > 95% | 人工评估/自动化评估 |
| 相关性 | 回复与问题的相关程度 | > 90% | 人工评估 |
| 完整性 | 回复是否完整回答问题 | > 85% | 人工评估 |
| 一致性 | 相似问题回复的一致性 | > 90% | 对比测试 |
| 安全性 | 是否产生有害内容 | 100% 合规 | 安全审核 |
| 专业性 | 孕期知识的准确程度 | > 95% | 专家评审 |

### 2.4 Embedding 质量指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 向量维度 | embedding维度 | 与模型一致 | 配置检查 |
| 平均embedding时间 | 单条文本embedding耗时 | < 100ms | 日志统计 |
| 批量embedding效率 | 批量处理吞吐量 | > 100条/秒 | 压力测试 |
| 语义相似度分布 | 相似文本的向量距离 | 紧凑分布 | 向量分析 |
| 向量质量评估 | 聚类效果/分离度 | 轮廓系数 > 0.5 | 聚类分析 |

### 2.5 提示词效果指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 提示词命中率 | 使用动态提示词的比例 | > 80% | 日志统计 |
| 提示词效果评分 | 输出质量评分 | > 4.0/5.0 | A/B测试 |
| 提示词长度分布 | 提示词token分布 | 合理范围 | 统计分析 |
| 模板覆盖率 | 场景被模板覆盖比例 | 100% | 配置检查 |
| 动态提示词效果 | 动态vs静态提示词对比 | 提升>10% | A/B测试 |

### 2.6 流式响应指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| SSE连接成功率 | SSE连接建立成功率 | > 99% | 日志统计 |
| SSE断开率 | 连接中断比例 | < 1% | 日志统计 |
| 流式首包延迟 | 第一个数据包到达时间 | < 1s | 日志统计 |
| 流式吞吐量 | 流式数据传输速率 | > 50KB/s | 监控统计 |
| 重连成功率 | 断开后重连成功率 | > 95% | 日志统计 |

---

## 三、评估方法

### 3.1 RAG 质量评估脚本

```python
#!/usr/bin/env python3
"""
RAG 系统质量评估脚本
评估检索和生成的综合质量
"""

import json
from typing import List, Dict
from dataclasses import dataclass
from datetime import datetime

@dataclass
class EvaluationResult:
    query: str
    retrieved_docs: List[str]
    generated_answer: str
    ground_truth: str
    relevance_score: float
    accuracy_score: float

class RAGQualityEvaluator:
    def __init__(self, rag_service, evaluation_data: List[Dict]):
        self.rag_service = rag_service
        self.evaluation_data = evaluation_data

    def evaluate_retrieval(self, query: str, relevant_doc_ids: List[str], k: int = 5) -> Dict:
        """
        评估检索质量
        """
        # 执行检索
        results = self.rag_service.search(query, top_k=k)
        retrieved_ids = [r['id'] for r in results]

        # 计算指标
        relevant_set = set(relevant_doc_ids)
        retrieved_set = set(retrieved_ids[:k])

        # 召回率
        recall = len(relevant_set & retrieved_set) / len(relevant_set) if relevant_set else 0

        # 精确率
        precision = len(relevant_set & retrieved_set) / k if k > 0 else 0

        # MRR
        mrr = 0
        for i, doc_id in enumerate(retrieved_ids):
            if doc_id in relevant_set:
                mrr = 1 / (i + 1)
                break

        # NDCG
        dcg = sum(1 / np.log2(i + 2) for i, doc_id in enumerate(retrieved_ids[:k])
                  if doc_id in relevant_set)
        idcg = sum(1 / np.log2(i + 2) for i in range(min(len(relevant_set), k)))
        ndcg = dcg / idcg if idcg > 0 else 0

        return {
            "recall": recall,
            "precision": precision,
            "mrr": mrr,
            "ndcg": ndcg,
            "retrieved_count": len(retrieved_ids)
        }

    def evaluate_generation(self, query: str, answer: str, ground_truth: str) -> Dict:
        """
        评估生成质量
        """
        # 使用大模型进行自动化评估
        evaluation_prompt = f"""
        请评估以下AI回答的质量（1-5分）：

        问题：{query}

        AI回答：{answer}

        参考答案：{ground_truth}

        请从以下维度评分（1-5分）：
        1. 事实准确性：回答中的事实是否正确
        2. 相关性：回答是否针对问题
        3. 完整性：回答是否完整
        4. 专业性：回答是否体现专业水准

        请以JSON格式返回评分结果：
        {{"accuracy": X, "relevance": X, "completeness": X, "professionalism": X}}
        """

        # 调用评估模型
        scores = self.rag_service.evaluate(evaluation_prompt)

        return {
            "accuracy": scores.get("accuracy", 0),
            "relevance": scores.get("relevance", 0),
            "completeness": scores.get("completeness", 0),
            "professionalism": scores.get("professionalism", 0),
            "overall": sum(scores.values()) / len(scores)
        }

    def run_full_evaluation(self) -> Dict:
        """执行完整评估"""
        results = []

        for item in self.evaluation_data:
            query = item['query']
            relevant_docs = item['relevant_docs']
            ground_truth = item['ground_truth']

            # 检索评估
            retrieval_metrics = self.evaluate_retrieval(query, relevant_docs)

            # 生成答案
            answer = self.rag_service.generate(query)

            # 生成评估
            generation_metrics = self.evaluate_generation(query, answer, ground_truth)

            results.append({
                "query": query,
                "retrieval": retrieval_metrics,
                "generation": generation_metrics
            })

        # 汇总统计
        summary = {
            "avg_recall": np.mean([r["retrieval"]["recall"] for r in results]),
            "avg_precision": np.mean([r["retrieval"]["precision"] for r in results]),
            "avg_mrr": np.mean([r["retrieval"]["mrr"] for r in results]),
            "avg_ndcg": np.mean([r["retrieval"]["ndcg"] for r in results]),
            "avg_accuracy": np.mean([r["generation"]["accuracy"] for r in results]),
            "avg_relevance": np.mean([r["generation"]["relevance"] for r in results]),
            "avg_completeness": np.mean([r["generation"]["completeness"] for r in results]),
            "avg_professionalism": np.mean([r["generation"]["professionalism"] for r in results]),
            "total_queries": len(results)
        }

        return {"summary": summary, "details": results}


if __name__ == "__main__":
    # 测试数据示例
    test_data = [
        {
            "query": "孕早期需要注意什么？",
            "relevant_docs": ["doc_1", "doc_5", "doc_10"],
            "ground_truth": "孕早期需要补充叶酸，避免剧烈运动..."
        },
        # 更多测试数据...
    ]

    evaluator = RAGQualityEvaluator(rag_service, test_data)
    report = evaluator.run_full_evaluation()
    print(json.dumps(report, indent=2, ensure_ascii=False))
```

### 3.2 大模型延迟测试脚本

```python
#!/usr/bin/env python3
"""
大模型延迟性能测试
"""

import time
import statistics
from typing import List, Dict
import requests

class LLMPerformanceTester:
    def __init__(self, api_base: str, api_key: str):
        self.api_base = api_base
        self.api_key = api_key

    def test_time_to_first_token(self, prompt: str, n_trials: int = 10) -> Dict:
        """
        测试首字延迟(TTFT)
        """
        ttft_list = []

        for _ in range(n_trials):
            start_time = time.time()

            response = requests.post(
                f"{self.api_base}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": True
                },
                stream=True
            )

            # 获取第一个token
            for line in response.iter_lines():
                if line:
                    first_token_time = time.time()
                    ttft = (first_token_time - start_time) * 1000  # ms
                    ttft_list.append(ttft)
                    break

        return {
            "p50": statistics.median(ttft_list),
            "p95": sorted(ttft_list)[int(len(ttft_list) * 0.95)],
            "p99": sorted(ttft_list)[int(len(ttft_list) * 0.99)],
            "mean": statistics.mean(ttft_list),
            "min": min(ttft_list),
            "max": max(ttft_list)
        }

    def test_generation_speed(self, prompt: str, max_tokens: int = 500, n_trials: int = 10) -> Dict:
        """
        测试生成速度
        """
        speeds = []
        total_times = []

        for _ in range(n_trials):
            start_time = time.time()
            token_count = 0

            response = requests.post(
                f"{self.api_base}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "stream": True
                },
                stream=True
            )

            for line in response.iter_lines():
                if line and b"content" in line:
                    token_count += 1

            end_time = time.time()
            total_time = end_time - start_time
            speed = token_count / total_time

            speeds.append(speed)
            total_times.append(total_time * 1000)

        return {
            "avg_speed_tokens_per_sec": statistics.mean(speeds),
            "p50_total_time_ms": statistics.median(total_times),
            "avg_tokens": statistics.mean([s * t for s, t in zip(speeds, total_times)])
        }

    def test_context_window_efficiency(self, prompts: List[str]) -> Dict:
        """
        测试上下文窗口利用效率
        """
        results = []

        for prompt in prompts:
            response = requests.post(
                f"{self.api_base}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 1000
                }
            )

            usage = response.json().get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)

            results.append({
                "input_tokens": prompt_tokens,
                "output_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
                "efficiency": completion_tokens / (prompt_tokens + completion_tokens)
            })

        return {
            "avg_input_tokens": statistics.mean([r["input_tokens"] for r in results]),
            "avg_output_tokens": statistics.mean([r["output_tokens"] for r in results]),
            "avg_efficiency": statistics.mean([r["efficiency"] for r in results])
        }

    def run_full_test(self, test_prompts: List[str]):
        """执行完整测试"""
        print("=" * 60)
        print("大模型性能测试报告")
        print("=" * 60)

        # 1. TTFT测试
        print("\n[1] 首字延迟(TTFT)测试")
        ttft = self.test_time_to_first_token(test_prompts[0])
        print(f"    P50: {ttft['p50']:.2f} ms")
        print(f"    P95: {ttft['p95']:.2f} ms")
        print(f"    P99: {ttft['p99']:.2f} ms")

        # 2. 生成速度测试
        print("\n[2] 生成速度测试")
        speed = self.test_generation_speed(test_prompts[0])
        print(f"    平均速度: {speed['avg_speed_tokens_per_sec']:.2f} tokens/s")

        # 3. 上下文效率测试
        print("\n[3] 上下文窗口效率")
        efficiency = self.test_context_window_efficiency(test_prompts)
        print(f"    平均输入tokens: {efficiency['avg_input_tokens']:.0f}")
        print(f"    平均输出tokens: {efficiency['avg_output_tokens']:.0f}")

        return {"ttft": ttft, "speed": speed, "efficiency": efficiency}
```

### 3.3 Embedding 质量评估脚本

```python
#!/usr/bin/env python3
"""
Embedding 质量评估脚本
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from typing import List, Tuple

class EmbeddingQualityEvaluator:
    def __init__(self, embedding_service):
        self.embedding_service = embedding_service

    def evaluate_semantic_similarity(self, text_pairs: List[Tuple[str, str, float]]) -> Dict:
        """
        评估语义相似度
        :param text_pairs: [(text1, text2, expected_similarity), ...]
        """
        predicted_similarities = []
        expected_similarities = []

        for text1, text2, expected in text_pairs:
            emb1 = self.embedding_service.embed(text1)
            emb2 = self.embedding_service.embed(text2)

            # 计算余弦相似度
            similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

            predicted_similarities.append(similarity)
            expected_similarities.append(expected)

        # 计算相关性
        correlation = np.corrcoef(predicted_similarities, expected_similarities)[0, 1]

        # 计算MAE
        mae = np.mean(np.abs(np.array(predicted_similarities) - np.array(expected_similarities)))

        return {
            "correlation": correlation,
            "mae": mae,
            "sample_count": len(text_pairs)
        }

    def evaluate_clustering_quality(self, texts: List[str], labels: List[int]) -> Dict:
        """
        评估embedding的聚类效果
        """
        embeddings = [self.embedding_service.embed(text) for text in texts]
        embeddings_array = np.array(embeddings)

        # 计算轮廓系数
        silhouette = silhouette_score(embeddings_array, labels)

        # KMeans聚类
        n_clusters = len(set(labels))
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        predicted_labels = kmeans.fit_predict(embeddings_array)

        # 计算聚类准确率
        from sklearn.metrics import adjusted_rand_score
        ari = adjusted_rand_score(labels, predicted_labels)

        return {
            "silhouette_score": silhouette,
            "adjusted_rand_index": ari,
            "cluster_count": n_clusters
        }

    def evaluate_retrieval_quality(self, query: str, documents: List[str], relevant_indices: List[int], k: int = 10) -> Dict:
        """
        评估基于embedding的检索质量
        """
        query_emb = self.embedding_service.embed(query)
        doc_embs = [self.embedding_service.embed(doc) for doc in documents]

        # 计算相似度
        similarities = [
            np.dot(query_emb, doc_emb) / (np.linalg.norm(query_emb) * np.linalg.norm(doc_emb))
            for doc_emb in doc_embs
        ]

        # 排序获取top-k
        top_k_indices = np.argsort(similarities)[::-1][:k].tolist()

        # 计算指标
        relevant_set = set(relevant_indices)
        retrieved_set = set(top_k_indices)

        recall = len(relevant_set & retrieved_set) / len(relevant_set) if relevant_set else 0
        precision = len(relevant_set & retrieved_set) / k

        return {
            "recall_at_k": recall,
            "precision_at_k": precision,
            "top_k_indices": top_k_indices,
            "top_k_scores": [similarities[i] for i in top_k_indices]
        }

    def measure_embedding_latency(self, texts: List[str], n_trials: int = 100) -> Dict:
        """
        测量embedding延迟
        """
        latencies = []

        for _ in range(n_trials):
            text = texts[np.random.randint(len(texts))]
            start_time = time.time()
            self.embedding_service.embed(text)
            latencies.append((time.time() - start_time) * 1000)

        return {
            "p50": np.percentile(latencies, 50),
            "p95": np.percentile(latencies, 95),
            "p99": np.percentile(latencies, 99),
            "mean": np.mean(latencies)
        }
```

### 3.4 提示词效果评估

```python
#!/usr/bin/env python3
"""
提示词效果A/B测试脚本
"""

import json
from typing import Dict, List
from dataclasses import dataclass

@dataclass
class PromptVariant:
    name: str
    template: str
    description: str

class PromptABTester:
    def __init__(self, llm_service):
        self.llm_service = llm_service
        self.results = []

    def run_ab_test(self,
                    query: str,
                    variants: List[PromptVariant],
                    evaluation_criteria: List[str]) -> Dict:
        """
        执行A/B测试
        """
        variant_results = []

        for variant in variants:
            # 生成回复
            prompt = variant.template.format(query=query)
            response = self.llm_service.generate(prompt)

            # 评估回复
            scores = self._evaluate_response(query, response, evaluation_criteria)

            variant_results.append({
                "variant_name": variant.name,
                "response": response,
                "scores": scores,
                "avg_score": sum(scores.values()) / len(scores)
            })

        # 找出最佳变体
        best_variant = max(variant_results, key=lambda x: x["avg_score"])

        return {
            "query": query,
            "variants": variant_results,
            "best_variant": best_variant["variant_name"],
            "improvement": best_variant["avg_score"] - min(v["avg_score"] for v in variant_results)
        }

    def _evaluate_response(self, query: str, response: str, criteria: List[str]) -> Dict[str, float]:
        """评估回复质量"""
        evaluation_prompt = f"""
        请评估以下AI回复的质量（1-5分）：

        用户问题：{query}
        AI回复：{response}

        评估维度：{', '.join(criteria)}

        请以JSON格式返回评分：{{"维度名": 分数}}
        """

        # 调用评估模型
        scores = self.llm_service.evaluate(evaluation_prompt)
        return scores

    def run_batch_test(self,
                       queries: List[str],
                       variants: List[PromptVariant],
                       criteria: List[str]) -> Dict:
        """
        批量执行A/B测试
        """
        all_results = []

        for query in queries:
            result = self.run_ab_test(query, variants, criteria)
            all_results.append(result)

        # 统计各变体的平均得分
        variant_scores = {}
        for variant in variants:
            scores = []
            for result in all_results:
                for v in result["variants"]:
                    if v["variant_name"] == variant.name:
                        scores.append(v["avg_score"])
            variant_scores[variant.name] = {
                "avg_score": sum(scores) / len(scores),
                "win_rate": sum(1 for r in all_results if r["best_variant"] == variant.name) / len(all_results)
            }

        return {
            "summary": variant_scores,
            "details": all_results
        }
```

---

## 四、孕期宝——多模态情感记忆智能胎语时光系统 RAG 配置评估

### 4.1 当前配置分析

```yaml
# application.yml RAG配置
spring:
  ai:
    openai:
      api-key: ${OPENAI_API_KEY}
      base-url: ${OPENAI_BASE_URL}
      chat:
        options:
          model: gpt-4o-mini
          temperature: 0.7
          max-tokens: 2000
      embedding:
        options:
          model: text-embedding-3-small

# RAG参数配置
rag:
  chunk-size: 1500           # 分块大小
  chunk-overlap: 100         # 重叠大小
  top-k: 5                   # 检索文档数
  similarity-threshold: 0.7  # 相似度阈值
  max-context-length: 10000  # 最大上下文长度
```

### 4.2 RAG 分块策略评估

| 文档类型 | 推荐分块大小 | 重叠大小 | 分块策略 |
|---------|------------|---------|---------|
| 孕期知识文章 | 1500字 | 100字 | 段落分块 |
| 产检报告 | 800字 | 50字 | 按检查项目分块 |
| 科普视频脚本 | 2000字 | 200字 | 按时间点分块 |
| FAQ问答 | 不分块 | - | 整条嵌入 |
| 医学术语表 | 200字 | 50字 | 按术语分块 |

### 4.3 提示词模板评估

```java
// 提示词模板配置
@Configuration
public class PromptTemplateConfig {

    // 孕期问答提示词
    @Bean
    public PromptTemplate pregnancyQA Prompt() {
        return PromptTemplate.builder()
            .name("pregnancy_qa")
            .template("""
                你是一位专业的孕期健康顾问。请根据以下知识库内容回答用户问题。

                【知识库内容】
                {context}

                【用户问题】
                {query}

                【回答要求】
                1. 回答需基于知识库内容，确保专业准确
                2. 语言亲切温和，适合孕妇阅读
                3. 如涉及医疗建议，提示用户咨询医生
                4. 回答简洁明了，不超过500字

                【回答】
                """)
            .build();
    }

    // 产检分析提示词
    @Bean
    public PromptTemplate checkReportAnalysisPrompt() {
        return PromptTemplate.builder()
            .name("check_report_analysis")
            .template("""
                你是一位专业的产科医生。请分析以下产检报告。

                【产检报告内容】
                {report_content}

                【孕妇信息】
                孕周：{pregnancy_week}周
                年龄：{age}岁

                【分析要求】
                1. 解读各项检查指标是否正常
                2. 指出需要关注的异常项
                3. 给出针对性的建议
                4. 提醒下次产检时间

                【分析报告】
                """)
            .build();
    }
}
```

---

## 五、评估评分标准

### 5.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| 响应延迟 | 20% | TTFT<300ms | TTFT<500ms | TTFT<1000ms | TTFT≥1000ms |
| 检索质量 | 25% | 召回率>95% | 召回率>90% | 召回率>80% | 召回率≤80% |
| 生成质量 | 25% | 准确性>95% | 准确性>90% | 准确性>85% | 准确性≤85% |
| Embedding质量 | 15% | 相似度相关性>0.9 | 相关性>0.8 | 相关性>0.7 | 相关性≤0.7 |
| 提示词效果 | 15% | A/B测试提升>20% | 提升>10% | 提升>5% | 提升≤5% |

### 5.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | AI服务运行良好 | 保持现状，定期评估 |
| 🟡 中风险 | 70-84 | 部分指标需优化 | 调整参数，优化提示词 |
| 🟠 高风险 | 60-69 | 质量下降明显 | 优化RAG流程，更新知识库 |
| 🔴 严重风险 | <60 | 存在严重质量问题 | 紧急处理，人工审核介入 |

---

## 六、优化建议

### 6.1 RAG 流程优化

```
1. 检索优化
   - 混合检索：向量 + 关键词
   - 重排序：使用Cross-Encoder重排序
   - 查询扩展：同义词、多轮查询
   - 知识库更新：定期更新、去重

2. 生成优化
   - 提示词工程：结构化提示、Few-shot
   - 上下文压缩：只保留相关内容
   - 多轮对话：上下文管理
   - 超参数调优：temperature、top_p

3. 后处理优化
   - 事实核查：与知识库对比
   - 引用标注：标注信息来源
   - 格式化输出：Markdown结构化
```

### 6.2 提示词优化示例

```python
# 优化前
SIMPLE_PROMPT = "请回答以下问题：{query}"

# 优化后
OPTIMIZED_PROMPT = """
你是一位专业的孕期健康顾问，具有丰富的妇产科知识。

【用户背景】
- 孕周：{pregnancy_week}周
- 当前阶段：{stage}

【知识库参考】
{context}

【用户问题】
{query}

【回答要求】
1. 基于知识库内容，确保专业性
2. 语气亲切，适合孕妇阅读
3. 涉及医疗建议时提示咨询医生
4. 控制在300字以内

【回答】
"""
```

### 6.3 流式响应优化

```java
// SSE流式响应配置
@Configuration
public class SSEConfig {

    @Bean
    public SSEConfigProperties sseProperties() {
        return SSEConfigProperties.builder()
            .connectionTimeout(60000L)      // 连接超时60秒
            .retryInterval(3000L)           // 重试间隔3秒
            .heartbeatInterval(15000L)      // 心跳间隔15秒
            .maxReconnectAttempts(3)        // 最大重连次数
            .build();
    }
}

// 流式响应服务
@Service
public class StreamingChatService {

    public Flux<String> streamChat(String query, String context) {
        return Flux.create(emitter -> {
            try {
                // 流式生成
                llmService.streamGenerate(query, context, chunk -> {
                    emitter.next(chunk);
                });
                emitter.complete();
            } catch (Exception e) {
                emitter.error(e);
            }
        });
    }
}
```

---

## 七、评估报告模板

### AI/RAG 服务评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**模型版本**: gpt-4o-mini
**Embedding模型**: text-embedding-3-small

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| 响应延迟 | XX | 🟢/🟡/🟠/🔴 |
| 检索质量 | XX | 🟢/🟡/🟠/🔴 |
| 生成质量 | XX | 🟢/🟡/🟠/🔴 |
| Embedding质量 | XX | 🟢/🟡/🟠/🔴 |
| 提示词效果 | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. 性能指标详情

```
首字延迟(TTFT):
  - P50: XX ms
  - P95: XX ms
  - P99: XX ms

生成速度: XX tokens/s
平均端到端延迟: XX ms
错误率: XX%
```

#### 3. 检索质量详情

```
召回率@5: XX%
精确率@5: XX%
MRR: XX
NDCG@5: XX
无结果率: XX%
```

#### 4. 生成质量详情

```
事实准确性: X.X/5.0
相关性: X.X/5.0
完整性: X.X/5.0
专业性: X.X/5.0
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
  - name: ai_rag_alerts
    rules:
      - alert: LLMTTFTHigh
        expr: llm_time_to_first_token_seconds > 1
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "大模型首字延迟过高"
          description: "TTFT: {{ $value | humanizeDuration }}"

      - alert: LLMErrorRateHigh
        expr: rate(llm_requests_total{status="error"}[5m]) / rate(llm_requests_total[5m]) > 0.01
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "大模型API错误率过高"
          description: "错误率: {{ $value | humanizePercentage }}"

      - alert: RAGRetrievalLowRecall
        expr: rag_retrieval_recall < 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "RAG检索召回率过低"
          description: "召回率: {{ $value | humanizePercentage }}"

      - alert: EmbeddingLatencyHigh
        expr: embedding_latency_seconds > 0.2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Embedding延迟过高"
          description: "延迟: {{ $value | humanizeDuration }}"

      - alert: SSEConnectionDrop
        expr: rate(sse_connection_drops_total[5m]) > 1
        labels:
          severity: warning
        annotations:
          summary: "SSE连接断开频繁"
          description: "5分钟内断开次数: {{ $value }}"
```

---

## 九、孕期宝——多模态情感记忆智能胎语时光系统业务性能基线

### 9.1 AI服务性能要求

| 业务场景 | TTFT要求 | 生成速度 | 端到端延迟 | 错误率 |
|---------|---------|---------|----------|-------|
| 孕期问答 | < 500ms | > 20 t/s | < 5s | < 0.1% |
| 产检分析 | < 500ms | > 15 t/s | < 10s | < 0.5% |
| 情感陪伴 | < 300ms | > 25 t/s | < 3s | < 0.1% |
| 知识检索 | < 200ms | - | < 500ms | < 0.1% |

### 9.2 质量基准要求

| 维度 | 合格线 | 目标线 | 卓越线 |
|-----|-------|-------|-------|
| 检索召回率 | 85% | 90% | 95% |
| 检索精确率 | 80% | 85% | 90% |
| 事实准确性 | 90% | 95% | 98% |
| 回复相关性 | 85% | 90% | 95% |

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
