package com.anmory.yunji.graph.dto;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.util.Map;

/**
 * 创建关系请求 DTO
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CreateRelationRequest {

    /**
     * 源节点ID
     */
    private String sourceNodeId;

    /**
     * 目标节点ID
     */
    private String targetNodeId;

    /**
     * 关系类型
     */
    private String relationType;

    /**
     * 关系权重
     */
    private Double weight;

    /**
     * 关系属性
     */
    private Map<String, Object> properties;

    /**
     * 是否双向
     */
    @Builder.Default
    private Boolean bidirectional = false;

    /**
     * 证据来源
     */
    private String evidence;

    /**
     * 推理路径
     */
    private String inferencePath;
}
