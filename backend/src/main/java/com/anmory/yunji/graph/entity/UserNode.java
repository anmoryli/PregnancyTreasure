package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.experimental.SuperBuilder;

import java.time.LocalDateTime;

/**
 * 用户节点
 * 表示系统中的用户实体在知识图谱中的映射
 *
 * 与 MySQL user 表的关系：
 * - MySQL 存储用户详细信息（密码、邮箱等）
 * - 图谱存储用户关系网络（家庭、好友、关注等）
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@SuperBuilder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(callSuper = true)
public class UserNode extends GraphNode {

    private static final long serialVersionUID = 1L;

    /**
     * 关联的 MySQL 用户 ID
     */
    private Long userId;

    /**
     * 用户名
     */
    private String username;

    /**
     * 用户类型
     * pregnant: 孕妇, spouse: 配偶, family: 家人, doctor: 医生
     */
    private String userType;

    /**
     * 预产期
     */
    private LocalDateTime dueDate;

    /**
     * 孕周
     */
    private Integer pregnancyWeek;

    /**
     * 头像 URL
     */
    private String avatarUrl;

    /**
     * 用户状态
     * active, inactive, suspended
     */
    private String status = "active";

    /**
     * 最后活跃时间
     */
    private LocalDateTime lastActiveAt;

    /**
     * 用户标签
     * 用于用户画像和个性化推荐
     */
    private String[] tags;

    /**
     * 创建用户节点
     */
    public static UserNode fromUserId(Long userId, String username, String userType) {
        return UserNode.builder()
                .userId(userId)
                .nodeId("user_" + userId)
                .username(username)
                .userType(userType)
                .primaryLabel("User")
                .additionalLabels(new String[]{"Person", "Entity"})
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .active(true)
                .build();
    }
}
