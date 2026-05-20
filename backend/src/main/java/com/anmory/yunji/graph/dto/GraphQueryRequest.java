package com.anmory.yunji.graph.dto;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.util.List;
import java.util.Map;

/**
 * 图谱查询请求 DTO
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GraphQueryRequest {

    /**
     * 起始节点ID（路径查询）
     */
    private String startNodeId;

    /**
     * 终止节点ID（路径查询）
     */
    private String endNodeId;

    /**
     * 节点标签（标签查询）
     */
    private String label;

    /**
     * 属性名（属性查询）
     */
    private String propertyName;

    /**
     * 属性值（属性查询）
     */
    private Object propertyValue;

    /**
     * 关系类型（关系查询）
     */
    private String relationType;

    /**
     * 最大深度（路径/子图查询）
     */
    @Builder.Default
    private Integer maxDepth = 3;

    /**
     * 跳数（相关节点查询）
     */
    @Builder.Default
    private Integer hops = 2;

    /**
     * 返回数量限制
     */
    @Builder.Default
    private Integer limit = 100;

    /**
     * 偏移量（分页）
     */
    @Builder.Default
    private Integer offset = 0;

    /**
     * 自定义 Cypher 查询
     */
    private String cypherQuery;

    /**
     * 查询参数
     */
    private Map<String, Object> params;

    /**
     * 查询类型
     */
    public enum QueryType {
        NODE_BY_ID,
        NODES_BY_LABEL,
        NODES_BY_PROPERTY,
        PATH_SHORTEST,
        PATH_ALL,
        SUBGRAPH,
        RELATED_NODES,
        CUSTOM_CYPHER
    }

    private QueryType queryType;
}
