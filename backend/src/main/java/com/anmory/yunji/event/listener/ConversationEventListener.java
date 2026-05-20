package com.anmory.yunji.event.listener;

import com.anmory.yunji.event.ConversationEndedEvent;
import com.anmory.yunji.service.ConversationSummaryService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

/**
 * 对话结束事件监听器 —— 用于触发长期记忆生成
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ConversationEventListener {

    private final ConversationSummaryService conversationSummaryService;

    @Value("${event.conversation.enabled:false}")
    private boolean eventConversationEnabled;

    @Async
    @EventListener
    public void onConversationEnded(ConversationEndedEvent event) {
        if (!eventConversationEnabled) {
            return;
        }
        log.info("[Event] ConversationEndedEvent conversationId={} userId={}", event.getConversationId(), event.getUserId());
        try {
            conversationSummaryService.generateAndSaveAsync(event.getConversationId(), event.getUserId());
        } catch (Exception e) {
            log.warn("[Event] 对话摘要生成失败 conversationId={}", event.getConversationId(), e);
        }
    }
}
