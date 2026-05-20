# Neo4j 图数据库评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统的 Neo4j 图数据库进行全面性能评估，确保知识图谱查询的效率和准确性，支持家庭成员关系、知识点关联等图结构数据的高效处理。

---

## 二、核心评估指标

### 2.1 查询性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 查询延迟(P50) | 50%查询的响应时间 | < 10ms | `CALL dbms.queryLog()` |
| 查询延迟(P95) | 95%查询的响应时间 | < 50ms | 慢查询日志 |
| 查询延迟(P99) | 99%查询的响应时间 | < 100ms | 慢查询日志 |
| 查询QPS | 每秒查询数 | ≥ 100 | 统计日志 |
| 慢查询比例 | 超过阈值的查询比例 | < 1% | `dbms.track_query` |
| 查询超时率 | 超时查询占比 | = 0 | 错误日志 |

### 2.2 图遍历性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 1跳查询延迟 | 单跳关系查询时间 | < 5ms | 基准测试 |
| 2跳查询延迟 | 两跳关系查询时间 | < 20ms | 基准测试 |
| 3跳查询延迟 | 三跳关系查询时间 | < 100ms | 基准测试 |
| 最短路径延迟 | 两点间最短路径计算时间 | < 50ms | Cypher PROFILE |
| 全图扫描次数 | 全节点扫描的查询次数 | = 0 | 执行计划分析 |
| 索引命中率 | 使用索引的查询比例 | > 95% | `db.indexes()` |

### 2.3 数据模型指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 节点数量 | 图中节点总数 | 监控增长趋势 | `MATCH (n) RETURN count(n)` |
| 关系数量 | 图中关系总数 | 监控增长趋势 | `MATCH ()-[r]->() RETURN count(r)` |
| 平均节点度 | 平均每个节点的关系数 | < 100 | 统计计算 |
| 最大节点度 | 节点的最大关系数 | < 10000 | 度中心性分析 |
| 节点标签分布 | 各类型节点数量 | 均衡分布 | `CALL db.labels()` |
| 关系类型分布 | 各类型关系数量 | 均衡分布 | `CALL db.relationshipTypes()` |

### 2.4 存储与内存指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 数据库大小 | 磁盘占用空间 | < 阈值的80% | `du -sh data/` |
| 页面缓存命中率 | 内存缓存命中率 | > 99% | `dbms.metrics` |
| 堆内存使用率 | JVM堆使用比例 | < 80% | JMX监控 |
| 页面缓存使用率 | 页面缓存使用比例 | < 90% | `dbms.metrics` |
| 事务日志大小 | 事务日志文件大小 | < 1GB | 文件系统监控 |

### 2.5 事务与锁指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 事务吞吐量 | 每秒事务数 | ≥ 200 | 统计日志 |
| 事务平均耗时 | 事务平均执行时间 | < 50ms | 统计日志 |
| 活跃事务数 | 当前执行中的事务 | < 100 | `CALL dbms.listTransactions()` |
| 阻塞事务数 | 等待锁的事务数 | < 10 | 锁监控 |
| 死锁次数 | 死锁发生次数 | = 0 | 错误日志 |
| 锁等待时间 | 等待锁的平均时间 | < 10ms | 锁监控 |

### 2.6 集群指标（企业版）

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 集群状态 | Raft集群健康状态 | healthy | `CALL dbms.cluster.overview()` |
| Leader节点 | 当前Leader节点 | 单一稳定 | `CALL dbms.cluster.overview()` |
| 复制延迟 | 从库落后主库的事务数 | < 100 | 复制监控 |
| 心跳延迟 | 节点间心跳延迟 | < 100ms | Raft监控 |

---

## 三、评估方法

### 3.1 性能监控脚本

