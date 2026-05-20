-- ============================================================
-- 模块2: Long-term Memory - 对话摘要表
-- ============================================================
CREATE TABLE IF NOT EXISTS conversation_summary (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id INT NOT NULL COMMENT '对话ID',
    user_id INT NOT NULL COMMENT '用户ID',
    summary_text VARCHAR(500) NOT NULL COMMENT '对话摘要，200字以内',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id),
    INDEX idx_conversation (conversation_id),
    INDEX idx_user_created (user_id, created_at),
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
) COMMENT '对话摘要表（长期记忆）';
