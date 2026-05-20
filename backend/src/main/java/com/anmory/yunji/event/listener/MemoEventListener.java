package com.anmory.yunji.event.listener;

import com.anmory.yunji.event.MemoCreatedEvent;
import com.anmory.yunji.graph.service.KnowledgeGraphService;
import com.anmory.yunji.service.EmbedTaskService;
import com.anmory.yunji.service.ImageUnderstandingService;
import com.anmory.yunji.service.MemoAiEnrichmentService;
import com.anmory.yunji.service.MentionMailService;
import com.anmory.yunji.service.MemoService;
import com.anmory.yunji.entity.Memo;
import com.anmory.yunji.entity.Photo;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.concurrent.CompletableFuture;

/**
 * 记录创建事件监听器 —— 取代 MemoController 中直接调用的 4 个异步操作
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class MemoEventListener {

    private final MemoAiEnrichmentService memoAiEnrichmentService;
    private final MentionMailService mentionMailService;
    private final EmbedTaskService embedTaskService;
    private final MemoService memoService;
    private final ImageUnderstandingService imageUnderstandingService;

    /** 知识图谱服务（可选，仅在 Neo4j 启用时注入） */
    @Autowired(required = false)
    private KnowledgeGraphService knowledgeGraphService;

    @Value("${event.memo.enabled:false}")
    private boolean eventMemoEnabled;

    @Async
    @EventListener
    public void onMemoCreated(MemoCreatedEvent event) {
        if (!eventMemoEnabled) {
            return;
        }
        try {
            // 1. AI 生成标题和分类（用户未提供时）
            if ("text".equals(event.getType()) && event.getContent() != null && !event.getContent().isBlank()) {
                memoAiEnrichmentService.enrichTextAsync(event.getMemoId(), event.getContent());
            }

            // 2. 提及家庭成员时异步发邮件
            if (event.getContent() != null && !event.getContent().isBlank()) {
                mentionMailService.notifyMentionedMembersAsync(
                        event.getUserId(), event.getMemoId(), event.getType(),
                        event.getTitle(), event.getContent());
            }

            // 3. 孕妇新记录时通知配偶
            mentionMailService.notifySpouseNewRecordAsync(
                    event.getUserId(), event.getMemoId(), event.getType(),
                    event.getTitle(),
                    event.getContent() != null && event.getContent().length() > 200
                            ? event.getContent().substring(0, 200) : event.getContent());

            // 4. 提交嵌入任务（根据记录类型分别处理）
            if ("photo".equals(event.getType())) {
                // 处理照片记录，调用图片理解
                List<Photo> photoList = memoService.getPhotoByUserId(event.getUserId());
                if (photoList != null) {
                    Photo firstPhoto = photoList.stream()
                            .filter(p -> event.getMemoId().equals(p.getMemoId()))
                            .findFirst().orElse(null);
                    if (firstPhoto != null) {
                        final int uid = event.getUserId();
                        final int mid = event.getMemoId();
                        final String firstUrl = firstPhoto.getUrl();
                        final String userDesc = event.getContent() != null ? event.getContent() : "";
                        CompletableFuture.runAsync(() -> {
                            try {
                                String modelDesc = imageUnderstandingService.understandImage(firstUrl, "");
                                String toEmbed = "这是用户上传的图片，文字描述为{" + (modelDesc != null ? modelDesc : "") + "}，用户输入的文字描述为{" + userDesc + "}";
                                if (firstUrl != null && !firstUrl.isBlank()) {
                                    toEmbed = toEmbed + "\n[URL] " + firstUrl;
                                }
                                embedTaskService.submitUpsert(uid, toEmbed, "image_desc", String.valueOf(mid));
                            } catch (Exception e) {
                                log.warn("图片理解失败 memoId={}", mid, e);
                            }
                        });
                    }
                }
            } else {
                // 处理文字、语音、文件记录
                String toEmbed = (event.getTitle() != null && !event.getTitle().isBlank()
                        ? event.getTitle() + "\n" : "") + (event.getContent() != null ? event.getContent() : "");
                if ("voice".equals(event.getType()) || "file".equals(event.getType())) {
                    // 文件记录的特殊处理，通过 memo 关联获取 URL
                    try {
                        Memo memo = memoService.getMemoByIdIfVisible(event.getMemoId(), event.getUserId());
                        if (memo != null) {
                            // 可以进一步处理 PDF 提取等，但为了避免重复，我们保持简单
                            // 详细的 PDF 处理仍然在 MemoController 的非事件分支中进行
                        }
                    } catch (Exception ignored) {}
                }
                if (!toEmbed.isBlank()) {
                    embedTaskService.submitUpsert(event.getUserId(), toEmbed, "memo", String.valueOf(event.getMemoId()));
                }
            }

            // 5. 模块4: 同步到知识图谱（可选）
            if (knowledgeGraphService != null) {
                knowledgeGraphService.syncMemoFromMySQL((long) event.getMemoId());
                // 同时尝试实体抽取
                if (event.getContent() != null && !event.getContent().isBlank()) {
                    knowledgeGraphService.extractAndCreateEntities((long) event.getMemoId(), event.getContent());
                }
            }

            log.info("[Event] MemoCreatedEvent 处理完成 memoId={} userId={}", event.getMemoId(), event.getUserId());
        } catch (Exception e) {
            log.warn("[Event] MemoCreatedEvent 处理异常 memoId={}", event.getMemoId(), e);
        }
    }
}