```cypher
// ========================================
// Neo4j 性能快照采集 Cypher 脚本
// 执行频率：每5分钟
// ========================================

// 1. 数据库基本信息
CALL dbms.components()
YIELD name, versions, edition
RETURN name, versions, edition;

// 2. 节点和关系统计
MATCH (n)
WITH count(n) as nodeCount
MATCH ()-[r]->()
RETURN nodeCount as totalNodes, count(r) as totalRelationships;

// 3. 节点标签分布
CALL db.labels()
YIELD label
CALL {
    WITH label
    MATCH (n:`label`)
    RETURN count(n) as count
}
RETURN label, count
ORDER BY count DESC;

// 4. 关系类型分布
CALL db.relationshipTypes()
YIELD relationshipType
CALL {
    WITH relationshipType
    MATCH ()-[r:`relationshipType`]->()
    RETURN count(r) as count
}
RETURN relationshipType, count
ORDER BY count DESC;

// 5. 索引使用情况
CALL db.indexes()
YIELD name, state, populationPercent, type, labelsOrTypes, properties
RETURN name, state, populationPercent, type, labelsOrTypes, properties;

// 6. 当前活跃事务
CALL dbms.listTransactions()
YIELD transactionId, username, metaData, currentQueryId, currentQuery, status, startTime
WHERE status = 'Running'
RETURN transactionId, username, currentQuery, status, startTime
ORDER BY startTime;

// 7. 慢查询统计（需开启查询日志）
CALL dbms.listQueries()
YIELD queryId, username, query, elapsedTimeMillis, status
WHERE elapsedTimeMillis > 1000
RETURN queryId, username, query, elapsedTimeMillis, status
ORDER BY elapsedTimeMillis DESC
LIMIT 20;
```

### 3.2 图遍历性能测试脚本

```cypher
// ========================================
// 图遍历性能基准测试
// ========================================

// 测试1: 1跳查询 - 查找用户的所有家庭成员
PROFILE
MATCH (u:User {id: $userId})-[:MEMBER_OF]->(f:Family)<-[:MEMBER_OF]-(m:User)
RETURN m.name, m.role
LIMIT 20;

// 测试2: 2跳查询 - 查找用户相关的所有知识点
PROFILE
MATCH (u:User {id: $userId})-[:MEMBER_OF]->(f:Family)-[:HAS_PREGNANCY]->(p:Pregnancy)
      (p)-[:RELATED_TO]->(k:Knowledge)
RETURN k.title, k.category
LIMIT 50;

// 测试3: 3跳查询 - 知识图谱关联推荐
PROFILE
MATCH path = (k1:Knowledge {id: $knowledgeId})-[:RELATED_TO*1..3]-(k2:Knowledge)
RETURN k2.title, length(path) as distance
ORDER BY distance
LIMIT 10;

// 测试4: 最短路径查询
PROFILE
MATCH path = shortestPath(
    (u1:User {id: $user1Id})-[*]-(u2:User {id: $user2Id})
)
RETURN path;

// 测试5: 全图模式匹配
PROFILE
MATCH (u:User)-[:MEMBER_OF]->(f:Family)-[:HAS_PREGNANCY]->(p:Pregnancy)
WHERE p.week = $currentWeek
RETURN u.name, f.familyName, p.week;

// 测试6: 聚合查询
PROFILE
MATCH (k:Knowledge)-[:IN_CATEGORY]->(c:Category)
RETURN c.name, count(k) as knowledgeCount
ORDER BY knowledgeCount DESC;
```

### 3.3 Python 性能评估脚本

