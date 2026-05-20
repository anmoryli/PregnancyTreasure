package com.anmory.yunji.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * 阿里云 Qwen-Omni-Realtime 实时音视频通话配置属性
 */
@Data
@Component
@ConfigurationProperties(prefix = "qwen-omni")
public class QwenOmniProperties {

    /**
     * API Key
     */
    private String apiKey;

    /**
     * WebSocket 地址
     */
    private String websocketUrl = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime";

    /**
     * 模型名称
     */
    private String model = "qwen3.5-omni-plus-realtime";

    /**
     * 默认音色
     */
    private String defaultVoice = "Cherry";

    /**
     * 会话最长持续时间（分钟）
     */
    private int maxSessionDurationMinutes = 120;
}
