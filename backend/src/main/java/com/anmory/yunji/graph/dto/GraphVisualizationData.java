package com.anmory.yunji.graph.dto;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.util.List;
import java.util.Map;

/**
 * 图谱可视化数据 DTO
 * 用于前端图谱展示
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GraphVisualizationData {

    /**
     * 节点列表
     */
    private List<VisNode> nodes;

    /**
     * 边列表
     */
    private List<VisEdge> edges;

    /**
     * 图谱统计
     */
    private Map<String, Object> statistics;

    /**
     * 可视化节点
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class VisNode {
        /**
         * 节点ID
         */
        private String id;

        /**
         * 节点标签（显示名称）
         */
        private String label;

        /**
         * 节点分组（用于颜色分类）
         */
        private String group;

        /**
         * 节点大小
         */
        @Builder.Default
        private Integer size = 20;

        /**
         * 节点形状
         * circle, dot, diamond, square, triangle, star
         */
        @Builder.Default
        private String shape = "dot";

        /**
         * 节点颜色
         */
        private String color;

        /**
         * 节点标题（悬停提示）
         */
        private String title;

        /**
         * 扩展属性
         */
        private Map<String, Object> properties;
    }

    /**
     * 可视化边
     */
    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class VisEdge {
        /**
         * 边ID
         */
        private String id;

        /**
         * 源节点ID
         */
        private String from;

        /**
         * 目标节点ID
         */
        private String to;

        /**
         * 边标签（显示名称）
         */
        private String label;

        /**
         * 边宽度
         */
        @Builder.Default
        private Integer width = 1;

        /**
         * 边颜色
         */
        private String color;

        /**
         * 箭头方向
         * to, from, middle, none
         */
        @Builder.Default
        private String arrows = "to";

        /**
         * 线条样式
         * solid, dashed, dotted
         */
        @Builder.Default
        private String dashes = "solid";

        /**
         * 扩展属性
         */
        private Map<String, Object> properties;
    }

    /**
     * 创建可视化数据
     */
    public static GraphVisualizationData of(List<VisNode> nodes, List<VisEdge> edges) {
        return GraphVisualizationData.builder()
                .nodes(nodes)
                .edges(edges)
                .build();
    }
}
