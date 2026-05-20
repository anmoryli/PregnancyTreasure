package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.io.Serializable;
import java.util.List;
import java.util.Map;

/**
 * 图谱子图
 * 表示从一个或多个节点展开的子图结构
 *
 * 用于：
 * - 局部图谱展示
 * - 关系探索
 * - 知识图谱可视化
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GraphSubgraph implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 子图ID
     */
    private String subgraphId;

    /**
     * 子图名称
     */
    private String name;

    /**
     * 子图描述
     */
    private String description;

    /**
     * 子图包含的节点列表
     */
    private List<GraphNode> nodes;

    /**
     * 子图包含的关系列表
     */
    private List<GraphRelation> relations;

    /**
     * 中心节点ID
     * 用于定位子图焦点
     */
    private String centerNodeId;

    /**
     * 展开深度
     */
    private Integer depth;

    /**
     * 节点数量
     */
    private Integer nodeCount;

    /**
     * 关系数量
     */
    private Integer relationCount;

    /**
     * 子图统计信息
     */
    private Map<String, Object> statistics;

    /**
     * 子图元数据
     */
    private Map<String, Object> metadata;

    /**
     * 创建时间
     */
    private Long createdAt;

    /**
     * 获取节点类型统计
     */
    public Map<String, Long> getNodeTypeStats() {
        if (nodes == null) return Map.of();
        return nodes.stream()
                .collect(java.util.stream.Collectors.groupingBy(
                        GraphNode::getPrimaryLabel,
                        java.util.stream.Collectors.counting()
                ));
    }

    /**
     * 获取关系类型统计
     */
    public Map<String, Long> getRelationTypeStats() {
        if (relations == null) return Map.of();
        return relations.stream()
                .collect(java.util.stream.Collectors.groupingBy(
                        GraphRelation::getRelationType,
                        java.util.stream.Collectors.counting()
                ));
    }

    /**
     * 判断子图是否为空
     */
    public boolean isEmpty() {
        return nodes == null || nodes.isEmpty();
    }

    /**
     * 获取子图规模描述
     */
    public String getScaleDescription() {
        return String.format("子图包含 %d 个节点, %d 条关系", nodeCount, relationCount);
    }
}
