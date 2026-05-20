package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.experimental.SuperBuilder;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

/**
 * 知识图谱节点基类
 * 所有图谱节点都继承此抽象类，提供统一的属性管理
 *
 * 设计理念：
 * 1. 采用属性图模型(Property Graph)，节点可包含任意键值对属性
 * 2. 支持多标签机制，一个节点可同时属于多个类别
 * 3. 内置审计字段(createdAt, updatedAt)用于追溯数据变更
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@SuperBuilder
public abstract class GraphNode implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 节点唯一标识符
     * 对应 Neo4j 中的内部 ID 或自定义业务 ID
     */
    protected String nodeId;

    /**
     * 节点名称/标题
     */
    protected String name;

    /**
     * 节点描述
     */
    protected String description;

    /**
     * 节点主标签（类型）
     * 如：User, Memo, Concept, Symptom, Food 等
     */
    protected String primaryLabel;

    /**
     * 节点扩展标签集合
     * 用于多分类场景
     */
    protected String[] additionalLabels;

    /**
     * 节点属性映射
     * 存储动态属性，支持灵活扩展
     */
    protected Map<String, Object> properties = new HashMap<>();

    /**
     * 置信度分数 (0.0 - 1.0)
     * 用于 AI 推理结果的可信度评估
     */
    @Builder.Default
    protected Double confidence = 1.0;

    /**
     * 数据来源
     * 如：manual, ai_extracted, external_api, knowledge_base
     */
    protected String source;

    /**
     * 创建时间
     */
    protected LocalDateTime createdAt;

    /**
     * 更新时间
     */
    protected LocalDateTime updatedAt;

    /**
     * 创建者用户ID
     */
    protected Long createdBy;

    /**
     * 节点权重
     * 用于排序和推荐算法
     */
    protected Double weight = 1.0;

    /**
     * 是否激活
     * 软删除标记
     */
    protected Boolean active = true;

    /**
     * 获取节点完整标签数组
     */
    public String[] getAllLabels() {
        if (additionalLabels == null || additionalLabels.length == 0) {
            return new String[]{primaryLabel};
        }
        String[] allLabels = new String[additionalLabels.length + 1];
        allLabels[0] = primaryLabel;
        System.arraycopy(additionalLabels, 0, allLabels, 1, additionalLabels.length);
        return allLabels;
    }

    /**
     * 添加属性
     */
    public void addProperty(String key, Object value) {
        if (properties == null) {
            properties = new HashMap<>();
        }
        properties.put(key, value);
    }

    /**
     * 获取属性
     */
    @SuppressWarnings("unchecked")
    public <T> T getProperty(String key, Class<T> type) {
        if (properties == null) return null;
        Object value = properties.get(key);
        if (value != null && type.isInstance(value)) {
            return (T) value;
        }
        return null;
    }

    /**
     * 获取所有属性（不可变副本）
     */
    public Map<String, Object> getPropertiesSnapshot() {
        return properties != null ? new HashMap<>(properties) : new HashMap<>();
    }
}
