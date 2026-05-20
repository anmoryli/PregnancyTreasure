package com.anmory.yunji.graph.service;

import com.anmory.yunji.graph.entity.*;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * 知识图谱服务空实现
 * 当 Neo4j 未启用时使用此实现
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Slf4j
@Service
@ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "false", matchIfMissing = true)
public class NoOpKnowledgeGraphServiceImpl implements KnowledgeGraphService {

    @Override
    public UserNode createUserNode(Long userId, String username, String userType) {
        log.warn("图谱功能未启用，无法创建用户节点");
        return null;
    }

    @Override
    public MemoNode createMemoNode(Long memoId, Long ownerId, String memoType, String title, String content) {
        log.warn("图谱功能未启用，无法创建记录节点");
        return null;
    }

    @Override
    public ConceptNode createConceptNode(String conceptCode, String name, String conceptType, Map<String, Object> properties) {
        log.warn("图谱功能未启用，无法创建概念节点");
        return null;
    }

    @Override
    public FamilyNode createFamilyNode(Long familyId, String familyName, Long creatorId) {
        log.warn("图谱功能未启用，无法创建家庭节点");
        return null;
    }

    @Override
    public Optional<Map<String, Object>> findNodeById(String nodeId) {
        return Optional.empty();
    }

    @Override
    public boolean updateNode(String nodeId, Map<String, Object> properties) {
        return false;
    }

    @Override
    public boolean deleteNode(String nodeId) {
        return false;
    }

    @Override
    public List<String> batchCreateNodes(String label, List<Map<String, Object>> propertiesList) {
        return Collections.emptyList();
    }

    @Override
    public boolean createUserRelation(Long userId1, Long userId2, RelationType relationType) {
        return false;
    }

    @Override
    public boolean createUserMemoRelation(Long userId, Long memoId, RelationType relationType) {
        return false;
    }

    @Override
    public boolean createMemoConceptRelation(Long memoId, String conceptCode, RelationType relationType) {
        return false;
    }

    @Override
    public boolean createConceptRelation(String conceptCode1, String conceptCode2, RelationType relationType, Double weight) {
        return false;
    }

    @Override
    public boolean createFamilyRelation(Long familyId, Long userId, RelationType relationType) {
        return false;
    }

    @Override
    public boolean deleteRelation(String sourceNodeId, String targetNodeId, RelationType relationType) {
        return false;
    }

    @Override
    public List<Map<String, Object>> findOutgoingRelations(String nodeId, RelationType relationType) {
        return Collections.emptyList();
    }

    @Override
    public List<Map<String, Object>> findIncomingRelations(String nodeId, RelationType relationType) {
        return Collections.emptyList();
    }

    @Override
    public GraphPath findShortestPath(String startNodeId, String endNodeId, int maxDepth) {
        return null;
    }

    @Override
    public List<GraphPath> findAllPaths(String startNodeId, String endNodeId, int maxDepth) {
        return Collections.emptyList();
    }

    @Override
    public GraphSubgraph expandSubgraph(String nodeId, int depth) {
        return null;
    }

    @Override
    public List<Map<String, Object>> findRelatedNodes(String nodeId, RelationType relationType, int hops) {
        return Collections.emptyList();
    }

    @Override
    public List<Map<String, Object>> findNodesByLabel(String label, int limit) {
        return Collections.emptyList();
    }

    @Override
    public List<Map<String, Object>> findNodesByProperty(String label, String property, Object value, int limit) {
        return Collections.emptyList();
    }

    @Override
    public List<ConceptNode> extractAndCreateEntities(Long memoId, String text) {
        return Collections.emptyList();
    }

    @Override
    public List<GraphRelation> inferPotentialRelations(String nodeId, int depth) {
        return Collections.emptyList();
    }

    @Override
    public Double calculateNodeSimilarity(String nodeId1, String nodeId2) {
        return 0.0;
    }

    @Override
    public List<ConceptNode> recommendRelatedConcepts(String nodeId, int limit) {
        return Collections.emptyList();
    }

    @Override
    public Map<String, Double> calculateNodeImportance(String label, int limit) {
        return Collections.emptyMap();
    }

    @Override
    public Map<String, Integer> detectCommunities(String label) {
        return Collections.emptyMap();
    }

    @Override
    public Map<String, Object> getGraphStatistics() {
        Map<String, Object> stats = new HashMap<>();
        stats.put("enabled", false);
        stats.put("message", "图谱功能未启用");
        return stats;
    }

    @Override
    public void syncUserFromMySQL(Long userId) {
        log.warn("图谱功能未启用，无法同步用户");
    }

    @Override
    public void syncMemoFromMySQL(Long memoId) {
        log.warn("图谱功能未启用，无法同步记录");
    }

    @Override
    public void syncFamilyFromMySQL(Long familyId) {
        log.warn("图谱功能未启用，无法同步家庭");
    }

    @Override
    public void fullSyncFromMySQL() {
        log.warn("图谱功能未启用，无法执行全量同步");
    }
}
