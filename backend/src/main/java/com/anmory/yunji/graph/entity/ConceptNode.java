package com.anmory.yunji.graph.entity;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.experimental.SuperBuilder;

import java.time.LocalDateTime;

/**
 * 概念节点
 * 表示知识图谱中的概念实体
 *
 * 用于：
 * - 存储医疗健康领域的专业知识
 * - 构建孕期知识图谱
 * - 支持 AI 推理和知识检索
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@SuperBuilder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(callSuper = true)
public class ConceptNode extends GraphNode {

    private static final long serialVersionUID = 1L;

    /**
     * 概念唯一编码
     * 如：ICD-10 疾病编码、食品营养编码等
     */
    private String conceptCode;

    /**
     * 概念类型
     * symptom: 症状
     * disease: 疾病
     * food: 食物
     * nutrient: 营养素
     * exercise: 运动
     * medicine: 药物
     * test: 检查项目
     * trimester: 孕期阶段
     * risk_factor: 风险因素
     */
    private String conceptType;

    /**
     * 概念层级
     * 用于分类树结构
     */
    private Integer conceptLevel;

    /**
     * 父概念编码
     * 用于构建概念层级树
     */
    private String parentConceptCode;

    /**
     * 同义词列表
     * 用于模糊匹配和检索
     */
    private String[] synonyms;

    /**
     * 详细定义
     */
    private String definition;

    /**
     * 适用孕周范围
     * 格式："1-40" 表示整个孕期，"1-12" 表示孕早期
     */
    private String applicablePregnancyWeeks;

    /**
     * 是否推荐
     * 用于食物、运动等推荐场景
     */
    private Boolean recommended = true;

    /**
     * 推荐等级
     * A: 强烈推荐, B: 推荐, C: 谨慎, D: 不推荐, X: 禁止
     */
    private String recommendationLevel;

    /**
     * 风险等级
     * low, medium, high
     */
    private String riskLevel;

    /**
     * 权威来源
     * 如：WHO, ACOG, 中华医学会
     */
    private String authoritySource;

    /**
     * 参考链接
     */
    private String[] referenceLinks;

    /**
     * 标签
     */
    private String[] tags;

    /**
     * 创建概念节点
     */
    public static ConceptNode create(String conceptCode, String name, String conceptType) {
        return ConceptNode.builder()
                .conceptCode(conceptCode)
                .nodeId("concept_" + conceptCode)
                .name(name)
                .conceptType(conceptType)
                .primaryLabel("Concept")
                .additionalLabels(new String[]{"Knowledge", "Entity"})
                .createdAt(LocalDateTime.now())
                .updatedAt(LocalDateTime.now())
                .active(true)
                .build();
    }

    /**
     * 判断是否适用于指定孕周
     */
    public boolean isApplicableForWeek(int week) {
        if (applicablePregnancyWeeks == null || applicablePregnancyWeeks.isEmpty()) {
            return true; // 未指定则默认适用
        }
        try {
            String[] parts = applicablePregnancyWeeks.split("-");
            int minWeek = Integer.parseInt(parts[0].trim());
            int maxWeek = parts.length > 1 ? Integer.parseInt(parts[1].trim()) : minWeek;
            return week >= minWeek && week <= maxWeek;
        } catch (Exception e) {
            return true;
        }
    }

    /**
     * 获取推荐等级数值（用于排序）
     */
    public int getRecommendationScore() {
        return switch (recommendationLevel != null ? recommendationLevel : "B") {
            case "A" -> 5;
            case "B" -> 4;
            case "C" -> 3;
            case "D" -> 2;
            case "X" -> 1;
            default -> 3;
        };
    }
}
