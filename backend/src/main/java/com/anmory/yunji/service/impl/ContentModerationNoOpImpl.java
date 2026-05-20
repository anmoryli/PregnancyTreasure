package com.anmory.yunji.service.impl;

import com.anmory.yunji.service.ContentModerationService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;

/**
 * 内容审核 NoOp 实现 —— 审核关闭时默认放行
 */
@Slf4j
@Service
@ConditionalOnProperty(prefix = "content.moderation", name = "enabled", havingValue = "false", matchIfMissing = true)
public class ContentModerationNoOpImpl implements ContentModerationService {

    @Override
    public boolean isSafe(String text) {
        return true;
    }

    @Override
    public boolean isImageSafe(String imageUrl) {
        return true;
    }
}
