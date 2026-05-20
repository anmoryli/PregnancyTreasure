package com.anmory.yunji.service;

/**
 * 内容审核服务 —— 模块6
 */
public interface ContentModerationService {

    /**
     * 审核文本内容是否安全
     *
     * @param text 待审核文本
     * @return true = 安全，false = 不安全（应阻止发布）
     */
    boolean isSafe(String text);

    /**
     * 审核图片 URL 指向的图片是否安全
     *
     * @param imageUrl 图片地址
     * @return true = 安全，false = 不安全
     */
    boolean isImageSafe(String imageUrl);
}
