package com.anmory.yunji.graph.service;

import com.anmory.yunji.graph.entity.*;

import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * 知识图谱服务接口
 * 定义图谱操作的核心业务方法
 *
 * 设计原则：
 * 1. 面向接口编程，便于测试和扩展
 * 2. 方法命名遵循领域模型
 * 3. 返回值使用 Optional 和集合，避免 null
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
public interface KnowledgeGraphService {

    // ==================== 节点管理 ====================

    /**
     * 创建用户节点
     */
    UserNode createUserNode(Long userId, String username, String userType);

    /**
     * 创建记录节点
     */
    MemoNode createMemoNode(Long memoId, Long ownerId, String memoType, String title, String content);

    /**
     * 创建概念节点
     */
    ConceptNode createConceptNode(String conceptCode, String name, String conceptType, Map<String, Object> properties);

    /**
     * 创建家庭节点
     */
    FamilyNode createFamilyNode(Long familyId, String familyName, Long creatorId);

    /**
     * 根据 ID 查找节点
     */
    Optional<Map<String, Object>> findNodeById(String nodeId);

    /**
     * 更新节点
     */
    boolean updateNode(String nodeId, Map<String, Object> properties);

    /**
     * 删除节点（同时删除相关关系）
     */
    boolean deleteNode(String nodeId);

    /**
     * 批量创建节点
     */
    List<String> batchCreateNodes(String label, List<Map<String, Object>> propertiesList);

    // ==================== 关系管理 ====================

    /**
     * 创建用户间关系
     */
    boolean createUserRelation(Long userId1, Long userId2, RelationType relationType);

    /**
     * 创建用户-记录关系
     */
    boolean createUserMemoRelation(Long userId, Long memoId, RelationType relationType);

    /**
     * 创建记录-概念关系
     */
    boolean createMemoConceptRelation(Long memoId, String conceptCode, RelationType relationType);

    /**
     * 创建概念间关系
     */
    boolean createConceptRelation(String conceptCode1, String conceptCode2, RelationType relationType, Double weight);

    /**
     * 创建家庭关系
     */
    boolean createFamilyRelation(Long familyId, Long userId, RelationType relationType);

    /**
     * 删除关系
     */
    boolean deleteRelation(String sourceNodeId, String targetNodeId, RelationType relationType);

    /**
     * 查找节点的所有出边
     */
    List<Map<String, Object>> findOutgoingRelations(String nodeId, RelationType relationType);

    /**
     * 查找节点的所有入边
     */
    List<Map<String, Object>> findIncomingRelations(String nodeId, RelationType relationType);

    // ==================== 查询操作 ====================

    /**
     * 查找最短路径
     */
    GraphPath findShortestPath(String startNodeId, String endNodeId, int maxDepth);

    /**
     * 查找所有路径
     */
    List<GraphPath> findAllPaths(String startNodeId, String endNodeId, int maxDepth);

    /**
     * 展开子图
     */
    GraphSubgraph expandSubgraph(String nodeId, int depth);

    /**
     * 查找相关节点（多跳）
     */
    List<Map<String, Object>> findRelatedNodes(String nodeId, RelationType relationType, int hops);

    /**
     * 按标签查找节点
     */
    List<Map<String, Object>> findNodesByLabel(String label, int limit);

    /**
     * 按属性查找节点
     */
    List<Map<String, Object>> findNodesByProperty(String label, String property, Object value, int limit);

    // ==================== AI 增强功能 ====================

    /**
     * AI 实体抽取并创建节点
     * 从文本中抽取实体，创建概念节点并建立关系
     */
    List<ConceptNode> extractAndCreateEntities(Long memoId, String text);

    /**
     * 推理潜在关系
     * 基于现有关系推理可能存在的新关系
     */
    List<GraphRelation> inferPotentialRelations(String nodeId, int depth);

    /**
     * 计算节点相似度
     */
    Double calculateNodeSimilarity(String nodeId1, String nodeId2);

    /**
     * 推荐相关概念
     */
    List<ConceptNode> recommendRelatedConcepts(String nodeId, int limit);

    // ==================== 图分析 ====================

    /**
     * 计算节点重要度（PageRank）
     */
    Map<String, Double> calculateNodeImportance(String label, int limit);

    /**
     * 发现社区结构
     */
    Map<String, Integer> detectCommunities(String label);

    /**
     * 获取图谱统计信息
     */
    Map<String, Object> getGraphStatistics();

    // ==================== 同步功能 ====================

    /**
     * 从 MySQL 同步用户到图谱
     */
    void syncUserFromMySQL(Long userId);

    /**
     * 从 MySQL 同步记录到图谱
     */
    void syncMemoFromMySQL(Long memoId);

    /**
     * 从 MySQL 同步家庭到图谱
     */
    void syncFamilyFromMySQL(Long familyId);

    /**
     * 全量同步
     */
    void fullSyncFromMySQL();
}
