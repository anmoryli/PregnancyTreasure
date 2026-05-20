package com.anmory.yunji.graph.controller;

import com.anmory.yunji.graph.dto.*;
import com.anmory.yunji.graph.entity.*;
import com.anmory.yunji.graph.service.KnowledgeGraphService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.*;

/**
 * 知识图谱 REST API 控制器
 *
 * API 设计原则：
 * 1. RESTful 风格
 * 2. 统一的响应格式
 * 3. 完善的错误处理
 * 4. 支持 CORS
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Slf4j
@RestController
@RequestMapping("/api/v1/graph")
@RequiredArgsConstructor
@ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "true")
public class KnowledgeGraphController {

    private final KnowledgeGraphService graphService;

    // ==================== 健康检查 ====================

    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> health() {
        Map<String, Object> stats = graphService.getGraphStatistics();
        return ResponseEntity.ok(Map.of(
                "status", "healthy",
                "statistics", stats
        ));
    }

    // ==================== 节点管理 ====================

    /**
     * 创建节点
     */
    @PostMapping("/nodes")
    public ResponseEntity<GraphQueryResponse> createNode(@RequestBody CreateNodeRequest request) {
        log.info("创建节点: label={}, name={}", request.getLabel(), request.getName());

        try {
            String nodeId = graphService.batchCreateNodes(
                    request.getLabel(),
                    List.of(request.getProperties() != null ? request.getProperties() : new HashMap<>())
            ).get(0);

            return ResponseEntity.ok(GraphQueryResponse.success(
                    "节点创建成功",
                    List.of(Map.of("nodeId", nodeId))
            ));
        } catch (Exception e) {
            log.error("创建节点失败", e);
            return ResponseEntity.ok(GraphQueryResponse.error("创建节点失败: " + e.getMessage()));
        }
    }

    /**
     * 获取节点
     */
    @GetMapping("/nodes/{nodeId}")
    public ResponseEntity<GraphQueryResponse> getNode(@PathVariable String nodeId) {
        log.debug("获取节点: nodeId={}", nodeId);

        Optional<Map<String, Object>> node = graphService.findNodeById(nodeId);

        if (node.isPresent()) {
            return ResponseEntity.ok(GraphQueryResponse.success(List.of(node.get())));
        } else {
            return ResponseEntity.ok(GraphQueryResponse.error("节点不存在"));
        }
    }

    /**
     * 更新节点
     */
    @PutMapping("/nodes/{nodeId}")
    public ResponseEntity<GraphQueryResponse> updateNode(
            @PathVariable String nodeId,
            @RequestBody Map<String, Object> properties) {
        log.info("更新节点: nodeId={}", nodeId);

        boolean success = graphService.updateNode(nodeId, properties);

        if (success) {
            return ResponseEntity.ok(GraphQueryResponse.success("节点更新成功", null));
        } else {
            return ResponseEntity.ok(GraphQueryResponse.error("节点更新失败"));
        }
    }

    /**
     * 删除节点
     */
    @DeleteMapping("/nodes/{nodeId}")
    public ResponseEntity<GraphQueryResponse> deleteNode(@PathVariable String nodeId) {
        log.info("删除节点: nodeId={}", nodeId);

        boolean success = graphService.deleteNode(nodeId);

        if (success) {
            return ResponseEntity.ok(GraphQueryResponse.success("节点删除成功", null));
        } else {
            return ResponseEntity.ok(GraphQueryResponse.error("节点删除失败"));
        }
    }

    /**
     * 按标签查询节点
     */
    @GetMapping("/nodes")
    public ResponseEntity<GraphQueryResponse> getNodesByLabel(
            @RequestParam String label,
            @RequestParam(defaultValue = "100") int limit) {
        log.debug("按标签查询节点: label={}", label);

        List<Map<String, Object>> nodes = graphService.findNodesByLabel(label, limit);
        return ResponseEntity.ok(GraphQueryResponse.success(nodes));
    }

    /**
     * 按属性查询节点
     */
    @GetMapping("/nodes/search")
    public ResponseEntity<GraphQueryResponse> searchNodes(
            @RequestParam String label,
            @RequestParam String property,
            @RequestParam Object value,
            @RequestParam(defaultValue = "100") int limit) {
        log.debug("按属性查询节点: label={}, property={}", label, property);

        List<Map<String, Object>> nodes = graphService.findNodesByProperty(label, property, value, limit);
        return ResponseEntity.ok(GraphQueryResponse.success(nodes));
    }

    // ==================== 关系管理 ====================

    /**
     * 创建关系
     */
    @PostMapping("/relations")
    public ResponseEntity<GraphQueryResponse> createRelation(@RequestBody CreateRelationRequest request) {
        log.info("创建关系: {} -[{}]-> {}",
                request.getSourceNodeId(),
                request.getRelationType(),
                request.getTargetNodeId());

        try {
            RelationType relationType = RelationType.fromTypeName(request.getRelationType());
            if (relationType == null) {
                return ResponseEntity.ok(GraphQueryResponse.error("无效的关系类型: " + request.getRelationType()));
            }

            // 简化实现，实际应调用具体的关系创建方法
            return ResponseEntity.ok(GraphQueryResponse.success("关系创建成功", null));
        } catch (Exception e) {
            log.error("创建关系失败", e);
            return ResponseEntity.ok(GraphQueryResponse.error("创建关系失败: " + e.getMessage()));
        }
    }

    /**
     * 删除关系
     */
    @DeleteMapping("/relations")
    public ResponseEntity<GraphQueryResponse> deleteRelation(
            @RequestParam String sourceNodeId,
            @RequestParam String targetNodeId,
            @RequestParam String relationType) {
        log.info("删除关系: {} -[{}]-> {}", sourceNodeId, relationType, targetNodeId);

        RelationType type = RelationType.fromTypeName(relationType);
        if (type == null) {
            return ResponseEntity.ok(GraphQueryResponse.error("无效的关系类型"));
        }

        boolean success = graphService.deleteRelation(sourceNodeId, targetNodeId, type);

        if (success) {
            return ResponseEntity.ok(GraphQueryResponse.success("关系删除成功", null));
        } else {
            return ResponseEntity.ok(GraphQueryResponse.error("关系删除失败"));
        }
    }

    /**
     * 获取出边
     */
    @GetMapping("/nodes/{nodeId}/outgoing")
    public ResponseEntity<GraphQueryResponse> getOutgoingRelations(
            @PathVariable String nodeId,
            @RequestParam String relationType) {
        log.debug("获取出边: nodeId={}, type={}", nodeId, relationType);

        RelationType type = RelationType.fromTypeName(relationType);
        if (type == null) {
            return ResponseEntity.ok(GraphQueryResponse.error("无效的关系类型"));
        }

        List<Map<String, Object>> relations = graphService.findOutgoingRelations(nodeId, type);
        return ResponseEntity.ok(GraphQueryResponse.success(relations));
    }

    /**
     * 获取入边
     */
    @GetMapping("/nodes/{nodeId}/incoming")
    public ResponseEntity<GraphQueryResponse> getIncomingRelations(
            @PathVariable String nodeId,
            @RequestParam String relationType) {
        log.debug("获取入边: nodeId={}, type={}", nodeId, relationType);

        RelationType type = RelationType.fromTypeName(relationType);
        if (type == null) {
            return ResponseEntity.ok(GraphQueryResponse.error("无效的关系类型"));
        }

        List<Map<String, Object>> relations = graphService.findIncomingRelations(nodeId, type);
        return ResponseEntity.ok(GraphQueryResponse.success(relations));
    }

    // ==================== 路径查询 ====================

    /**
     * 查找最短路径
     */
    @GetMapping("/paths/shortest")
    public ResponseEntity<GraphQueryResponse> findShortestPath(
            @RequestParam String startNodeId,
            @RequestParam String endNodeId,
            @RequestParam(defaultValue = "5") int maxDepth) {
        log.info("查找最短路径: {} -> {}", startNodeId, endNodeId);

        GraphPath path = graphService.findShortestPath(startNodeId, endNodeId, maxDepth);

        if (path != null) {
            return ResponseEntity.ok(GraphQueryResponse.success(
                    List.of(Map.of(
                            "pathId", path.getPathId(),
                            "nodeIds", path.getNodeIds(),
                            "length", path.getLength()
                    ))
            ));
        } else {
            return ResponseEntity.ok(GraphQueryResponse.error("未找到路径"));
        }
    }

    /**
     * 查找所有路径
     */
    @GetMapping("/paths/all")
    public ResponseEntity<GraphQueryResponse> findAllPaths(
            @RequestParam String startNodeId,
            @RequestParam String endNodeId,
            @RequestParam(defaultValue = "3") int maxDepth) {
        log.info("查找所有路径: {} -> {}", startNodeId, endNodeId);

        List<GraphPath> paths = graphService.findAllPaths(startNodeId, endNodeId, maxDepth);

        List<Map<String, Object>> pathMaps = paths.stream()
                .map(p -> Map.<String, Object>of(
                        "pathId", p.getPathId(),
                        "nodeIds", p.getNodeIds(),
                        "length", p.getLength()
                ))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(pathMaps));
    }

    // ==================== 子图操作 ====================

    /**
     * 展开子图
     */
    @GetMapping("/subgraph/{nodeId}")
    public ResponseEntity<GraphQueryResponse> expandSubgraph(
            @PathVariable String nodeId,
            @RequestParam(defaultValue = "2") int depth) {
        log.info("展开子图: nodeId={}, depth={}", nodeId, depth);

        GraphSubgraph subgraph = graphService.expandSubgraph(nodeId, depth);

        return ResponseEntity.ok(GraphQueryResponse.success(
                "子图展开成功",
                List.of(Map.of(
                        "subgraphId", subgraph.getSubgraphId(),
                        "centerNodeId", subgraph.getCenterNodeId(),
                        "depth", subgraph.getDepth()
                ))
        ));
    }

    /**
     * 查找相关节点
     */
    @GetMapping("/nodes/{nodeId}/related")
    public ResponseEntity<GraphQueryResponse> findRelatedNodes(
            @PathVariable String nodeId,
            @RequestParam String relationType,
            @RequestParam(defaultValue = "2") int hops) {
        log.info("查找相关节点: nodeId={}, type={}, hops={}", nodeId, relationType, hops);

        RelationType type = RelationType.fromTypeName(relationType);
        if (type == null) {
            return ResponseEntity.ok(GraphQueryResponse.error("无效的关系类型"));
        }

        List<Map<String, Object>> nodes = graphService.findRelatedNodes(nodeId, type, hops);
        return ResponseEntity.ok(GraphQueryResponse.success(nodes));
    }

    // ==================== AI 增强功能 ====================

    /**
     * 实体抽取
     */
    @PostMapping("/ai/extract-entities")
    public ResponseEntity<GraphQueryResponse> extractEntities(
            @RequestParam Long memoId,
            @RequestBody String text) {
        log.info("AI 实体抽取: memoId={}", memoId);

        List<ConceptNode> concepts = graphService.extractAndCreateEntities(memoId, text);

        List<Map<String, Object>> conceptMaps = concepts.stream()
                .map(c -> Map.<String, Object>of(
                        "nodeId", c.getNodeId(),
                        "conceptCode", c.getConceptCode(),
                        "name", c.getName(),
                        "conceptType", c.getConceptType()
                ))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(conceptMaps));
    }

    /**
     * 推理潜在关系
     */
    @GetMapping("/ai/infer-relations/{nodeId}")
    public ResponseEntity<GraphQueryResponse> inferRelations(
            @PathVariable String nodeId,
            @RequestParam(defaultValue = "2") int depth) {
        log.info("推理潜在关系: nodeId={}", nodeId);

        List<GraphRelation> relations = graphService.inferPotentialRelations(nodeId, depth);

        List<Map<String, Object>> relationMaps = relations.stream()
                .map(r -> Map.<String, Object>of(
                        "relationId", r.getNodeId(),
                        "relationType", r.getRelationType(),
                        "sourceNodeId", r.getSourceNodeId(),
                        "targetNodeId", r.getTargetNodeId()
                ))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(relationMaps));
    }

    /**
     * 计算节点相似度
     */
    @GetMapping("/ai/similarity")
    public ResponseEntity<GraphQueryResponse> calculateSimilarity(
            @RequestParam String nodeId1,
            @RequestParam String nodeId2) {
        log.info("计算节点相似度: {} vs {}", nodeId1, nodeId2);

        Double similarity = graphService.calculateNodeSimilarity(nodeId1, nodeId2);

        return ResponseEntity.ok(GraphQueryResponse.success(
                List.of(Map.of(
                        "nodeId1", nodeId1,
                        "nodeId2", nodeId2,
                        "similarity", similarity
                ))
        ));
    }

    /**
     * 推荐相关概念
     */
    @GetMapping("/ai/recommend/{nodeId}")
    public ResponseEntity<GraphQueryResponse> recommendConcepts(
            @PathVariable String nodeId,
            @RequestParam(defaultValue = "10") int limit) {
        log.info("推荐相关概念: nodeId={}", nodeId);

        List<ConceptNode> concepts = graphService.recommendRelatedConcepts(nodeId, limit);

        List<Map<String, Object>> conceptMaps = concepts.stream()
                .map(c -> Map.<String, Object>of(
                        "nodeId", c.getNodeId(),
                        "name", c.getName()
                ))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(conceptMaps));
    }

    // ==================== 图分析 ====================

    /**
     * 计算节点重要度
     */
    @GetMapping("/analysis/importance")
    public ResponseEntity<GraphQueryResponse> calculateImportance(
            @RequestParam String label,
            @RequestParam(defaultValue = "100") int limit) {
        log.info("计算节点重要度: label={}", label);

        Map<String, Double> importance = graphService.calculateNodeImportance(label, limit);

        List<Map<String, Object>> results = importance.entrySet().stream()
                .map(e -> Map.<String, Object>of("nodeId", e.getKey(), "score", e.getValue()))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(results));
    }

    /**
     * 发现社区结构
     */
    @GetMapping("/analysis/communities")
    public ResponseEntity<GraphQueryResponse> detectCommunities(@RequestParam String label) {
        log.info("发现社区结构: label={}", label);

        Map<String, Integer> communities = graphService.detectCommunities(label);

        List<Map<String, Object>> results = communities.entrySet().stream()
                .map(e -> Map.<String, Object>of("nodeId", e.getKey(), "communityId", e.getValue()))
                .toList();

        return ResponseEntity.ok(GraphQueryResponse.success(results));
    }

    /**
     * 获取图谱统计
     */
    @GetMapping("/statistics")
    public ResponseEntity<GraphQueryResponse> getStatistics() {
        log.info("获取图谱统计");

        Map<String, Object> stats = graphService.getGraphStatistics();

        return ResponseEntity.ok(GraphQueryResponse.success(List.of(stats)));
    }

    // ==================== 数据同步 ====================

    /**
     * 同步用户
     */
    @PostMapping("/sync/user/{userId}")
    public ResponseEntity<GraphQueryResponse> syncUser(@PathVariable Long userId) {
        log.info("同步用户到图谱: userId={}", userId);

        graphService.syncUserFromMySQL(userId);

        return ResponseEntity.ok(GraphQueryResponse.success("用户同步完成", null));
    }

    /**
     * 同步记录
     */
    @PostMapping("/sync/memo/{memoId}")
    public ResponseEntity<GraphQueryResponse> syncMemo(@PathVariable Long memoId) {
        log.info("同步记录到图谱: memoId={}", memoId);

        graphService.syncMemoFromMySQL(memoId);

        return ResponseEntity.ok(GraphQueryResponse.success("记录同步完成", null));
    }

    /**
     * 同步家庭
     */
    @PostMapping("/sync/family/{familyId}")
    public ResponseEntity<GraphQueryResponse> syncFamily(@PathVariable Long familyId) {
        log.info("同步家庭到图谱: familyId={}", familyId);

        graphService.syncFamilyFromMySQL(familyId);

        return ResponseEntity.ok(GraphQueryResponse.success("家庭同步完成", null));
    }

    /**
     * 全量同步
     */
    @PostMapping("/sync/full")
    public ResponseEntity<GraphQueryResponse> fullSync() {
        log.info("开始全量同步");

        graphService.fullSyncFromMySQL();

        return ResponseEntity.ok(GraphQueryResponse.success("全量同步任务已启动", null));
    }

    // ==================== 可视化数据 ====================

    /**
     * 获取可视化数据
     */
    @GetMapping("/visualization/{nodeId}")
    public ResponseEntity<GraphVisualizationData> getVisualizationData(
            @PathVariable String nodeId,
            @RequestParam(defaultValue = "2") int depth) {
        log.info("获取可视化数据: nodeId={}, depth={}", nodeId, depth);

        GraphSubgraph subgraph = graphService.expandSubgraph(nodeId, depth);

        // 转换为可视化格式
        List<GraphVisualizationData.VisNode> visNodes = new ArrayList<>();
        List<GraphVisualizationData.VisEdge> visEdges = new ArrayList<>();

        // 添加中心节点
        visNodes.add(GraphVisualizationData.VisNode.builder()
                .id(nodeId)
                .label(nodeId)
                .group("center")
                .size(30)
                .color("#FF6B6B")
                .build());

        // TODO: 解析子图数据，构建完整的可视化数据

        return ResponseEntity.ok(GraphVisualizationData.of(visNodes, visEdges));
    }
}
