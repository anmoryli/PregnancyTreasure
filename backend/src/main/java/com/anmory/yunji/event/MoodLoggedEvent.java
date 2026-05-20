package com.anmory.yunji.event;

import lombok.Getter;

import java.time.LocalDate;

/**
 * 心情记录事件 —— 用户手动记录心情后发布
 */
@Getter
public class MoodLoggedEvent {

    private final Integer userId;
    private final String mood;
    private final LocalDate recordDate;

    public MoodLoggedEvent(Integer userId, String mood, LocalDate recordDate) {
        this.userId = userId;
        this.mood = mood;
        this.recordDate = recordDate;
    }
}
