package com.anmory.yunji.graph.config;

import lombok.Getter;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Record;
import org.neo4j.driver.Result;
import org.neo4j.driver.Session;
import org.neo4j.driver.Transaction;
import org.neo4j.driver.Value;
import org.neo4j.driver.summary.ResultSummary;
import org.neo4j.driver.summary.SummaryCounters;
import org.neo4j.driver.types.Node;
import org.neo4j.driver.types.Path;
import org.neo4j.driver.types.Relationship;

import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.function.Function;

/**
 * 图谱操作模板
 * 提供统一的 Neo4j 操作接口
 *
 * 设计理念：
 * 1. 封装常用的 Cypher 操作，简化代码
 * 2. 支持同步和异步操作
 * 3. 提供事务管理
 * 4. 自动处理资源释放
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Slf4j
@Getter
@RequiredArgsConstructor
public class GraphTemplate {

    private final Driver driver;
    private final Neo4jProperties properties;

    // 异步执行器
    private final ExecutorService asyncExecutor = Executors.newFixedThreadPool(
            Runtime.getRuntime().availableProcessors() * 2,
            r -> {
                Thread t = new Thread(r, "graph-async-executor");
                t.setDaemon(true);
                return t;
            }
    );

    // ==================== 基础操作 ====================

    /**
     * 执行查询并返回结果列表
     */
    public List<Map<String, Object>> query(String cypher, Map<String, Object> params) {
        return execute(session -> {
            Result result = session.run(cypher, params != null ? params : Collections.emptyMap());
            List<Map<String, Object>> records = new ArrayList<>();
            while (result.hasNext()) {
                Record record = result.next();
                Map<String, Object> map = new LinkedHashMap<>();
                for (String key : result.keys()) {
                    map.put(key, convertValue(record.get(key)));
                }
                records.add(map);
            }
            return records;
        });
    }

    /**
     * 执行单条查询，返回单条记录
     */
    public Optional<Map<String, Object>> queryOne(String cypher, Map<String, Object> params) {
        return execute(session -> {
            Result result = session.run(cypher, params != null ? params : Collections.emptyMap());
            if (result.hasNext()) {
                Record record = result.next();
                Map<String, Object> map = new LinkedHashMap<>();
                for (String key : result.keys()) {
                    map.put(key, convertValue(record.get(key)));
                }
                return Optional.of(map);
            }
            return Optional.empty();
        });
    }

    /**
     * 执行更新操作
     */
    public int executeUpdate(String cypher, Map<String, Object> params) {
        return execute(session -> {
            Result result = session.run(cypher, params != null ? params : Collections.emptyMap());
            ResultSummary summary = result.consume();
            SummaryCounters counters = summary.counters();
            return counters.nodesCreated() + counters.nodesDeleted() +
                    counters.relationshipsCreated() + counters.relationshipsDeleted();
        });
    }

    /**
     * 异步执行更新操作
     */
    public CompletableFuture<Integer> executeUpdateAsync(String cypher, Map<String, Object> params) {
        return CompletableFuture.supplyAsync(() -> executeUpdate(cypher, params), asyncExecutor);
    }

    // ==================== 节点操作 ====================

    /**
     * 创建节点
     */
    public String createNode(String label, Map<String, Object> properties) {
        String nodeId = UUID.randomUUID().toString();
        Map<String, Object> params = new HashMap<>(properties);
        params.put("nodeId", nodeId);
        params.put("createdAt", LocalDateTime.now());
        params.put("updatedAt", LocalDateTime.now());

        String cypher = String.format(
                "CREATE (n:%s $props) RETURN n.nodeId as nodeId",
                label
        );
        query(cypher, Map.of("props", params));
        return nodeId;
    }

    /**
     * 创建带多个标签的节点
     */
    public String createNode(String[] labels, Map<String, Object> properties) {
        String nodeId = UUID.randomUUID().toString();
        Map<String, Object> params = new HashMap<>(properties);
        params.put("nodeId", nodeId);
        params.put("createdAt", LocalDateTime.now());
        params.put("updatedAt", LocalDateTime.now());

        String labelStr = String.join(":", labels);
        String cypher = String.format("CREATE (n:%s $props) RETURN n.nodeId as nodeId", labelStr);
        query(cypher, Map.of("props", params));
        return nodeId;
    }

    /**
     * 根据 ID 查找节点
     */
    public Optional<Map<String, Object>> findNodeById(String nodeId) {
        String cypher = "MATCH (n {nodeId: $nodeId}) RETURN n";
        return queryOne(cypher, Map.of("nodeId", nodeId));
    }

    /**
     * 根据标签和属性查找节点
     */
    public List<Map<String, Object>> findNodes(String label, String property, Object value) {
        String cypher = String.format("MATCH (n:%s {%s: $value}) RETURN n", label, property);
        return query(cypher, Map.of("value", value));
    }

    /**
     * 更新节点属性
     */
    public boolean updateNode(String nodeId, Map<String, Object> properties) {
        properties.put("updatedAt", LocalDateTime.now());
        String cypher = "MATCH (n {nodeId: $nodeId}) SET n += $props RETURN n";
        List<Map<String, Object>> result = query(cypher, Map.of("nodeId", nodeId, "props", properties));
        return !result.isEmpty();
    }

    /**
     * 删除节点
     */
    public boolean deleteNode(String nodeId) {
        String cypher = "MATCH (n {nodeId: $nodeId}) DETACH DELETE n";
        executeUpdate(cypher, Map.of("nodeId", nodeId));
        return true;
    }

    /**
     * 为节点添加标签
     */
    public boolean addLabel(String nodeId, String label) {
        String cypher = "MATCH (n {nodeId: $nodeId}) SET n:$label";
        executeUpdate(cypher, Map.of("nodeId", nodeId, "label", label));
        return true;
    }

    // ==================== 关系操作 ====================

    /**
     * 创建关系
     */
    public boolean createRelation(String sourceNodeId, String targetNodeId, String relationType) {
        return createRelation(sourceNodeId, targetNodeId, relationType, Collections.emptyMap());
    }

    /**
     * 创建带属性的关系
     */
    public boolean createRelation(String sourceNodeId, String targetNodeId,
                                  String relationType, Map<String, Object> properties) {
        Map<String, Object> params = new HashMap<>(properties);
        params.put("createdAt", LocalDateTime.now());
        params.put("updatedAt", LocalDateTime.now());

        String cypher = String.format(
                "MATCH (a {nodeId: $sourceId}), (b {nodeId: $targetId}) " +
                        "CREATE (a)-[r:%s $props]->(b) RETURN r",
                relationType
        );
        List<Map<String, Object>> result = query(cypher, Map.of(
                "sourceId", sourceNodeId,
                "targetId", targetNodeId,
                "props", params
        ));
        return !result.isEmpty();
    }

    /**
     * 查找两个节点之间的关系
     */
    public List<Map<String, Object>> findRelations(String sourceNodeId, String targetNodeId) {
        String cypher = "MATCH (a {nodeId: $sourceId})-[r]->(b {nodeId: $targetId}) RETURN r";
        return query(cypher, Map.of("sourceId", sourceNodeId, "targetId", targetNodeId));
    }

    /**
     * 查找指定类型的出边
     */
    public List<Map<String, Object>> findOutgoingRelations(String nodeId, String relationType) {
        String cypher = String.format(
                "MATCH (a {nodeId: $nodeId})-[r:%s]->(b) RETURN b.nodeId as targetId, r, type(r) as relationType",
                relationType
        );
        return query(cypher, Map.of("nodeId", nodeId));
    }

    /**
     * 查找指定类型的入边
     */
    public List<Map<String, Object>> findIncomingRelations(String nodeId, String relationType) {
        String cypher = String.format(
                "MATCH (a)-[r:%s]->(b {nodeId: $nodeId}) RETURN a.nodeId as sourceId, r, type(r) as relationType",
                relationType
        );
        return query(cypher, Map.of("nodeId", nodeId));
    }

    /**
     * 删除关系
     */
    public boolean deleteRelation(String sourceNodeId, String targetNodeId, String relationType) {
        String cypher = String.format(
                "MATCH (a {nodeId: $sourceId})-[r:%s]->(b {nodeId: $targetId}) DELETE r",
                relationType
        );
        executeUpdate(cypher, Map.of("sourceId", sourceNodeId, "targetId", targetNodeId));
        return true;
    }

    // ==================== 路径查询 ====================

    /**
     * 查找最短路径
     */
    public List<Map<String, Object>> findShortestPath(String startNodeId, String endNodeId, int maxDepth) {
        String cypher = String.format(
                "MATCH (a {nodeId: $startId}), (b {nodeId: $endId}) " +
                        "MATCH p = shortestPath((a)-[*..%d]-(b)) " +
                        "RETURN [n in nodes(p) | n.nodeId] as nodeIds, " +
                        "[r in relationships(p) | type(r)] as relationTypes, " +
                        "length(p) as pathLength",
                maxDepth
        );
        return query(cypher, Map.of("startId", startNodeId, "endId", endNodeId));
    }

    /**
     * 查找所有路径
     */
    public List<Map<String, Object>> findAllPaths(String startNodeId, String endNodeId, int maxDepth) {
        String cypher = String.format(
                "MATCH (a {nodeId: $startId}), (b {nodeId: $endId}) " +
                        "MATCH p = (a)-[*..%d]-(b) " +
                        "RETURN [n in nodes(p) | n.nodeId] as nodeIds, " +
                        "[r in relationships(p) | type(r)] as relationTypes, " +
                        "length(p) as pathLength " +
                        "ORDER BY pathLength LIMIT 10",
                maxDepth
        );
        return query(cypher, Map.of("startId", startNodeId, "endId", endNodeId));
    }

    /**
     * 展开子图（从指定节点出发）
     */
    public List<Map<String, Object>> expandSubgraph(String nodeId, int depth) {
        String cypher = String.format(
                "MATCH (center {nodeId: $nodeId}) " +
                        "CALL apoc.path.subgraphAll(center, {maxLevel: %d}) " +
                        "YIELD nodes, relationships " +
                        "RETURN nodes, relationships",
                depth
        );
        return query(cypher, Map.of("nodeId", nodeId));
    }

    // ==================== 批量操作 ====================

    /**
     * 批量创建节点
     */
    public List<String> batchCreateNodes(String label, List<Map<String, Object>> propertiesList) {
        List<String> nodeIds = new ArrayList<>();
        executeInTransaction(tx -> {
            for (Map<String, Object> props : propertiesList) {
                String nodeId = UUID.randomUUID().toString();
                props.put("nodeId", nodeId);
                props.put("createdAt", LocalDateTime.now());
                props.put("updatedAt", LocalDateTime.now());

                String cypher = String.format("CREATE (n:%s $props)", label);
                tx.run(cypher, Map.of("props", props));
                nodeIds.add(nodeId);
            }
            return null;
        });
        return nodeIds;
    }

    /**
     * 批量创建关系
     */
    public void batchCreateRelations(List<RelationData> relations) {
        executeInTransaction(tx -> {
            for (RelationData rel : relations) {
                String cypher = String.format(
                        "MATCH (a {nodeId: $sourceId}), (b {nodeId: $targetId}) " +
                                "CREATE (a)-[r:%s]->(b)",
                        rel.relationType
                );
                tx.run(cypher, Map.of("sourceId", rel.sourceId, "targetId", rel.targetId));
            }
            return null;
        });
    }

    // ==================== 工具方法 ====================

    /**
     * 执行操作（自动管理 Session）
     */
    public <T> T execute(Function<Session, T> action) {
        try (Session session = driver.session()) {
            return action.apply(session);
        }
    }

    /**
     * 在事务中执行操作
     */
    public <T> T executeInTransaction(Function<Transaction, T> action) {
        try (Session session = driver.session()) {
            try (Transaction tx = session.beginTransaction()) {
                T result = action.apply(tx);
                tx.commit();
                return result;
            }
        }
    }

    /**
     * 转换 Neo4j Value 为 Java 对象
     */
    private Object convertValue(Value value) {
        if (value == null || value.isNull()) {
            return null;
        }

        try {
            // 尝试按类型判断
            if (value.hasType(org.neo4j.driver.types.TypeSystem.getDefault().NODE())) {
                return convertNode(value.asNode());
            } else if (value.hasType(org.neo4j.driver.types.TypeSystem.getDefault().RELATIONSHIP())) {
                return convertRelationship(value.asRelationship());
            } else if (value.hasType(org.neo4j.driver.types.TypeSystem.getDefault().PATH())) {
                return convertPath(value.asPath());
            } else if (value.hasType(org.neo4j.driver.types.TypeSystem.getDefault().LIST())) {
                return value.asList(this::convertValue);
            } else if (value.hasType(org.neo4j.driver.types.TypeSystem.getDefault().MAP())) {
                return value.asMap(this::convertValue);
            }
        } catch (Exception e) {
            // 忽略类型判断错误，尝试其他方式
        }

        // 尝试直接转换
        try {
            return value.asLocalDateTime();
        } catch (Exception ignored) {}
        try {
            return value.asLocalDate();
        } catch (Exception ignored) {}
        try {
            return value.asLocalTime();
        } catch (Exception ignored) {}

        return value.asObject();
    }

    /**
     * 转换 Node
     */
    private Map<String, Object> convertNode(Node node) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("nodeId", node.get("nodeId").asString(null));
        result.put("labels", node.labels());
        result.put("properties", node.asMap());
        return result;
    }

    /**
     * 转换 Relationship
     */
    private Map<String, Object> convertRelationship(Relationship rel) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("relationType", rel.type());
        result.put("sourceId", rel.startNodeElementId());
        result.put("targetId", rel.endNodeElementId());
        result.put("properties", rel.asMap());
        return result;
    }

    /**
     * 转换 Path
     */
    private Map<String, Object> convertPath(Path path) {
        Map<String, Object> result = new LinkedHashMap<>();
        List<String> nodeIds = new ArrayList<>();
        for (Node node : path.nodes()) {
            nodeIds.add(node.get("nodeId").asString(null));
        }
        result.put("nodeIds", nodeIds);
        result.put("length", path.length());
        return result;
    }

    /**
     * 关闭资源
     */
    public void shutdown() {
        asyncExecutor.shutdown();
        try {
            if (!asyncExecutor.awaitTermination(30, TimeUnit.SECONDS)) {
                asyncExecutor.shutdownNow();
            }
        } catch (InterruptedException e) {
            asyncExecutor.shutdownNow();
            Thread.currentThread().interrupt();
        }
    }

    /**
     * 关系数据
     */
    public record RelationData(String sourceId, String targetId, String relationType) {}
}
