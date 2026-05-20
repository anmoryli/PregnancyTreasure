package com.anmory.yunji.service.impl;

import com.anmory.yunji.entity.ConversationSummary;
import com.anmory.yunji.entity.Message;
import com.anmory.yunji.mapper.ConversationSummaryMapper;
import com.anmory.yunji.service.ConversationSummaryService;
import com.anmory.yunji.service.EmbedTaskService;
import com.anmory.yunji.service.MessageService;
import com.anmory.yunji.service.PromptService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class ConversationSummaryServiceImpl implements ConversationSummaryService {

    private final ConversationSummaryMapper summaryMapper;
    private final MessageService messageService;
    private final EmbedTaskService embedTaskService;
    private final PromptService promptService;
    private final OpenAiChatModel openAiChatModel;

    @Async
    @Override
    public void generateAndSaveAsync(int conversationId, int userId) {
        try {
            // 1. 加载对话历史
            List<Message> history = messageService.getHistory(conversationId);
            if (history == null || history.size() < 4) {
                // 对话太短（少于2轮），不生成摘要
                return;
            }

            // 2. 拼接对话内容（限制长度避免 token 浪费）
            StringBuilder dialogue = new StringBuilder();
            int maxChars = 3000;
            for (Message m : history) {
                String role = Boolean.TRUE.equals(m.getIsAi()) ? "AI" : "用户";
                String line = role + "：" + (m.getContent() != null ? m.getContent().trim() : "") + "\n";
                if (dialogue.length() + line.length() > maxChars) break;
                dialogue.append(line);
            }

            if (dialogue.length() < 100) return;

            // 3. LLM 生成摘要
            String prompt = "请用一段话（不超过200字）总结以下对话的核心内容和用户关注点。直接输出摘要，不要加标题或引号：\n\n" + dialogue;
            String summary = ChatClient.builder(openAiChatModel)
                    .build()
                    .prompt()
                    .user(prompt)
                    .call()
                    .content();

            if (summary == null || summary.isBlank() || summary.length() < 10) {
                return;
            }

            // 4. 截断到安全长度
            if (summary.length() > 500) {
                summary = summary.substring(0, 497) + "...";
            }

            // 5. 存入 MySQL
            ConversationSummary entity = new ConversationSummary();
            entity.setConversationId(conversationId);
            entity.setUserId(userId);
            entity.setSummaryText(summary);
            summaryMapper.insert(entity);

            // 6. 提交 RAG 嵌入（source="conversation_summary"）
            embedTaskService.submitUpsert(userId, summary, "conversation_summary", String.valueOf(conversationId));

            log.info("[长期记忆] 对话摘要已生成 conversationId={} userId={} 摘要长度={}", conversationId, userId, summary.length());
        } catch (Exception e) {
            log.warn("[长期记忆] 摘要生成失败 conversationId={} userId={}", conversationId, userId, e);
        }
    }

    @Override
    public List<String> getRecentSummaries(int userId, int limit) {
        try {
            List<ConversationSummary> summaries = summaryMapper.selectByUserId(userId, limit);
            return summaries.stream()
                    .map(ConversationSummary::getSummaryText)
                    .filter(t -> t != null && !t.isBlank())
                    .collect(Collectors.toList());
        } catch (Exception e) {
            log.warn("[长期记忆] 检索摘要失败 userId={}", userId, e);
            return List.of();
        }
    }
}