```python
#!/usr/bin/env python3
"""
Neo4j 性能评估脚本
依赖: neo4j-driver, time, statistics
"""

from neo4j import GraphDatabase
import time
import statistics
from typing import List, Dict

class Neo4jPerformanceEvaluator:
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="password"):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def measure_query_latency(self, query: str, parameters: dict = None, n_trials: int = 100) -> dict:
        """
        测量查询延迟
        """
        latencies = []

        with self.driver.session() as session:
            for _ in range(n_trials):
                start_time = time.time()
                result = session.run(query, parameters or {})
                result.consume()  # 确保结果完全获取
                end_time = time.time()

                latencies.append((end_time - start_time) * 1000)  # ms

        return {
            "p50": statistics.median(latencies),
            "p95": sorted(latencies)[int(len(latencies) * 0.95)],
            "p99": sorted(latencies)[int(len(latencies) * 0.99)],
            "mean": statistics.mean(latencies),
            "min": min(latencies),
            "max": max(latencies)
        }

    def test_1hop_query(self, user_id: int) -> dict:
        """测试1跳查询"""
        query = """
        MATCH (u:User {id: $userId})-[:MEMBER_OF]->(f:Family)<-[:MEMBER_OF]-(m:User)
        RETURN m.name
        LIMIT 20
        """
        return self.measure_query_latency(query, {"userId": user_id})

    def test_2hop_query(self, user_id: int) -> dict:
        """测试2跳查询"""
        query = """
        MATCH (u:User {id: $userId})-[:MEMBER_OF]->(f:Family)-[:HAS_PREGNANCY]->(p:Pregnancy)
        RETURN p.week
        LIMIT 10
        """
        return self.measure_query_latency(query, {"userId": user_id})

    def test_shortest_path(self, user1_id: int, user2_id: int) -> dict:
        """测试最短路径查询"""
        query = """
        MATCH path = shortestPath(
            (u1:User {id: $user1Id})-[*]-(u2:User {id: $user2Id})
        )
        RETURN length(path)
        """
        return self.measure_query_latency(query, {"user1Id": user1_id, "user2Id": user2_id})

    def test_graph_traversal(self, knowledge_id: int, max_depth: int = 3) -> dict:
        """测试图遍历查询"""
        query = """
        MATCH path = (k1:Knowledge {id: $knowledgeId})-[:RELATED_TO*1..3]-(k2:Knowledge)
        RETURN k2.title, length(path) as distance
        ORDER BY distance
        LIMIT 10
        """
        return self.measure_query_latency(query, {"knowledgeId": knowledge_id})

    def get_graph_stats(self) -> dict:
        """获取图统计信息"""
        with self.driver.session() as session:
            # 节点统计
            node_count = session.run("MATCH (n) RETURN count(n) as count").single()["count"]

            # 关系统计
            rel_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()["count"]

            # 标签统计
            labels = session.run("CALL db.labels() YIELD label RETURN label").value()

            # 关系类型统计
            rel_types = session.run("CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType").value()

            return {
                "node_count": node_count,
                "relationship_count": rel_count,
                "labels": labels,
                "relationship_types": rel_types
            }

    def run_full_evaluation(self, test_user_id: int):
        """执行完整评估"""
        print("=" * 60)
        print("Neo4j 图数据库性能评估报告")
        print("=" * 60)

        # 1. 图统计信息
        print("\n[1] 图统计信息")
        stats = self.get_graph_stats()
        print(f"    节点数量: {stats['node_count']:,}")
        print(f"    关系数量: {stats['relationship_count']:,}")
        print(f"    标签类型: {len(stats['labels'])}")
        print(f"    关系类型: {len(stats['relationship_types'])}")

        # 2. 1跳查询测试
        print("\n[2] 1跳查询性能测试")
        result = self.test_1hop_query(test_user_id)
        print(f"    P50延迟: {result['p50']:.2f} ms")
        print(f"    P95延迟: {result['p95']:.2f} ms")
        print(f"    P99延迟: {result['p99']:.2f} ms")

        # 3. 2跳查询测试
        print("\n[3] 2跳查询性能测试")
        result = self.test_2hop_query(test_user_id)
        print(f"    P50延迟: {result['p50']:.2f} ms")
        print(f"    P95延迟: {result['p95']:.2f} ms")
        print(f"    P99延迟: {result['p99']:.2f} ms")

        return stats


if __name__ == "__main__":
    evaluator = Neo4jPerformanceEvaluator(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="your_password"
    )

    try:
        evaluator.run_full_evaluation(test_user_id=1)
    finally:
        evaluator.close()
```

### 3.4 索引优化评估

