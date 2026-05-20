package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.experimental.SuperBuilder;

import java.time.LocalDateTime;

/**
 * 家庭节点
 * 表示家庭单元在知识图谱中的映射
 *
 * 家庭是孕期宝的核心概念，用于：
 * - 管理家庭成员关系
 * - 支持共享记录和任务分配
 * - 构建家庭知识图谱
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@SuperBuilder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(callSuper = true)
public class FamilyNode extends GraphNode {

    private static final long serialVersionUID = 1L;

    /**
     * 关联的 MySQL family_id
     */
    private Long familyId;

    /**
     * 家庭名称
     */
    private String familyName;

    /**
     * 创建者用户 ID
     */
    private Long creatorId;

    /**
     * 家庭描述
     */
    private String familyDescription;

    /**
     * 家庭状态
     * active, inactive
     */
    private String status = "active";

    /**
     * 成员数量
     */
    private Integer memberCount = 0;

    /**
     * 预产期
     * 家庭的共享预产期
     */
    private LocalDateTime dueDate;

    /**
     * 家庭标签
     */
    private String[] familyTags;

    /**
     * 家庭邀请码
     */
    private String inviteCode;

    /**
     * 创建家庭节点
     */
    public static FamilyNode fromFamilyId(Long familyId, String familyName, Long creatorId) {
        return FamilyNode.builder()
                .familyId(familyId)
                .nodeId("family_" + familyId)
                .familyName(familyName)
                .creatorId(creatorId)
                .primaryLabel("Family")
                .additionalLabels(new String[]{"Group", "Entity"})
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .active(true)
                .build();
    }
}
