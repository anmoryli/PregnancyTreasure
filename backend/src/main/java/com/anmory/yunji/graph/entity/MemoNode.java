package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.experimental.SuperBuilder;

import java.time.LocalDateTime;

/**
 * 记录节点
 * 表示用户的记录（memo）在知识图谱中的映射
 *
 * 支持的记录类型：
 * - text: 文字记录
 * - voice: 语音记录
 * - photo: 照片记录
 * - file: 文件记录
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@SuperBuilder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(callSuper = true)
public class MemoNode extends GraphNode {

    private static final long serialVersionUID = 1L;

    /**
     * 关联的 MySQL memo_id
     */
    private Long memoId;

    /**
     * 所属用户 ID
     */
    private Long ownerId;

    /**
     * 记录类型
     * text, voice, photo, file
     */
    private String memoType;

    /**
     * 记录标题
     */
    private String title;

    /**
     * 记录内容摘要
     * 用于图谱检索和展示
     */
    private String contentSummary;

    /**
     * 记录完整内容
     * 仅在需要时加载
     */
    private String fullContent;

    /**
     * 孕周
     */
    private String pregnancyWeek;

    /**
     * 孕周索引
     */
    private Integer pregnancyWeekIndex;

    /**
     * 标签
     */
    private String tag;

    /**
     * 心情
     */
    private String mood;

    /**
     * 分类
     */
    private String category;

    /**
     * 可见性模式
     * all, family, spouse, self
     */
    private String visibilityMode;

    /**
     * 资源 URL
     * 照片/语音/文件的 OSS 地址
     */
    private String resourceUrl;

    /**
     * AI 提取的关键词
     */
    private String[] keywords;

    /**
     * AI 提取的实体
     * 从内容中提取的命名实体
     */
    private String[] entities;

    /**
     * 情感分析结果
     * positive, neutral, negative
     */
    private String sentiment;

    /**
     * 主题分类
     * AI 自动识别的主题
     */
    private String[] topics;

    /**
     * 创建记录节点
     */
    public static MemoNode fromMemoId(Long memoId, Long ownerId, String memoType, String title) {
        return MemoNode.builder()
                .memoId(memoId)
                .nodeId("memo_" + memoId)
                .ownerId(ownerId)
                .memoType(memoType)
                .title(title)
                .primaryLabel("Memo")
                .additionalLabels(new String[]{"Record", "Entity"})
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .active(true)
                .build();
    }

    /**
     * 判断是否对指定用户可见
     * 简化版本，完整权限检查应在服务层进行
     */
    public boolean isVisibleTo(Long viewerId) {
        if ("all".equals(visibilityMode)) return true;
        if ("self".equals(visibilityMode)) return ownerId.equals(viewerId);
        // family 和 spouse 需要服务层查询家庭关系
        return false;
    }
}