```cypher
// ========================================
// 索引健康度评估
// ========================================

// 1. 查看所有索引
CALL db.indexes()
YIELD name, state, populationPercent, type, labelsOrTypes, properties
RETURN name, state, populationPercent, type, labelsOrTypes, properties
ORDER BY state, name;

// 2. 检查未使用的索引
CALL db.indexes()
YIELD name, state
WHERE state = 'ONLINE'
RETURN name, state;

// 3. 创建推荐的索引
// User节点索引
CREATE INDEX user_id_index IF NOT EXISTS FOR (u:User) ON (u.id);
CREATE INDEX user_phone_index IF NOT EXISTS FOR (u:User) ON (u.phone);

// Family节点索引
CREATE INDEX family_id_index IF NOT EXISTS FOR (f:Family) ON (f.id);
CREATE INDEX family_code_index IF NOT EXISTS FOR (f:Family) ON (f.inviteCode);

// Knowledge节点索引
CREATE INDEX knowledge_id_index IF NOT EXISTS FOR (k:Knowledge) ON (k.id);
CREATE INDEX knowledge_category_index IF NOT EXISTS FOR (k:Knowledge) ON (k.category);

// Pregnancy节点索引
CREATE INDEX pregnancy_id_index IF NOT EXISTS FOR (p:Pregnancy) ON (p.id);
CREATE INDEX pregnancy_week_index IF NOT EXISTS FOR (p:Pregnancy) ON (p.week);

// 复合索引示例
CREATE INDEX user_family_index IF NOT EXISTS FOR (u:User) ON (u.id, u.familyId);

// 全文索引示例
CREATE FULLTEXT INDEX knowledge_fulltext IF NOT EXISTS
FOR (k:Knowledge)
ON EACH [k.title, k.content];
```

### 3.5 执行计划分析

```cypher
// ========================================
// 执行计划分析方法
// ========================================

// 使用 EXPLAIN 查看执行计划（不实际执行）
EXPLAIN
MATCH (u:User {id: 1})-[:MEMBER_OF]->(f:Family)
RETURN f.familyName;

// 使用 PROFILE 执行并查看详细统计
PROFILE
MATCH (u:User {id: 1})-[:MEMBER_OF]->(f:Family)
RETURN f.familyName;

// 关注以下指标：
// - dbhits: 数据库访问次数，越少越好
// - rows: 返回的行数
// - pageCacheHits/pageCacheMisses: 页面缓存命中率
// - time: 执行时间

// 优化示例：避免笛卡尔积
// 不推荐
MATCH (u:User), (f:Family)
WHERE u.familyId = f.id
RETURN u, f;

// 推荐
MATCH (u:User)-[:MEMBER_OF]->(f:Family)
RETURN u, f;
```

---

## 四、孕期宝——多模态情感记忆智能胎语时光系统图模型设计

### 4.1 核心节点类型

| 节点标签 | 属性 | 说明 |
|---------|-----|------|
| User | id, name, phone, role | 用户节点 |
| Family | id, familyName, inviteCode | 家庭节点 |
| Pregnancy | id, week, dueDate, startDate | 孕期记录节点 |
| Knowledge | id, title, content, category | 知识点节点 |
| Category | id, name, description | 知识分类节点 |
| CheckItem | id, name, week, importance | 产检项目节点 |
| Symptom | id, name, description, severity | 症状节点 |

### 4.2 核心关系类型

| 关系类型 | 起始节点 | 终止节点 | 说明 |
|---------|---------|---------|------|
| MEMBER_OF | User | Family | 用户属于家庭 |
| HAS_PREGNANCY | Family | Pregnancy | 家庭有孕期记录 |
| RELATED_TO | Knowledge | Knowledge | 知识点关联 |
| IN_CATEGORY | Knowledge | Category | 知识点属于分类 |
| RECOMMENDED_AT | Knowledge | Pregnancy | 知识推荐孕周 |
| CHECK_AT | CheckItem | Pregnancy | 产检项目推荐孕周 |
| EXPERIENCED | User | Symptom | 用户经历的症状 |
| CARED_BY | User | User | 关怀关系（配偶） |

### 4.3 图模型创建脚本

