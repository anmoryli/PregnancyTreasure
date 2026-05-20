package com.anmory.yunji.event;

import lombok.Getter;

/**
 * 记录创建事件 —— memo 保存成功后发布
 */
@Getter
public class MemoCreatedEvent {

    private final Integer memoId;
    private final Integer userId;
    private final String type;       // text / photo / voice / file
    private final String title;
    private final String content;    // 文本内容（photo/voice/file 可能为空）
    private final String tag;

    public MemoCreatedEvent(Integer memoId, Integer userId, String type,
                            String title, String content, String tag) {
        this.memoId = memoId;
        this.userId = userId;
        this.type = type;
        this.title = title;
        this.content = content;
        this.tag = tag;
    }
}
