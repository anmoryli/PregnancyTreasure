package com.anmory.yunji.graph.dto;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.util.List;
import java.util.Map;

/**
 * 图谱查询响应 DTO
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class GraphQueryResponse {

    /**
     * 是否成功
     */
    @Builder.Default
    private Boolean success = true;

    /**
     * 响应消息
     */
    private String message;

    /**
     * 节点列表
     */
    private List<Map<String, Object>> nodes;

    /**
     * 关系列表
     */
    private List<Map<String, Object>> relations;

    /**
     * 路径列表
     */
    private List<Map<String, Object>> paths;

    /**
     * 子图数据
     */
    private Map<String, Object> subgraph;

    /**
     * 总数量
     */
    private Long total;

    /**
     * 查询耗时（毫秒）
     */
    private Long latencyMs;

    /**
     * 扩展元数据
     */
    private Map<String, Object> metadata;

    /**
     * 成功响应
     */
    public static GraphQueryResponse success(List<Map<String, Object>> nodes) {
        return GraphQueryResponse.builder()
                .success(true)
                .nodes(nodes)
                .total((long) nodes.size())
                .build();
    }

    /**
     * 成功响应（带消息）
     */
    public static GraphQueryResponse success(String message, List<Map<String, Object>> nodes) {
        return GraphQueryResponse.builder()
                .success(true)
                .message(message)
                .nodes(nodes)
                .total((long) nodes.size())
                .build();
    }

    /**
     * 错误响应
     */
    public static GraphQueryResponse error(String message) {
        return GraphQueryResponse.builder()
                .success(false)
                .message(message)
                .build();
    }
}
