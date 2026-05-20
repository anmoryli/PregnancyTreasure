package com.anmory.yunji.graph.dto;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.util.Map;

/**
 * 创建节点请求 DTO
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CreateNodeRequest {

    /**
     * 节点标签（类型）
     */
    private String label;

    /**
     * 附加标签
     */
    private String[] additionalLabels;

    /**
     * 节点名称
     */
    private String name;

    /**
     * 节点描述
     */
    private String description;

    /**
     * 节点属性
     */
    private Map<String, Object> properties;

    /**
     * 数据来源
     */
    private String source;

    /**
     * 创建者用户ID
     */
    private Long createdBy;

    /**
     * 置信度
     */
    private Double confidence;
}
