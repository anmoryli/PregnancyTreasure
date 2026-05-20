package com.anmory.yunji.event;

import lombok.Getter;

/**
 * 对话结束事件 —— 对话流式响应完成后发布
 */
@Getter
public class ConversationEndedEvent {

    private final Integer conversationId;
    private final Integer userId;

    public ConversationEndedEvent(Integer conversationId, Integer userId) {
        this.conversationId = conversationId;
        this.userId = userId;
    }
}
