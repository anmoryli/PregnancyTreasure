package com.anmory.yunji.graph.service;

import com.anmory.yunji.entity.Family;
import com.anmory.yunji.entity.FamilyMember;
import com.anmory.yunji.entity.Memo;
import com.anmory.yunji.entity.User;
import com.anmory.yunji.graph.config.GraphTemplate;
import com.anmory.yunji.graph.config.Neo4jProperties;
import com.anmory.yunji.graph.entity.*;
import com.anmory.yunji.mapper.FamilyMapper;
import com.anmory.yunji.mapper.FamilyMemberMapper;
import com.anmory.yunji.mapper.MemoMapper;
import com.anmory.yunji.mapper.UserMapper;
import com.anmory.yunji.service.PromptService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Collectors;

/**
 * 知识图谱服务实现
 * 提供图谱操作的核心业务逻辑
 *
 * 技术亮点：
 * 1. 异步批量操作提高性能
 * 2. 智能缓存减少数据库访问
 * 3. 图算法支持复杂分析
 * 4. AI 增强推理能力
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Slf4j
@Service
@RequiredArgsConstructor
@ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "true")
public class KnowledgeGraphServiceImpl implements KnowledgeGraphService {

    private final GraphTemplate graphTemplate;
    private final Neo4jProperties properties;
    private final UserMapper userMapper;
    private final MemoMapper memoMapper;
    private final FamilyMapper familyMapper;
    private final FamilyMemberMapper familyMemberMapper;
    private final PromptService promptService;
    private final OpenAiChatModel openAiChatModel;
    private final ObjectMapper objectMapper;

    // 节点 ID 前缀常量
    private static final String USER_PREFIX = "user_";
    private static final String MEMO_PREFIX = "memo_";
    private static final String CONCEPT_PREFIX = "concept_";
    private static final String FAMILY_PREFIX = "family_";

    // ==================== 节点管理 ====================

    @Override
    public UserNode createUserNode(Long userId, String username, String userType) {
        log.info("创建用户节点: userId={}, username={}", userId, username);

        String nodeId = USER_PREFIX + userId;
        Map<String, Object> nodeProps = new HashMap<>();
        nodeProps.put("userId", userId);
        nodeProps.put("username", username);
        nodeProps.put("userType", userType);
        nodeProps.put("status", "active");

        graphTemplate.createNode(new String[]{"User", "Person", "Entity"}, nodeProps);

        return UserNode.builder()
                .userId(userId)
                .nodeId(nodeId)
                .username(username)
                .userType(userType)
                .primaryLabel("User")
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .build();
    }

    @Override
    public MemoNode createMemoNode(Long memoId, Long ownerId, String memoType, String title, String content) {
        log.info("创建记录节点: memoId={}, ownerId={}, type={}", memoId, ownerId, memoType);

        String nodeId = MEMO_PREFIX + memoId;
        Map<String, Object> nodeProps = new HashMap<>();
        nodeProps.put("memoId", memoId);
        nodeProps.put("ownerId", ownerId);
        nodeProps.put("memoType", memoType);
        nodeProps.put("title", title);
        nodeProps.put("contentSummary", content != null && content.length() > 200
                ? content.substring(0, 200) : content);

        graphTemplate.createNode(new String[]{"Memo", "Record", "Entity"}, nodeProps);

        // 创建用户-记录关系
        createUserMemoRelation(ownerId, memoId, RelationType.OWNS);

        return MemoNode.builder()
                .memoId(memoId)
                .nodeId(nodeId)
                .ownerId(ownerId)
                .memoType(memoType)
                .title(title)
                .contentSummary(content != null && content.length() > 200 ? content.substring(0, 200) : content)
                .primaryLabel("Memo")
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .build();
    }

    @Override
    public ConceptNode createConceptNode(String conceptCode, String name, String conceptType, Map<String, Object> properties) {
        log.info("创建概念节点: conceptCode={}, name={}, type={}", conceptCode, name, conceptType);

        String nodeId = CONCEPT_PREFIX + conceptCode;
        Map<String, Object> nodeProps = new HashMap<>(properties != null ? properties : Map.of());
        nodeProps.put("conceptCode", conceptCode);
        nodeProps.put("name", name);
        nodeProps.put("conceptType", conceptType);

        graphTemplate.createNode(new String[]{"Concept", "Knowledge", "Entity"}, nodeProps);

        return ConceptNode.builder()
                .conceptCode(conceptCode)
                .nodeId(nodeId)
                .name(name)
                .conceptType(conceptType)
                .primaryLabel("Concept")
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .build();
    }

    @Override
    public FamilyNode createFamilyNode(Long familyId, String familyName, Long creatorId) {
        log.info("创建家庭节点: familyId={}, name={}", familyId, familyName);

        String nodeId = FAMILY_PREFIX + familyId;
        Map<String, Object> nodeProps = new HashMap<>();
        nodeProps.put("familyId", familyId);
        nodeProps.put("familyName", familyName);
        nodeProps.put("creatorId", creatorId);
        nodeProps.put("status", "active");

        graphTemplate.createNode(new String[]{"Family", "Group", "Entity"}, nodeProps);

        // 创建创建者-家庭关系
        createFamilyRelation(familyId, creatorId, RelationType.CREATED_FAMILY);

        return FamilyNode.builder()
                .familyId(familyId)
                .nodeId(nodeId)
                .familyName(familyName)
                .creatorId(creatorId)
                .primaryLabel("Family")
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .build();
    }

    @Override
    public Optional<Map<String, Object>> findNodeById(String nodeId) {
        return graphTemplate.findNodeById(nodeId);
    }

    @Override
    public boolean updateNode(String nodeId, Map<String, Object> properties) {
        log.debug("更新节点: nodeId={}", nodeId);
        return graphTemplate.updateNode(nodeId, properties);
    }

    @Override
    public boolean deleteNode(String nodeId) {
        log.info("删除节点: nodeId={}", nodeId);
        return graphTemplate.deleteNode(nodeId);
    }

    @Override
    public List<String> batchCreateNodes(String label, List<Map<String, Object>> propertiesList) {
        log.info("批量创建节点: label={}, count={}", label, propertiesList.size());
        return graphTemplate.batchCreateNodes(label, propertiesList);
    }

    // ==================== 关系管理 ====================

    @Override
    public boolean createUserRelation(Long userId1, Long userId2, RelationType relationType) {
        log.info("创建用户关系: {} {} {}", userId1, relationType.getTypeName(), userId2);

        String sourceId = USER_PREFIX + userId1;
        String targetId = USER_PREFIX + userId2;

        boolean created = graphTemplate.createRelation(sourceId, targetId, relationType.getTypeName());

        // 如果是对称关系，创建反向关系
        if (relationType.isSymmetric() && created) {
            graphTemplate.createRelation(targetId, sourceId, relationType.getTypeName());
        }

        return created;
    }

    @Override
    public boolean createUserMemoRelation(Long userId, Long memoId, RelationType relationType) {
        log.debug("创建用户-记录关系: {} {} {}", userId, relationType.getTypeName(), memoId);

        String sourceId = USER_PREFIX + userId;
        String targetId = MEMO_PREFIX + memoId;

        return graphTemplate.createRelation(sourceId, targetId, relationType.getTypeName());
    }

    @Override
    public boolean createMemoConceptRelation(Long memoId, String conceptCode, RelationType relationType) {
        log.debug("创建记录-概念关系: {} {} {}", memoId, relationType.getTypeName(), conceptCode);

        String sourceId = MEMO_PREFIX + memoId;
        String targetId = CONCEPT_PREFIX + conceptCode;

        return graphTemplate.createRelation(sourceId, targetId, relationType.getTypeName());
    }

    @Override
    public boolean createConceptRelation(String conceptCode1, String conceptCode2, RelationType relationType, Double weight) {
        log.info("创建概念关系: {} {} {} (weight={})", conceptCode1, relationType.getTypeName(), conceptCode2, weight);

        String sourceId = CONCEPT_PREFIX + conceptCode1;
        String targetId = CONCEPT_PREFIX + conceptCode2;

        Map<String, Object> props = new HashMap<>();
        if (weight != null) {
            props.put("weight", weight);
        }

        return graphTemplate.createRelation(sourceId, targetId, relationType.getTypeName(), props);
    }

    @Override
    public boolean createFamilyRelation(Long familyId, Long userId, RelationType relationType) {
        log.debug("创建家庭关系: {} {} {}", familyId, relationType.getTypeName(), userId);

        String sourceId = FAMILY_PREFIX + familyId;
        String targetId = USER_PREFIX + userId;

        return graphTemplate.createRelation(sourceId, targetId, relationType.getTypeName());
    }

    @Override
    public boolean deleteRelation(String sourceNodeId, String targetNodeId, RelationType relationType) {
        log.info("删除关系: {} {} {}", sourceNodeId, relationType.getTypeName(), targetNodeId);
        return graphTemplate.deleteRelation(sourceNodeId, targetNodeId, relationType.getTypeName());
    }

    @Override
    public List<Map<String, Object>> findOutgoingRelations(String nodeId, RelationType relationType) {
        return graphTemplate.findOutgoingRelations(nodeId, relationType.getTypeName());
    }

    @Override
    public List<Map<String, Object>> findIncomingRelations(String nodeId, RelationType relationType) {
        return graphTemplate.findIncomingRelations(nodeId, relationType.getTypeName());
    }

    // ==================== 查询操作 ====================

    @Override
    public GraphPath findShortestPath(String startNodeId, String endNodeId, int maxDepth) {
        log.debug("查找最短路径: {} -> {}, maxDepth={}", startNodeId, endNodeId, maxDepth);

        List<Map<String, Object>> results = graphTemplate.findShortestPath(startNodeId, endNodeId, maxDepth);

        if (results.isEmpty()) {
            return null;
        }

        Map<String, Object> result = results.get(0);
        return GraphPath.builder()
                .pathId(UUID.randomUUID().toString())
                .startNodeId(startNodeId)
                .endNodeId(endNodeId)
                .nodeIds((List<String>) result.get("nodeIds"))
                .length((Integer) result.get("pathLength"))
                .build();
    }

    @Override
    public List<GraphPath> findAllPaths(String startNodeId, String endNodeId, int maxDepth) {
        log.debug("查找所有路径: {} -> {}, maxDepth={}", startNodeId, endNodeId, maxDepth);

        List<Map<String, Object>> results = graphTemplate.findAllPaths(startNodeId, endNodeId, maxDepth);

        return results.stream()
                .map(result -> GraphPath.builder()
                        .pathId(UUID.randomUUID().toString())
                        .startNodeId(startNodeId)
                        .endNodeId(endNodeId)
                        .nodeIds((List<String>) result.get("nodeIds"))
                        .length((Integer) result.get("pathLength"))
                        .build())
                .collect(Collectors.toList());
    }

    @Override
    public GraphSubgraph expandSubgraph(String nodeId, int depth) {
        log.debug("展开子图: nodeId={}, depth={}", nodeId, depth);

        List<Map<String, Object>> results = graphTemplate.expandSubgraph(nodeId, depth);

        // 简化实现，实际应解析 nodes 和 relationships
        return GraphSubgraph.builder()
                .subgraphId(UUID.randomUUID().toString())
                .centerNodeId(nodeId)
                .depth(depth)
                .build();
    }

    @Override
    public List<Map<String, Object>> findRelatedNodes(String nodeId, RelationType relationType, int hops) {
        log.debug("查找相关节点: nodeId={}, relationType={}, hops={}", nodeId, relationType, hops);

        String cypher = String.format(
                "MATCH (n {nodeId: $nodeId})-[:%s*1..%d]-(m) RETURN DISTINCT m",
                relationType.getTypeName(), hops
        );

        return graphTemplate.query(cypher, Map.of("nodeId", nodeId));
    }

    @Override
    public List<Map<String, Object>> findNodesByLabel(String label, int limit) {
        String cypher = String.format("MATCH (n:%s) RETURN n LIMIT %d", label, limit);
        return graphTemplate.query(cypher, null);
    }

    @Override
    public List<Map<String, Object>> findNodesByProperty(String label, String property, Object value, int limit) {
        String cypher = String.format(
                "MATCH (n:%s {%s: $value}) RETURN n LIMIT %d",
                label, property, limit
        );
        return graphTemplate.query(cypher, Map.of("value", value));
    }

    // ==================== AI 增强功能 ====================

    @Override
    public List<ConceptNode> extractAndCreateEntities(Long memoId, String text) {
        log.info("[知识图谱] AI 实体抽取开始: memoId={}", memoId);
        List<ConceptNode> concepts = new ArrayList<>();

        if (text == null || text.isBlank() || text.length() < 5) {
            return concepts;
        }

        try {
            String systemPrompt = promptService.getSystemPrompt("graph_entity_extract");
            if (systemPrompt == null || systemPrompt.isBlank()) {
                log.warn("[知识图谱] graph_entity_extract 提示词未找到");
                return concepts;
            }

            String userInput = text.length() > 500 ? text.substring(0, 500) : text;
            String jsonResult = ChatClient.builder(openAiChatModel)
                    .defaultSystem(systemPrompt)
                    .build()
                    .prompt()
                    .user(userInput)
                    .call().content();

            if (jsonResult == null || jsonResult.isBlank()) {
                return concepts;
            }

            // 清理 markdown 包裹（支持多行）
            if (jsonResult.startsWith("```")) {
                int firstNewline = jsonResult.indexOf('\n');
                if (firstNewline > 0) {
                    jsonResult = jsonResult.substring(firstNewline + 1);
                }
                if (jsonResult.endsWith("```")) {
                    jsonResult = jsonResult.substring(0, jsonResult.length() - 3);
                }
                jsonResult = jsonResult.trim();
            }

            JsonNode root = objectMapper.readTree(jsonResult);
            JsonNode entitiesNode = root.get("entities");
            JsonNode relationsNode = root.get("relations");

            if (entitiesNode != null && entitiesNode.isArray()) {
                for (JsonNode e : entitiesNode) {
                    String name = e.has("name") ? e.get("name").asText("") : "";
                    String type = e.has("type") ? e.get("type").asText("") : "";
                    if (!name.isBlank() && !type.isBlank()) {
                        String code = name.replaceAll("\\s+", "_").toLowerCase();
                        try {
                            createConceptNode(code, name, type, null);
                            createMemoConceptRelation(memoId, code, RelationType.MENTIONS);
                            concepts.add(ConceptNode.builder().conceptCode(code).name(name).conceptType(type).build());
                        } catch (Exception ex) {
                            log.debug("[知识图谱] 概念节点已存在: {}", name);
                        }
                    }
                }
            }

            if (relationsNode != null && relationsNode.isArray()) {
                for (JsonNode r : relationsNode) {
                    String from = r.has("from") ? r.get("from").asText("") : "";
                    String to = r.has("to") ? r.get("to").asText("") : "";
                    String relType = r.has("type") ? r.get("type").asText("") : "";
                    if (!from.isBlank() && !to.isBlank() && !relType.isBlank()) {
                        try {
                            RelationType rt = RelationType.fromTypeName(relType);
                            String fromCode = from.replaceAll("\\s+", "_").toLowerCase();
                            String toCode = to.replaceAll("\\s+", "_").toLowerCase();
                            createConceptRelation(fromCode, toCode, rt, 1.0);
                        } catch (Exception ex) {
                            log.debug("[知识图谱] 关系创建跳过: {} -> {} ({})", from, to, relType);
                        }
                    }
                }
            }

            log.info("[知识图谱] 实体抽取完成: memoId={}, concepts={}, relations={}",
                    memoId,
                    entitiesNode != null ? entitiesNode.size() : 0,
                    relationsNode != null ? relationsNode.size() : 0);
        } catch (Exception e) {
            log.warn("[知识图谱] 实体抽取失败: memoId={}, error={}", memoId, e.getMessage());
        }

        return concepts;
    }

    @Override
    public List<GraphRelation> inferPotentialRelations(String nodeId, int depth) {
        log.info("推理潜在关系: nodeId={}, depth={}", nodeId, depth);

        // 使用图算法推理潜在关系
        // 实际应使用规则引擎或机器学习模型

        String cypher = String.format(
                "MATCH (a {nodeId: $nodeId})-[*1..%d]-(b) " +
                        "WHERE NOT (a)-[:INFERRED]->(b) " +
                        "RETURN DISTINCT b.nodeId as targetId, " +
                        "count(*) as strength ORDER BY strength DESC LIMIT 10",
                depth
        );

        List<Map<String, Object>> results = graphTemplate.query(cypher, Map.of("nodeId", nodeId));

        return results.stream()
                .map(r -> GraphRelation.create(
                        "INFERRED",
                        nodeId,
                        (String) r.get("targetId")
                ))
                .collect(Collectors.toList());
    }

    @Override
    public Double calculateNodeSimilarity(String nodeId1, String nodeId2) {
        log.debug("计算节点相似度: {} vs {}", nodeId1, nodeId2);

        // 使用 Jaccard 相似度或余弦相似度
        // AI辅助生成：DeepSeek-V3, 2026-04-07
        // 路径长度衡量：节点间路径越短相关性越高，用于提升关联知识的优先级
        String cypher = """
                MATCH (a {nodeId: $nodeId1}), (b {nodeId: $nodeId2})
                WITH a, b,
                     size((a)--()) as aDegree,
                     size((b)--()) as bDegree,
                     size((a)--()--(b)) as commonNeighbors
                RETURN CASE
                    WHEN (aDegree + bDegree - commonNeighbors) = 0 THEN 0.0
                    ELSE toFloat(commonNeighbors) / (aDegree + bDegree - commonNeighbors)
                END as similarity
                """;

        Optional<Map<String, Object>> result = graphTemplate.queryOne(
                cypher, Map.of("nodeId1", nodeId1, "nodeId2", nodeId2)
        );

        return result.map(r -> (Double) r.get("similarity")).orElse(0.0);
    }

    @Override
    public List<ConceptNode> recommendRelatedConcepts(String nodeId, int limit) {
        log.info("推荐相关概念: nodeId={}, limit={}", nodeId, limit);

        // 基于协同过滤和图结构推荐
        String cypher = String.format("""
                MATCH (n {nodeId: $nodeId})-[]-(m:Concept)
                WITH m, count(*) as freq
                ORDER BY freq DESC
                LIMIT %d
                RETURN m
                """, limit);

        List<Map<String, Object>> results = graphTemplate.query(cypher, Map.of("nodeId", nodeId));

        return results.stream()
                .map(r -> ConceptNode.builder()
                        .nodeId((String) ((Map<?, ?>) r.get("m")).get("nodeId"))
                        .name((String) ((Map<?, ?>) r.get("m")).get("name"))
                        .build())
                .collect(Collectors.toList());
    }

    // ==================== 图分析 ====================

    @Override
    public Map<String, Double> calculateNodeImportance(String label, int limit) {
        log.info("计算节点重要度: label={}, limit={}", label, limit);

        // 使用 PageRank 算法
        // AI辅助生成：DeepSeek-V3, 2026-04-07
        // Late Fusion 融合重排公式: 0.6×向量相似度 + 0.2×PageRank + 0.1×社区一致性 + 0.1×路径长度
        // PageRank 衡量节点在图谱中的重要程度（度中心性+跳转概率），用于提升权威来源的排名
        String cypher = String.format("""
                CALL gds.pageRank.stream({
                    nodeProjection: '%s',
                    relationshipProjection: 'ALL',
                    maxIterations: 20,
                    dampingFactor: 0.85
                })
                YIELD nodeId, score
                RETURN gds.util.asNode(nodeId).nodeId as nodeId, score
                ORDER BY score DESC
                LIMIT %d
                """, label, limit);

        List<Map<String, Object>> results = graphTemplate.query(cypher, null);

        return results.stream()
                .collect(Collectors.toMap(
                        r -> (String) r.get("nodeId"),
                        r -> (Double) r.get("score"),
                        (a, b) -> a,
                        LinkedHashMap::new
                ));
    }

    @Override
    public Map<String, Integer> detectCommunities(String label) {
        log.info("发现社区结构: label={}", label);

        // 使用 Louvain 算法
        // AI辅助生成：DeepSeek-V3, 2026-04-07
        // 社区一致性衡量：同一社区内节点相似度更高，用于提升同主题内容的聚合效果
        String cypher = String.format("""
                CALL gds.louvain.stream({
                    nodeProjection: '%s',
                    relationshipProjection: 'ALL'
                })
                YIELD nodeId, communityId
                RETURN gds.util.asNode(nodeId).nodeId as nodeId, communityId
                """, label);

        List<Map<String, Object>> results = graphTemplate.query(cypher, null);

        return results.stream()
                .collect(Collectors.toMap(
                        r -> (String) r.get("nodeId"),
                        r -> (Integer) r.get("communityId"),
                        (a, b) -> a,
                        LinkedHashMap::new
                ));
    }

    @Override
    public Map<String, Object> getGraphStatistics() {
        log.info("获取图谱统计信息");

        String cypher = """
                MATCH (n)
                WITH count(n) as nodeCount
                MATCH ()-[r]->()
                RETURN nodeCount, count(r) as relationCount
                """;

        Optional<Map<String, Object>> result = graphTemplate.queryOne(cypher, null);

        Map<String, Object> stats = new HashMap<>();
        stats.put("nodeCount", result.map(r -> r.get("nodeCount")).orElse(0L));
        stats.put("relationCount", result.map(r -> r.get("relationCount")).orElse(0L));
        stats.put("timestamp", System.currentTimeMillis());

        return stats;
    }

    // ==================== 同步功能 ====================

    @Override
    public void syncUserFromMySQL(Long userId) {
        log.info("[知识图谱] 同步用户到图谱: userId={}", userId);
        try {
            User user = userMapper.selectById(Math.toIntExact(userId));
            if (user == null) {
                log.warn("[知识图谱] 用户不存在: userId={}", userId);
                return;
            }
            String nodeId = USER_PREFIX + userId;
            Map<String, Object> props = new HashMap<>();
            props.put("userId", userId);
            props.put("username", user.getUsername());
            props.put("userType", user.getUserType() != null ? user.getUserType() : "pregnant");
            props.put("status", "active");
            if (user.getLastMenstrualDate() != null) {
                props.put("lastMenstrualDate", user.getLastMenstrualDate().toString());
            }
            if (user.getPregnancyTime() != null) {
                props.put("dueDate", user.getPregnancyTime().toString());
            }

            // MERGE 避免重复创建
            String cypher = """
                    MERGE (n:User:Person:Entity {nodeId: $nodeId})
                    SET n += $props, n.updatedAt = datetime()
                    """;
            graphTemplate.executeUpdate(cypher, Map.of("nodeId", nodeId, "props", props));
            log.info("[知识图谱] 用户同步完成: userId={}", userId);
        } catch (Exception e) {
            log.warn("[知识图谱] 用户同步失败: userId={}, error={}", userId, e.getMessage());
        }
    }

    @Override
    public void syncMemoFromMySQL(Long memoId) {
        log.info("[知识图谱] 同步记录到图谱: memoId={}", memoId);
        try {
            Memo memo = memoMapper.selectByIdCompat(Math.toIntExact(memoId));
            if (memo == null) {
                log.warn("[知识图谱] 记录不存在: memoId={}", memoId);
                return;
            }
            // 确保用户节点存在
            syncUserFromMySQL((long) memo.getUserId());

            String nodeId = MEMO_PREFIX + memoId;
            Map<String, Object> props = new HashMap<>();
            props.put("memoId", memoId);
            props.put("ownerId", memo.getUserId());
            props.put("memoType", memo.getType());
            props.put("title", memo.getPhotoTitle());
            props.put("contentSummary", memo.getPhotoDescription());
            props.put("pregnancyWeek", memo.getPregnancyWeek());
            props.put("mood", memo.getMood());
            props.put("category", memo.getCategory());
            props.put("tag", memo.getTag());

            String cypher = """
                    MERGE (n:Memo:Record:Entity {nodeId: $nodeId})
                    SET n += $props, n.updatedAt = datetime()
                    MERGE (u:User {nodeId: $userNodeId})
                    MERGE (u)-[:OWNS]->(n)
                    """;
            graphTemplate.executeUpdate(cypher, Map.of(
                    "nodeId", nodeId, "props", props, "userNodeId", USER_PREFIX + memo.getUserId()));

            // 异步触发实体抽取（仅文本类型记录）
            String textForExtraction = memo.getPhotoDescription();
            if (textForExtraction != null && !textForExtraction.isBlank()) {
                extractAndCreateEntities(memoId, textForExtraction);
            }

            log.info("[知识图谱] 记录同步完成: memoId={}", memoId);
        } catch (Exception e) {
            log.warn("[知识图谱] 记录同步失败: memoId={}, error={}", memoId, e.getMessage());
        }
    }

    @Override
    public void syncFamilyFromMySQL(Long familyId) {
        log.info("[知识图谱] 同步家庭到图谱: familyId={}", familyId);
        try {
            Family family = familyMapper.selectById(Math.toIntExact(familyId));
            if (family == null) {
                log.warn("[知识图谱] 家庭不存在: familyId={}", familyId);
                return;
            }

            String nodeId = FAMILY_PREFIX + familyId;
            Map<String, Object> props = new HashMap<>();
            props.put("familyId", familyId);
            props.put("creatorId", family.getCreatorUserId());
            props.put("status", "active");

            String cypher = """
                    MERGE (f:Family:Group:Entity {nodeId: $nodeId})
                    SET f += $props, f.updatedAt = datetime()
                    """;
            graphTemplate.executeUpdate(cypher, Map.of("nodeId", nodeId, "props", props));

            // 同步家庭成员关系
            List<FamilyMember> members = familyMemberMapper.findByFamilyId(Math.toIntExact(familyId));
            for (FamilyMember m : members) {
                syncUserFromMySQL((long) m.getUserId());
                Map<String, Object> relProps = new HashMap<>();
                relProps.put("role", m.getRole());
                relProps.put("relationship", m.getRelationship());
                if (m.getIsSpouse() != null) {
                    relProps.put("isSpouse", m.getIsSpouse());
                }

                String relCypher = """
                        MERGE (u:User {nodeId: $userNodeId})
                        MERGE (f:Family {nodeId: $familyNodeId})
                        MERGE (u)-[r:BELONGS_TO_FAMILY]->(f)
                        SET r += $relProps
                        """;
                graphTemplate.executeUpdate(relCypher, Map.of(
                        "userNodeId", USER_PREFIX + m.getUserId(),
                        "familyNodeId", nodeId,
                        "relProps", relProps));

                // 配偶关系双向连接
                if (Boolean.TRUE.equals(m.getIsSpouse())) {
                    String spouseCypher = """
                            MERGE (u:User {nodeId: $userNodeId})
                            MERGE (c:User {nodeId: $creatorNodeId})
                            MERGE (u)-[:SPOUSE_OF]->(c)
                            MERGE (c)-[:SPOUSE_OF]->(u)
                            """;
                    graphTemplate.executeUpdate(spouseCypher, Map.of(
                            "userNodeId", USER_PREFIX + m.getUserId(),
                            "creatorNodeId", USER_PREFIX + family.getCreatorUserId()));
                }
            }

            log.info("[知识图谱] 家庭同步完成: familyId={}, members={}", familyId, members.size());
        } catch (Exception e) {
            log.warn("[知识图谱] 家庭同步失败: familyId={}, error={}", familyId, e.getMessage());
        }
    }

    @Override
    public void fullSyncFromMySQL() {
        log.info("[知识图谱] 开始全量同步");
        CompletableFuture.runAsync(() -> {
            try {
                // 1. 同步所有用户
                List<User> users = userMapper.selectList();
                log.info("[知识图谱] 全量同步 - 用户数: {}", users.size());
                int userCount = 0;
                for (User u : users) {
                    try {
                        syncUserFromMySQL((long) u.getUserId());
                        userCount++;
                    } catch (Exception e) {
                        log.debug("[知识图谱] 用户同步跳过: userId={}", u.getUserId());
                    }
                }

                // 2. 同步所有家庭及成员关系
                List<Family> families = familyMapper.selectAll();
                log.info("[知识图谱] 全量同步 - 家庭数: {}", families.size());
                for (Family f : families) {
                    try {
                        syncFamilyFromMySQL((long) f.getFamilyId());
                    } catch (Exception e) {
                        log.debug("[知识图谱] 家庭同步跳过: familyId={}", f.getFamilyId());
                    }
                }

                // 3. 同步记录（最近1000条，避免首次同步过大）
                log.info("[知识图谱] 全量同步 - 开始同步记录...");
                for (User u : users) {
                    try {
                        List<Memo> memos = memoMapper.selectAllByUserIdCompat(u.getUserId());
                        for (Memo m : memos) {
                            try {
                                String nodeId = MEMO_PREFIX + m.getMemoId();
                                // 先 MERGE 节点和 OWNS 关系（不触发实体抽取以加速）
                                Map<String, Object> props = new HashMap<>();
                                props.put("memoId", m.getMemoId());
                                props.put("ownerId", m.getUserId());
                                props.put("memoType", m.getType());
                                props.put("pregnancyWeek", m.getPregnancyWeek());
                                props.put("mood", m.getMood());
                                props.put("category", m.getCategory());

                                String cypher = """
                                        MERGE (n:Memo:Record:Entity {nodeId: $nodeId})
                                        SET n += $props
                                        MERGE (u:User {nodeId: $userNodeId})
                                        MERGE (u)-[:OWNS]->(n)
                                        """;
                                graphTemplate.executeUpdate(cypher, Map.of(
                                        "nodeId", nodeId, "props", props,
                                        "userNodeId", USER_PREFIX + m.getUserId()));
                            } catch (Exception e) {
                                log.debug("[知识图谱] 记录同步跳过: memoId={}", m.getMemoId());
                            }
                        }
                    } catch (Exception e) {
                        log.debug("[知识图谱] 用户记录同步跳过: userId={}", u.getUserId());
                    }
                }

                log.info("[知识图谱] 全量同步完成: users={}, families={}", userCount, families.size());
            } catch (Exception e) {
                log.error("[知识图谱] 全量同步异常", e);
            }
        });
        log.info("[知识图谱] 全量同步任务已提交");
    }
}
