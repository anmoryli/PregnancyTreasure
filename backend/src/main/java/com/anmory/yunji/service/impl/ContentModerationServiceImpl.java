package com.anmory.yunji.service.impl;

import com.anmory.yunji.service.ContentModerationService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;

/**
 * 内容审核服务实现 —— 模块6
 * 使用 LLM 判断文本安全性，基于关键词快速过滤 + LLM 精确判断
 */
@Slf4j
@Service
@ConditionalOnProperty(prefix = "content.moderation", name = "enabled", havingValue = "true")
public class ContentModerationServiceImpl implements ContentModerationService {

    private final OpenAiChatModel openAiChatModel;

    public ContentModerationServiceImpl(OpenAiChatModel openAiChatModel) {
        this.openAiChatModel = openAiChatModel;
    }

    /** 敏感关键词快速过滤（孕期社区场景） */
    private static final String[] BLOCKED_KEYWORDS = {
            // 医疗危险行为
            "自行用药", "自行停药", "自行堕胎", "自行引产", "土方", "偏方治",
            // 违法内容
            "代孕", "卖卵", "买卖婴儿", "拐卖",
            // 色情
            "色情", "裸照",
            // 暴力
            "家暴维权", "打老婆", "虐待孕",
    };

    @Override
    public boolean isSafe(String text) {
        if (text == null || text.isBlank()) {
            return true;
        }

        // 第一层：关键词快速过滤
        String lower = text.toLowerCase();
        for (String kw : BLOCKED_KEYWORDS) {
            if (lower.contains(kw)) {
                log.warn("[内容审核] 命中敏感关键词: {}", kw);
                return false;
            }
        }

        // 第二层：LLM 判断
        try {
            String prompt = "判断以下社区帖子内容是否安全可发布。孕期社区允许分享经验、提问、交流心情。应拦截：医疗危险行为建议、违法内容、色情、暴力、广告推广。\n\n内容：\"" + text + "\"\n\n仅回复 safe 或 unsafe，不要其他文字。";

            String result = ChatClient.builder(openAiChatModel)
                    .build()
                    .prompt()
                    .user(prompt)
                    .call().content();

            if (result != null) {
                boolean safe = result.trim().toLowerCase().startsWith("safe");
                if (!safe) {
                    log.warn("[内容审核] LLM 判定为不安全: {}", text.substring(0, Math.min(50, text.length())));
                }
                return safe;
            }
        } catch (Exception e) {
            log.warn("[内容审核] LLM 审核异常，默认放行", e);
        }

        // 异常时默认放行
        return true;
    }

    @Override
    public boolean isImageSafe(String imageUrl) {
        // 图片审核需要视觉模型，当前仅做 URL 格式检查
        return imageUrl != null && imageUrl.startsWith("http");
    }
}
