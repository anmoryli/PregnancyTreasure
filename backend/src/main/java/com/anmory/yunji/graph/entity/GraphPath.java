package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.io.Serializable;
import java.util.List;
import java.util.Map;

/**
 * 图谱路径
 * 表示两个节点之间的路径（可能包含多条边）
 *
 * 用于：
 * - 最短路径查询
 * - 关系推理
 * - 知识图谱可视化
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GraphPath implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 路径ID
     */
    private String pathId;

    /**
     * 起始节点ID
     */
    private String startNodeId;

    /**
     * 终止节点ID
     */
    private String endNodeId;

    /**
     * 路径上的节点序列
     */
    private List<String> nodeIds;

    /**
     * 路径上的关系序列
     */
    private List<GraphRelation> relations;

    /**
     * 路径长度（跳数）
     */
    private Integer length;

    /**
     * 路径权重
     * 通常为各边权重之和
     */
    private Double totalWeight;

    /**
     * 路径类型描述
     * 如：User -> OWNS -> Memo -> MENTIONS -> Concept
     */
    private String pathPattern;

    /**
     * 路径元数据
     */
    private Map<String, Object> metadata;

    /**
     * 路径得分
     * 用于排序和推荐
     */
    private Double score;

    /**
     * 获取路径描述
     */
    public String getDescription() {
        if (nodeIds == null || nodeIds.isEmpty()) {
            return "Empty path";
        }
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < nodeIds.size(); i++) {
            sb.append(nodeIds.get(i));
            if (i < relations.size()) {
                sb.append(" -[").append(relations.get(i).getRelationType()).append("]-> ");
            }
        }
        return sb.toString();
    }

    /**
     * 判断路径是否有效
     */
    public boolean isValid() {
        return nodeIds != null && !nodeIds.isEmpty() && relations != null
                && nodeIds.size() == relations.size() + 1;
    }
}
