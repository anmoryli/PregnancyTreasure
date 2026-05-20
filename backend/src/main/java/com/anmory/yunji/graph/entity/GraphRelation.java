package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.experimental.SuperBuilder;

import java.time.LocalDateTime;
import java.util.Map;

/**
 * 知识图谱关系实体
 * 表示节点之间的有向关系
 *
 * 设计理念：
 * 1. 支持有向关系：源节点 -> 目标节点
 * 2. 关系可携带属性：权重、时间戳、元数据等
 * 3. 支持关系类型继承：可定义特定类型的子类
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@SuperBuilder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(callSuper = true)
public class GraphRelation extends GraphNode {

    private static final long serialVersionUID = 1L;

    /**
     * 关系类型
     * 如：OWNS, BELONGS_TO, RELATED_TO, CAUSES, TREATS, SIMILAR_TO 等
     */
    private String relationType;

    /**
     * 源节点ID
     */
    private String sourceNodeId;

    /**
     * 目标节点ID
     */
    private String targetNodeId;

    /**
     * 关系权重
     * 用于相似度、关联强度等
     */
    private Double relationWeight = 1.0;

    /**
     * 关系开始时间
     * 用于时序关系（如：在某个时间点建立的关系）
     */
    private LocalDateTime validFrom;

    /**
     * 关系结束时间
     * 用于时序关系（如：在某个时间点失效的关系）
     */
    private LocalDateTime validTo;

    /**
     * 是否为双向关系
     */
    private Boolean bidirectional = false;

    /**
     * 关系证据
     * 存储支持该关系的证据来源
     */
    private String evidence;

    /**
     * 推理路径
     * 记录 AI 推理得出该关系的推理链
     */
    private String inferencePath;

    /**
     * 快速创建简单关系
     */
    public static GraphRelation create(String relationType, String sourceId, String targetId) {
        return GraphRelation.builder()
                .relationType(relationType)
                .sourceNodeId(sourceId)
                .targetNodeId(targetId)
                .primaryLabel("RELATION")
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .build();
    }

    /**
     * 快速创建带权重的关系
     */
    public static GraphRelation create(String relationType, String sourceId, String targetId, Double weight) {
        GraphRelation relation = create(relationType, sourceId, targetId);
        relation.setRelationWeight(weight);
        return relation;
    }

    /**
     * 快速创建带属性的关系
     */
    public static GraphRelation create(String relationType, String sourceId, String targetId,
                                       Double weight, Map<String, Object> properties) {
        GraphRelation relation = create(relationType, sourceId, targetId, weight);
        if (properties != null) {
            relation.setProperties(properties);
        }
        return relation;
    }

    /**
     * 检查关系是否在指定时间有效
     */
    public boolean isValidAt(LocalDateTime time) {
        boolean afterStart = validFrom == null || !time.isBefore(validFrom);
        boolean beforeEnd = validTo == null || !time.isAfter(validTo);
        return afterStart && beforeEnd;
    }

    /**
     * 获取关系 Cypher 表示
     * 用于生成 Cypher 查询语句
     */
    public String toCypherPattern() {
        return String.format("(%s)-[:%s]->(%s)", sourceNodeId, relationType, targetNodeId);
    }
}
