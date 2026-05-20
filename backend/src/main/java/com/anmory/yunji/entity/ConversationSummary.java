package com.anmory.yunji.entity;

import lombok.Data;
import java.time.LocalDateTime;

/**
 * 对话摘要 —— 用于长期记忆
 */
@Data
public class ConversationSummary {
    private Long id;
    private Integer conversationId;
    private Integer userId;
    private String summaryText;
    private LocalDateTime createdAt;
}
