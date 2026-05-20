package com.anmory.yunji.graph.entity;

import lombok.Getter;

/**
 * 图谱关系类型枚举
 * 定义系统中所有标准化的关系类型
 *
 * 设计原则：
 * 1. 关系名称使用大写下划线，符合 Neo4j 惯例
 * 2. 每个关系类型有明确的语义定义
 * 3. 支持关系的可逆性标注
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Getter
public enum RelationType {

    // ==================== 用户-用户关系 ====================
    /**
     * 配偶关系
     * 双向关系
     */
    SPOUSE_OF("SPOUSE_OF", "配偶", true, true),

    /**
     * 家庭成员关系
     */
    FAMILY_MEMBER_OF("FAMILY_MEMBER_OF", "家庭成员", true, true),

    /**
     * 关注关系
     */
    FOLLOWS("FOLLOWS", "关注", false, false),

    /**
     * 好友关系
     */
    FRIEND_OF("FRIEND_OF", "好友", true, true),

    // ==================== 用户-记录关系 ====================
    /**
     * 创建/拥有记录
     */
    CREATED("CREATED", "创建", false, false),

    /**
     * 拥有
     */
    OWNS("OWNS", "拥有", false, false),

    /**
     * 可见
     */
    CAN_VIEW("CAN_VIEW", "可见", false, false),

    /**
     * 编辑权限
     */
    CAN_EDIT("CAN_EDIT", "可编辑", false, false),

    // ==================== 用户-家庭关系 ====================
    /**
     * 属于家庭
     */
    BELONGS_TO_FAMILY("BELONGS_TO_FAMILY", "属于家庭", false, false),

    /**
     * 创建家庭
     */
    CREATED_FAMILY("CREATED_FAMILY", "创建家庭", false, false),

    // ==================== 记录-概念关系 ====================
    /**
     * 记录涉及的概念
     */
    MENTIONS("MENTIONS", "提及", false, false),

    /**
     * 记录关联的症状
     */
    HAS_SYMPTOM("HAS_SYMPTOM", "关联症状", false, false),

    /**
     * 记录关联的食物
     */
    CONSUMED("CONSUMED", "食用", false, false),

    /**
     * 记录关联的运动
     */
    PERFORMED("PERFORMED", "进行", false, false),

    // ==================== 概念-概念关系 ====================
    /**
     * 上下位关系（is-a）
     */
    IS_A("IS_A", "是一种", false, false),

    /**
     * 部分关系（part-of）
     */
    PART_OF("PART_OF", "部分", false, false),

    /**
     * 导致关系
     */
    CAUSES("CAUSES", "导致", false, false),

    /**
     * 治疗/缓解关系
     */
    TREATS("TREATS", "治疗", false, false),

    /**
     * 预防关系
     */
    PREVENTS("PREVENTS", "预防", false, false),

    /**
     * 相似关系
     */
    SIMILAR_TO("SIMILAR_TO", "相似", true, true),

    /**
     * 相关关系
     */
    RELATED_TO("RELATED_TO", "相关", true, true),

    /**
     * 禁忌关系
     */
    CONTRAINDICATED_WITH("CONTRAINDICATED_WITH", "禁忌", true, true),

    /**
     * 推荐搭配
     */
    RECOMMENDED_WITH("RECOMMENDED_WITH", "推荐搭配", true, true),

    /**
     * 前置条件
     */
    REQUIRES("REQUIRES", "需要", false, false),

    // ==================== 时序关系 ====================
    /**
     * 先于（时间顺序）
     */
    PRECEDES("PRECEDES", "先于", false, false),

    /**
     * 后于（时间顺序）
     */
    FOLLOWS_TIME("FOLLOWS_TIME", "后于", false, false),

    // ==================== 家庭-记录关系 ====================
    /**
     * 家庭共享记录
     */
    SHARED_WITH_FAMILY("SHARED_WITH_FAMILY", "家庭共享", false, false),

    // ==================== AI 推理关系 ====================
    /**
     * AI 推理关系
     */
    INFERRED("INFERRED", "推理得出", false, false),

    /**
     * 语义相似
     */
    SEMANTICALLY_SIMILAR("SEMANTICALLY_SIMILAR", "语义相似", true, true);

    private final String typeName;
    private final String displayName;
    private final boolean symmetric;
    private final boolean weighted;

    RelationType(String typeName, String displayName, boolean symmetric, boolean weighted) {
        this.typeName = typeName;
        this.displayName = displayName;
        this.symmetric = symmetric;
        this.weighted = weighted;
    }

    /**
     * 根据类型名称获取枚举
     */
    public static RelationType fromTypeName(String typeName) {
        for (RelationType type : values()) {
            if (type.typeName.equalsIgnoreCase(typeName)) {
                return type;
            }
        }
        return null;
    }

    /**
     * 获取反向关系类型
     * 对于对称关系返回自身，对于非对称关系返回对应的反向类型
     */
    public RelationType getInverse() {
        if (symmetric) return this;

        return switch (this) {
            case CREATED -> OWNS;
            case OWNS -> CREATED;
            case CAUSES -> TREATS;
            case TREATS -> CAUSES;
            case PRECEDES -> FOLLOWS_TIME;
            case FOLLOWS_TIME -> PRECEDES;
            case BELONGS_TO_FAMILY -> FAMILY_MEMBER_OF;
            case FAMILY_MEMBER_OF -> BELONGS_TO_FAMILY;
            case REQUIRES -> PART_OF;
            default -> null;
        };
    }
}