```cypher
// ========================================
// 孕期宝——多模态情感记忆智能胎语时光系统图模型创建脚本
// ========================================

// 1. 创建约束和索引
// 用户约束
CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE;
CREATE CONSTRAINT user_phone_unique IF NOT EXISTS FOR (u:User) REQUIRE u.phone IS UNIQUE;

// 家庭约束
CREATE CONSTRAINT family_id_unique IF NOT EXISTS FOR (f:Family) REQUIRE f.id IS UNIQUE;
CREATE CONSTRAINT family_code_unique IF NOT EXISTS FOR (f:Family) REQUIRE f.inviteCode IS UNIQUE;

// 知识点约束
CREATE CONSTRAINT knowledge_id_unique IF NOT EXISTS FOR (k:Knowledge) REQUIRE k.id IS UNIQUE;

// 2. 创建示例数据
// 创建用户
CREATE (u1:User {id: 1, name: '张三', phone: '13800138000', role: 'father'})
CREATE (u2:User {id: 2, name: '李四', phone: '13800138001', role: 'mother'});

// 创建家庭
CREATE (f:Family {id: 1, familyName: '幸福之家', inviteCode: 'ABC123'});

// 创建孕期记录
CREATE (p:Pregnancy {id: 1, week: 20, dueDate: date('2026-08-01'), startDate: date('2026-01-01')});

// 创建知识点
CREATE (k1:Knowledge {id: 1, title: '孕期营养', content: '...', category: 'nutrition'})
CREATE (k2:Knowledge {id: 2, title: '产检指南', content: '...', category: 'checkup'});

// 创建分类
CREATE (c1:Category {id: 1, name: '营养保健', description: '孕期营养相关知识'})
CREATE (c2:Category {id: 2, name: '产检指南', description: '产检项目相关知识'});

// 创建关系
CREATE (u1)-[:MEMBER_OF {role: 'father'}]->(f)
CREATE (u2)-[:MEMBER_OF {role: 'mother'}]->(f)
CREATE (f)-[:HAS_PREGNANCY]->(p)
CREATE (k1)-[:IN_CATEGORY]->(c1)
CREATE (k2)-[:IN_CATEGORY]->(c2)
CREATE (k1)-[:RELATED_TO {weight: 0.8}]->(k2)
CREATE (k1)-[:RECOMMENDED_AT {priority: 1}]->(p);
```

---

## 五、评估评分标准

### 5.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| 查询延迟 | 25% | P99<50ms | P99<100ms | P99<200ms | P99≥200ms |
| 图遍历效率 | 20% | 3跳<50ms | 3跳<100ms | 3跳<200ms | 3跳≥200ms |
| 索引效率 | 20% | 命中率>99% | 命中率>95% | 命中率>90% | 命中率≤90% |
| 内存管理 | 15% | 使用率<60% | 使用率<80% | 使用率<90% | 使用率≥90% |
| 事务性能 | 10% | 无锁等待, 无死锁 | 锁等待<10ms | 锁等待<50ms | 有死锁 |
| 数据模型 | 10% | 设计合理, 索引完善 | 设计良好 | 设计一般 | 设计混乱 |

### 5.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | 图数据库运行良好 | 保持现状，定期巡检 |
| 🟡 中风险 | 70-84 | 部分指标需优化 | 优化查询，调整索引 |
| 🟠 高风险 | 60-69 | 性能下降明显 | 优化数据模型，扩容 |
| 🔴 严重风险 | <60 | 存在严重问题 | 紧急处理，重构模型 |

---

## 六、优化建议

### 6.1 查询优化策略

```cypher
// 1. 使用参数化查询
// 不推荐
MATCH (u:User {id: 1}) RETURN u;

// 推荐
MATCH (u:User {id: $userId}) RETURN u;

// 2. 限制返回结果
MATCH (u:User)-[:MEMBER_OF]->(f:Family)
RETURN u, f
LIMIT 100;  // 添加LIMIT

// 3. 使用索引提示
MATCH (u:User)
USING INDEX u:User(id)
WHERE u.id = $userId
RETURN u;

// 4. 避免全图扫描
// 不推荐
MATCH (n) WHERE n.name = 'xxx' RETURN n;

// 推荐
MATCH (n:User) WHERE n.name = 'xxx' RETURN n;

// 5. 使用 WITH 分阶段处理
MATCH (u:User)-[:MEMBER_OF]->(f:Family)
WITH f, count(u) as memberCount
WHERE memberCount > 1
RETURN f.familyName, memberCount;

// 6. 使用 UNWIND 批量操作
UNWIND $users AS user
MERGE (u:User {id: user.id})
SET u.name = user.name;
```

### 6.2 索引优化建议

