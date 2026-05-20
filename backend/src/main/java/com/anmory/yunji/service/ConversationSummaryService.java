package com.anmory.yunji.service;

/**
 * 长期记忆 —— 对话摘要生成与检索
 */
public interface ConversationSummaryService {

    /**
     * 异步生成对话摘要并持久化 + 提交 RAG 嵌入
     */
    void generateAndSaveAsync(int conversationId, int userId);

    /**
     * 检索用户的历史对话摘要（供 buildConversationMemory 使用）
     *
     * @return 摘要文本列表，按时间倒序
     */
    java.util.List<String> getRecentSummaries(int userId, int limit);
}
