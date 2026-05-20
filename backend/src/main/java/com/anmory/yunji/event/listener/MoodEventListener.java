package com.anmory.yunji.event.listener;

import com.anmory.yunji.event.MoodLoggedEvent;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

/**
 * 心情记录事件监听器 —— 用于触发情绪趋势重算
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class MoodEventListener {

    @Value("${event.mood.enabled:false}")
    private boolean eventMoodEnabled;

    @Async
    @EventListener
    public void onMoodLogged(MoodLoggedEvent event) {
        if (!eventMoodEnabled) {
            return;
        }
        log.info("[Event] MoodLoggedEvent userId={} mood={}", event.getUserId(), event.getMood());
        // 后续可在此处调用 emotionPregnancyService.invalidateTrendCache(userId)
    }
}