```cypher
// 1. 为所有查询属性创建索引
CREATE INDEX FOR (n:Label) ON (n.property);

// 2. 创建复合索引
CREATE INDEX FOR (n:Label) ON (n.prop1, n.prop2);

// 3. 创建全文索引
CREATE FULLTEXT INDEX searchIndex
FOR (n:Label)
ON EACH [n.prop1, n.prop2];

// 4. 定期重建索引
CALL db.index.fulltext.awaitEventuallyConsistentIndexRefresh();
```

### 6.3 内存配置优化

```conf
# neo4j.conf 配置优化

# 堆内存配置（建议为物理内存的50%）
dbms.memory.heap.initial_size=4G
dbms.memory.heap.max_size=4G

# 页面缓存配置（建议为剩余内存的50-70%）
dbms.memory.pagecache.size=4G

# 事务日志配置
dbms.tx_log.rotation.retention_policy=100M size

# 查询日志配置
dbms.logs.query.enabled=true
dbms.logs.query.threshold=1s

# 并发配置
dbms.threads.worker_count=CPU核心数
```

---

## 七、评估报告模板

### Neo4j 图数据库性能评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**Neo4j版本**: 5.x
**部署模式**: 单机/集群

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| 查询延迟 | XX | 🟢/🟡/🟠/🔴 |
| 图遍历效率 | XX | 🟢/🟡/🟠/🔴 |
| 索引效率 | XX | 🟢/🟡/🟠/🔴 |
| 内存管理 | XX | 🟢/🟡/🟠/🔴 |
| 事务性能 | XX | 🟢/🟡/🟠/🔴 |
| 数据模型 | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. 图数据统计

```
节点总数: XX
关系总数: XX
标签类型数: XX
关系类型数: XX
平均节点度: XX
```

#### 3. 查询性能详情

```
1跳查询P99延迟: XX ms
2跳查询P99延迟: XX ms
3跳查询P99延迟: XX ms
最短路径P99延迟: XX ms
```

#### 4. 资源使用详情

```
堆内存使用: XX%
页面缓存命中率: XX%
数据库大小: XX GB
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
  - name: neo4j_alerts
    rules:
      - alert: Neo4jQueryLatencyHigh
        expr: histogram_quantile(0.99, rate(neo4j_transaction_query_time_seconds_bucket[5m])) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Neo4j查询延迟过高"
          description: "P99延迟: {{ $value | humanizeDuration }}"

      - alert: Neo4jHeapMemoryHigh
        expr: neo4j_vm_memory_heap_used_bytes / neo4j_vm_memory_heap_max_bytes > 0.9
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Neo4j堆内存使用率过高"
          description: "堆内存使用率: {{ $value | humanizePercentage }}"

      - alert: Neo4jPageCacheHitRateLow
        expr: |
          neo4j_page_cache_hits_total / (neo4j_page_cache_hits_total + neo4j_page_cache_faults_total) < 0.95
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Neo4j页面缓存命中率过低"
          description: "缓存命中率: {{ $value | humanizePercentage }}"

      - alert: Neo4jDeadlockDetected
        expr: increase(neo4j_deadlocks_total[5m]) > 0
        labels:
          severity: critical
        annotations:
          summary: "Neo4j检测到死锁"
          description: "5分钟内死锁次数: {{ $value }}"
```

---

## 九、孕期宝——多模态情感记忆智能胎语时光系统业务性能基线

### 9.1 业务查询性能要求

| 业务场景 | 查询类型 | QPS要求 | P99延迟要求 |
|---------|---------|--------|------------|
| 家庭成员关系 | 1跳 | 100 | < 20ms |
| 孕期关联推荐 | 2跳 | 50 | < 50ms |
| 知识图谱检索 | 3跳 | 30 | < 100ms |
| 配偶关怀路径 | 最短路径 | 20 | < 50ms |

### 9.2 推荐配置

```yaml
# application.yml Neo4j配置
graph:
  neo4j:
    enabled: ${NEO4J_ENABLED:false}
    uri: ${NEO4J_URI:bolt://localhost:7687}
    username: ${NEO4J_USERNAME:neo4j}
    password: ${NEO4J_PASSWORD:password}
    max-connection-pool-size: 50
    connection-timeout-ms: 30000
    query-timeout-ms: 60000
    slow-query-threshold-ms: 1000
```

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
