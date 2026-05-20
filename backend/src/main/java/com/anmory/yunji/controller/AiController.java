package com.anmory.yunji.controller;

import com.anmory.yunji.common.Result;
import com.anmory.yunji.common.ErrorCode;
import com.anmory.yunji.entity.Conversation;
import com.anmory.yunji.entity.Message;
import com.anmory.yunji.entity.AiGenerationPost;
import com.anmory.yunji.entity.AiTemplate;
import com.anmory.yunji.entity.AiGenerationPostLike;
import com.anmory.yunji.entity.AiGenerationPostComment;
import com.anmory.yunji.entity.AiGenerationPostCommentLike;
import com.anmory.yunji.entity.ScheduledOperation;
import com.anmory.yunji.entity.Scenario;
import com.anmory.yunji.entity.User;
import com.anmory.yunji.mapper.AiGenerationPostMapper;
import com.anmory.yunji.mapper.ScheduledOperationMapper;
import com.anmory.yunji.mapper.AiTemplateMapper;
import com.anmory.yunji.mapper.AiGenerationPostLikeMapper;
import com.anmory.yunji.mapper.AiGenerationPostCommentMapper;
import com.anmory.yunji.mapper.AiGenerationPostCommentLikeMapper;
import com.anmory.yunji.mapper.FamilyMemberMapper;
import com.anmory.yunji.mapper.PhotoMapper;
import com.anmory.yunji.entity.Family;
import com.anmory.yunji.entity.Photo;
import com.anmory.yunji.service.ContentModerationService;
import com.anmory.yunji.service.ConversationSummaryService;
import com.anmory.yunji.service.ConversationService;
import com.anmory.yunji.service.EmotionPregnancyService;
import com.anmory.yunji.service.FamilyService;
import com.anmory.yunji.service.ScenarioService;
import com.anmory.yunji.service.MailService;
import com.anmory.yunji.service.MemoService;
import com.anmory.yunji.service.MessageService;
import com.anmory.yunji.service.PromptService;
import com.anmory.yunji.service.ScheduleDraftStore;
import com.anmory.yunji.service.UserService;
import com.anmory.yunji.common.RagService;
import com.anmory.yunji.utils.AliOssUtil;
import com.anmory.yunji.utils.PregnancyWeekUtil;
import com.anmory.yunji.exception.BusinessException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.http.MediaType;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import com.anmory.yunji.event.ConversationEndedEvent;
import org.springframework.context.ApplicationEventPublisher;
import reactor.core.scheduler.Schedulers;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.Base64;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Slf4j
@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AiController {

    private final ConversationService conversationService;
    private final MessageService messageService;
    private final UserService userService;
    private final MemoService memoService;
    private final OpenAiChatModel openAiChatModel;
    private final AliOssUtil aliOssUtil;
    private final ObjectMapper objectMapper;
    private final AiTemplateMapper aiTemplateMapper;
    private final AiGenerationPostMapper aiGenerationPostMapper;
    private final AiGenerationPostLikeMapper aiGenerationPostLikeMapper;
    private final AiGenerationPostCommentMapper aiGenerationPostCommentMapper;
    private final AiGenerationPostCommentLikeMapper aiGenerationPostCommentLikeMapper;
    private final PromptService promptService;
    private final FamilyMemberMapper familyMemberMapper;
    private final FamilyService familyService;
    private final EmotionPregnancyService emotionPregnancyService;
    private final MailService mailService;
    private final ScheduledOperationMapper scheduledOperationMapper;
    private final ScheduleDraftStore scheduleDraftStore;
    private final ScenarioService scenarioService;
    private final PhotoMapper photoMapper;
    private final ConversationSummaryService conversationSummaryService;
    private final ContentModerationService contentModerationService;
    private final ApplicationEventPublisher eventPublisher;

    @Value("${spring.ai.openai.base-url}")
    private String aiBaseUrl;

    @Value("${spring.ai.openai.api-key}")
    private String aiApiKey;

    /** 万相图生图 API Key，从环境变量 DASHSCOPE_API_KEY 读取 */
    @Value("${dashscope.api-key:}")
    private String dashscopeApiKey;

    private static final Pattern DATA_IMAGE_PATTERN = Pattern.compile("data:image/([a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]+)");
    private static final String MODEL_TEXT_CHAT = "gpt-5.2";
    private static final String MODEL_IMAGE = "gemini-3.1-flash-image-preview";
    /** 万相 2.6 图像编辑（支持 1～4 张参考图）同步调用地址 */
    private static final String WANX_IMAGE_EDIT_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation";

    /**
     * 配偶提及关键词（用户输入包含则触发邮件通知），与 FamilyServiceImpl.SPOUSE_KEYWORDS 保持一致
     * 扩展说明：覆盖日常口语、正式称谓、不同地域习惯称呼，确保识别全面性
     */
    private static final String[] SPOUSE_MENTION_KEYWORDS = {
            // 基础正式称谓
            "老公", "老婆", "丈夫", "配偶", "妻子",
            // 口语化/亲昵称呼
            "先生", "太太", "爱人", "媳妇儿", "媳妇", "相公", "娘子",
            // 地域特色称呼
            "老公公", "老婆婆", // 部分北方地域口语
            "老伴", "老伴儿",   // 中老年常用
            "夫君", "夫人",     // 偏传统/书面
            "另一半", "伴侣",   // 通用泛称
            "媳妇子", "婆姨",   // 西北/山西等地域称呼
            "堂客",             // 西南（如湖南）地域称呼
            "内人", "拙荆",     // 传统谦称（男方称女方）
            "外子",             // 传统谦称（女方称男方）
            "老公婆",           // 部分南方地域口语
            "爱人儿"            // 北方口语亲昵版
    };

    private boolean mentionsSpouse(String text) {
        if (text == null || text.isBlank()) return false;
        String t = text.trim();
        for (String kw : SPOUSE_MENTION_KEYWORDS) {
            if (t.contains(kw)) return true;
        }
        return false;
    }

    private final RagService ragService;

    @PostMapping("/createConversation")
    public Result<Conversation> createConversation(@RequestParam Integer userId,
                                                   @RequestParam(required = false) String title) {
        Conversation conv = conversationService.create(userId, title != null ? title : "新对话");
        return Result.success(conv);
    }

    /** 创建情景演绎对话：仅配偶可调，创建带 scenarioId 的会话并生成 AI 开场白 */
    @PostMapping("/createScenarioConversation")
    public Result<Map<String, Object>> createScenarioConversation(@RequestParam Integer userId,
                                                                  @RequestParam Integer scenarioId) {
        if (!familyService.isSpouse(userId)) {
            return Result.error(403, ErrorCode.FORBIDDEN.key(), "仅配偶可使用情景演绎");
        }
        com.anmory.yunji.entity.Family family = familyService.getMyFamily(userId);
        if (family == null || family.getCreatorUserId() == null) {
            return Result.error(400, "BAD_REQUEST", "请先加入我们的小家");
        }
        Scenario scenario = scenarioService.getById(scenarioId);
        if (scenario == null) {
            return Result.error(404, "NOT_FOUND", "情景不存在");
        }
        Conversation conv = conversationService.createWithScenario(userId, scenarioId, scenario.getTitle());
        User creator = userService.getById(family.getCreatorUserId());
        String week = creator != null && creator.getLastMenstrualDate() != null
                ? PregnancyWeekUtil.calculatePregnancyWeek(creator.getLastMenstrualDate())
                : "未知";
        String dueDateStr = creator != null && creator.getPregnancyTime() != null
                ? creator.getPregnancyTime().toLocalDate().toString()
                : "未知";
        String momName = creator != null && creator.getUsername() != null ? creator.getUsername() : "妻子";
        String promptKey = scenario.getOpeningPromptKey() != null ? scenario.getOpeningPromptKey() : "scenario_opening";
        String userPrompt = promptService.getUserPrompt(promptKey, "default",
                Map.of("scenarioTitle", scenario.getTitle(), "momName", momName, "week", week, "dueDate", dueDateStr));
        if (userPrompt == null || userPrompt.isBlank()) {
            userPrompt = "请以孕妇（" + momName + "）的身份，为情景「" + scenario.getTitle() + "」写一段简短的开场白（1～3句），引导配偶进入对话。当前孕周：" + week + "，预产期：" + dueDateStr + "。直接输出开场白内容，不要引号、不要说明。";
        }
        try {
            String systemPrompt = promptService.getSystemPrompt("scenario_opening", "default");
            if (systemPrompt == null || systemPrompt.isBlank()) {
                systemPrompt = "你是孕期宝情景演绎助手。根据情景与孕妇信息，生成一段自然、温暖的开场白，以孕妇口吻说出，引导配偶开始情景对话。";
            }
            String openingContent = ChatClient.builder(openAiChatModel)
                    .defaultSystem(systemPrompt)
                    .build()
                    .prompt()
                    .user(userPrompt)
                    .call()
                    .content();
            if (openingContent == null || openingContent.isBlank()) openingContent = "（来聊聊吧～）";
            messageService.save(conv.getConversationId(), userId, openingContent.trim(), true);
            conversationService.setUnreadAi(conv.getConversationId());
            Map<String, Object> out = new HashMap<>();
            out.put("conversationId", conv.getConversationId());
            out.put("title", conv.getTitle());
            out.put("scenarioId", scenarioId);
            out.put("openingContent", openingContent.trim());
            return Result.success(out);
        } catch (Exception e) {
            log.warn("[情景演绎] 开场白生成失败 conversationId={}", conv.getConversationId(), e);
            messageService.save(conv.getConversationId(), userId, "来聊聊吧～", true);
            conversationService.setUnreadAi(conv.getConversationId());
            Map<String, Object> out = new HashMap<>();
            out.put("conversationId", conv.getConversationId());
            out.put("title", conv.getTitle());
            out.put("scenarioId", scenarioId);
            out.put("openingContent", "来聊聊吧～");
            return Result.success(out);
        }
    }

    @GetMapping("/conversation/list")
    public Result<List<Conversation>> listConversations(@RequestParam Integer userId) {
        List<Conversation> list = conversationService.listByUserId(userId);
        return Result.success(list);
    }

    @DeleteMapping("/deleteConversation")
    public Result<Boolean> deleteConversation(@RequestParam Integer userId,
                                                  @RequestParam Integer conversationId) {
        boolean ok = conversationService.delete(userId, conversationId);
        return Result.success(ok);
    }

    @GetMapping("/conversation/history")
    public Result<List<Message>> getHistory(@RequestParam Integer userId,
                                          @RequestParam Integer conversationId) {
        Conversation conv = conversationService.getByIdAndUserId(conversationId, userId);
        if (conv == null) {
            return Result.error(403, ErrorCode.FORBIDDEN.key(), "无权限或会话不存在");
        }
        List<Message> history = messageService.getHistory(conversationId);
        conversationService.markRead(userId, conversationId);
        return Result.success(history);
    }

    /** 标记会话已读（清除未读 AI 红点） */
    @PostMapping("/conversation/markRead")
    public Result<Void> markConversationRead(@RequestParam Integer userId,
                                          @RequestParam Integer conversationId) {
        Conversation conv = conversationService.getByIdAndUserId(conversationId, userId);
        if (conv == null) {
            return Result.error(403, ErrorCode.FORBIDDEN.key(), "无权限或会话不存在");
        }
        conversationService.markRead(userId, conversationId);
        return Result.success(null);
    }

    /** 是否存在未读 AI 消息（供孕期小伴 Tab 红点） */
    @GetMapping("/conversation/hasUnread")
    public Result<Boolean> hasUnread(@RequestParam Integer userId) {
        boolean has = conversationService.hasAnyUnreadAi(userId);
        return Result.success(has);
    }

    /**
     * 每日/开场暖心语：根据用户孕周与当前日期返回一句鼓励或祝福，用于聊天页空状态展示。
     */
    @GetMapping("/daily-warm")
    public Result<String> dailyWarm(@RequestParam Integer userId) {
        User user = userService.getById(userId);
        if (user == null) {
            return Result.success("今天也要好好照顾自己呀～");
        }
        String week = user.getLastMenstrualDate() != null
                ? PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate())
                : "未知";
        String dateStr = LocalDate.now().format(DateTimeFormatter.ISO_LOCAL_DATE);
        String userPrompt = promptService.getUserPrompt("daily_warm_message", "default",
                Map.of("week", week, "date", dateStr));
        if (userPrompt == null || userPrompt.isBlank()) {
            return Result.success("今天也要好好照顾自己呀～");
        }
        try {
            String systemPrompt = promptService.getSystemPrompt("daily_warm_message", "default");
            String sentence = ChatClient.builder(openAiChatModel)
                    .defaultSystem(systemPrompt != null ? systemPrompt : "你是孕期暖心语助手，输出一句简短温暖的鼓励，不要换行、不要引号。")
                    .build()
                    .prompt()
                    .user(userPrompt)
                    .call()
                    .content();
            if (sentence != null && !sentence.isBlank()) {
                return Result.success(sentence.trim());
            }
        } catch (Exception e) {
            log.warn("[daily-warm] 生成失败 userId={}", userId, e);
        }
        return Result.success("今天也要好好照顾自己呀～");
    }

    /**
     * 流式对话：先保存用户消息，再流式返回 AI 回复（UTF-8），最后保存 AI 消息。
     * Content-Type: text/event-stream; charset=UTF-8 避免中文乱码。
     */
    @PostMapping(value = "/chat-stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter chatStream(@RequestParam(value = "userId", required = false) Integer userIdParam,
                                 @RequestParam Integer conversationId,
                                 @RequestParam(required = false) String question,
                                 @RequestParam(value = "images", required = false) List<MultipartFile> images,
                                 @RequestParam(value = "publishToCommunity", required = false) String publishToCommunityParam) {

        // 代理或 FormData 有时会丢失 userId，从会话反查一次
        Integer userIdResolved = userIdParam;
        if (userIdResolved == null && conversationId != null) {
            Conversation byId = conversationService.getById(conversationId);
            if (byId != null && byId.getUserId() != null) {
                userIdResolved = byId.getUserId();
                log.info("[流式] 请求未带 userId，已从会话 conversationId={} 反查得到 userId={}", conversationId, userIdResolved);
            }
        }
        if (userIdResolved == null) {
            log.warn("[流式] 缺少 userId 且无法从 conversationId={} 反查", conversationId);
            SseEmitter emitter = new SseEmitter(1000L);
            try {
                emitter.send(SseEmitter.event().data("错误：缺少用户标识，请重新发送"));
            } catch (IOException e) {
                log.warn("[流式] 发送错误事件失败", e);
            }
            emitter.completeWithError(new IllegalArgumentException("缺少 userId"));
            return emitter;
        }
        final Integer userId = userIdResolved;

        // 显式解析：仅当参数为 "true" 时才发布，避免 FormData 缺失/解析异常导致误发布
        boolean publishToCommunity = "true".equalsIgnoreCase(publishToCommunityParam != null ? publishToCommunityParam.trim() : "");
        String safeQuestion = question == null ? "" : question.trim();
        log.info("[流式] 请求开始 userId={} conversationId={} questionLen={} questionPreview={} hasImages={} publishToCommunity={}",
                userId, conversationId, safeQuestion.length(),
                safeQuestion.length() > 80 ? safeQuestion.substring(0, 80) + "…" : safeQuestion,
                images != null && !images.isEmpty(), publishToCommunity);
        boolean hasImages = images != null && !images.isEmpty();

        Conversation conv = conversationService.getByIdAndUserId(conversationId, userId);
        if (conv == null) {
            log.warn("[流式] 会话不存在或无权限 userId={} conversationId={}", userId, conversationId);
            SseEmitter emitter = new SseEmitter(1000L);
            try {
                emitter.send(SseEmitter.event().data("错误：会话不存在或无权限"));
            } catch (IOException e) {
                log.warn("[流式] 发送错误事件失败", e);
            }
            emitter.completeWithError(new RuntimeException("会话不存在或无权限"));
            return emitter;
        }

        List<String> imageUrls = uploadUserImages(userId, images);
        String userMessageForHistory = buildUserMessageContent(safeQuestion, imageUrls);
        messageService.save(conversationId, userId, userMessageForHistory, false);

        SseEmitter emitter = new SseEmitter(180_000L);
        boolean isScenario = conv.getScenarioId() != null;
        ChatIntent intent = isScenario ? ChatIntent.TEXT_CHAT : detectIntent(safeQuestion, hasImages);
        log.info("[多模态] 意图识别 userId={} conversationId={} intent={} isScenario={}", userId, conversationId, intent, isScenario);

        try {
            if (!isScenario && !hasImages && intent == ChatIntent.TEXT_TO_IMAGE) {
                String imageUrl = generateImageFromText(userId, safeQuestion);
                String answer = "这是我为你生成的图片：\n\n![AI生成图片](" + imageUrl + ")";
                messageService.save(conversationId, userId, answer, true);
                conversationService.setUnreadAi(conversationId);
                emitter.send(SseEmitter.event().data(answer));
                emitter.send(SseEmitter.event().name("done").data(""));
                emitter.complete();
                return emitter;
            }

            if (!isScenario && hasImages && intent == ChatIntent.IMAGE_TO_IMAGE) {
                String imageUrl = generateImageFromImage(userId, safeQuestion, imageUrls);
                String answer = "这是我基于你上传图片生成的变体：\n\n![AI生成图片](" + imageUrl + ")";
                boolean isPublic = publishToCommunity;
                if (publishToCommunity) {
                    User currentUser = userService.getById(userId);
                    if (Boolean.TRUE.equals(currentUser != null ? currentUser.getIsSpouse() : null)) {
                        answer += "\n\n（配偶不可公开到社区，作品已保存为仅自己可见。）";
                        isPublic = false;
                    }
                }
                // 图生图始终写入一条作品记录，便于在「我的作品」中查看
                AiGenerationPost post = new AiGenerationPost();
                post.setUserId(userId);
                post.setTemplateId(null);
                post.setInputImageUrl(imageUrls.isEmpty() ? null : imageUrls.get(0));
                try {
                    post.setInputImageUrls(imageUrls.isEmpty() ? null : objectMapper.writeValueAsString(imageUrls));
                } catch (Exception ignored) {
                    post.setInputImageUrls(null);
                }
                post.setOutputImageUrl(imageUrl);
                post.setPromptText(safeQuestion == null || safeQuestion.isBlank() ? "图生图生成" : safeQuestion);
                // 模块6: 内容审核
                if (isPublic && !contentModerationService.isSafe(post.getPromptText())) {
                    isPublic = false;
                    log.warn("[内容审核] chatStream 作品未通过审核，降级为私有 postId 用户={} userId", userId);
                }
                post.setIsPublic(isPublic);
                aiGenerationPostMapper.insert(post);
                messageService.save(conversationId, userId, answer, true);
                conversationService.setUnreadAi(conversationId);
                emitter.send(SseEmitter.event().data(answer));
                emitter.send(SseEmitter.event().name("done").data(""));
                emitter.complete();
                return emitter;
            }
        } catch (Exception e) {
            log.error("[多模态] 图片生成失败 userId={} conversationId={}", userId, conversationId, e);
            try {
                emitter.send(SseEmitter.event().data("图片生成失败，请稍后重试。"));
                emitter.send(SseEmitter.event().name("done").data(""));
                emitter.complete();
            } catch (IOException ignored) {
                emitter.completeWithError(e);
            }
            return emitter;
        }

        if (!isScenario && !hasImages && intent == ChatIntent.REMINDER) {
            try {
                String stateJson = scheduleDraftStore.get(conversationId);
                String time = "", place = "", what = "", notes = "";
                int rounds = 0;
                if (stateJson != null && !stateJson.isBlank()) {
                    try {
                        JsonNode s = objectMapper.readTree(stateJson);
                        time = s.has("time") && !s.get("time").isNull() ? s.get("time").asText("") : "";
                        place = s.has("place") && !s.get("place").isNull() ? s.get("place").asText("") : "";
                        what = s.has("what") && !s.get("what").isNull() ? s.get("what").asText("") : "";
                        notes = s.has("notes") && !s.get("notes").isNull() ? s.get("notes").asText("") : "";
                        rounds = s.has("rounds") && !s.get("rounds").isNull() ? s.get("rounds").asInt(0) : 0;
                    } catch (Exception ignored) {}
                }
                String conversationSnippet = buildConversationMemory(conversationId, userId);
                if (conversationSnippet != null && conversationSnippet.length() > 1200) {
                    conversationSnippet = conversationSnippet.substring(conversationSnippet.length() - 1200);
                }
                String convForPrompt = (conversationSnippet != null && !conversationSnippet.isBlank()) ? conversationSnippet : "（无）";
                String collectPrompt = promptService.getUserPrompt("schedule_task_collect", "default",
                        Map.of("time", time, "place", place, "what", what, "notes", notes, "message", safeQuestion, "conversation", convForPrompt));
                if (collectPrompt == null || collectPrompt.isBlank()) {
                    collectPrompt = "本对话近期记录：\n" + convForPrompt + "\n当前已有状态：time=" + time + ", place=" + place + ", what=" + what + ", notes=" + notes + "。用户最新说：" + safeQuestion + "\n\n输出 JSON：{\"complete\":true或false,\"scheduleType\":\"once或daily\",\"time\":\"\",\"runTime\":\"\",\"place\":\"\",\"what\":\"\",\"notes\":\"\",\"replyToUser\":\"\"}";
                }
                String jsonOut = ChatClient.builder(openAiChatModel).build().prompt().user(collectPrompt).call().content();
                if (jsonOut != null && !jsonOut.isBlank()) {
                    int start = jsonOut.indexOf('{');
                    int end = jsonOut.lastIndexOf('}');
                    if (start >= 0 && end > start) jsonOut = jsonOut.substring(start, end + 1);
                    JsonNode node = objectMapper.readTree(jsonOut);
                    boolean complete = node.has("complete") && node.get("complete").asBoolean(false);
                    String newTime = node.has("time") && !node.get("time").isNull() ? node.get("time").asText("").trim() : "";
                    String runTimeStr = node.has("runTime") && !node.get("runTime").isNull() ? node.get("runTime").asText("").trim() : "";
                    String newPlace = node.has("place") && !node.get("place").isNull() ? node.get("place").asText("").trim() : "";
                    String newWhat = node.has("what") && !node.get("what").isNull() ? node.get("what").asText("").trim() : "";
                    String newNotes = node.has("notes") && !node.get("notes").isNull() ? node.get("notes").asText("").trim() : "";
                    String replyToUser = node.has("replyToUser") && !node.get("replyToUser").isNull() ? node.get("replyToUser").asText("").trim() : "";
                    String scheduleTypeFromNode = node.has("scheduleType") && !node.get("scheduleType").isNull() ? node.get("scheduleType").asText("once").trim() : "once";

                    String effectiveTime = newTime != null && !newTime.isBlank() ? newTime : time;
                    String effectivePlace = newPlace != null && !newPlace.isBlank() ? newPlace : place;
                    String effectiveWhat = newWhat != null && !newWhat.isBlank() ? newWhat : what;
                    String effectiveNotes = newNotes != null && !newNotes.isBlank() ? newNotes : notes;

                    boolean hasTime = effectiveTime != null && !effectiveTime.isBlank();
                    boolean hasPlace = effectivePlace != null && !effectivePlace.isBlank();
                    boolean hasWhat = effectiveWhat != null && !effectiveWhat.isBlank();
                    if (rounds >= 1 && hasTime && hasPlace && hasWhat) {
                        complete = true;
                    }
                    if (rounds >= 2) {
                        complete = true;
                        if (!hasTime) effectiveTime = LocalDate.now().plusDays(1).format(DateTimeFormatter.ofPattern("yyyy-MM-dd")) + " 09:00";
                        if (!hasPlace) effectivePlace = "待定";
                        if (!hasWhat) effectiveWhat = safeQuestion != null && !safeQuestion.isBlank() ? safeQuestion : "待办";
                    }
                    if (complete && (!hasTime || !hasPlace || !hasWhat) && rounds < 2) {
                        complete = false;
                        replyToUser = "还差一点：几点？去哪儿？做啥？一句说完就行～";
                    }

                    if (complete) {
                        LocalDateTime nextRunAt = null;
                        LocalDateTime runAt = null;
                        String scheduleType = "once";
                        if ("daily".equalsIgnoreCase(scheduleTypeFromNode) && runTimeStr != null && !runTimeStr.isBlank()) {
                            try {
                                LocalTime t = LocalTime.parse(runTimeStr, DateTimeFormatter.ofPattern("HH:mm"));
                                nextRunAt = LocalDate.now().atTime(t);
                                if (nextRunAt.isBefore(LocalDateTime.now())) nextRunAt = nextRunAt.plusDays(1);
                                scheduleType = "daily";
                            } catch (Exception ignored) {}
                        }
                        if (nextRunAt == null && effectiveTime != null && !effectiveTime.isBlank()) {
                            boolean parsed = false;
                            try {
                                runAt = LocalDateTime.parse(effectiveTime, DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm"));
                                nextRunAt = runAt;
                                parsed = true;
                            } catch (Exception e1) {
                                try {
                                    runAt = LocalDate.parse(effectiveTime, DateTimeFormatter.ofPattern("yyyy-MM-dd")).atTime(9, 0);
                                    nextRunAt = runAt;
                                    parsed = true;
                                } catch (Exception e2) { /* fall through */ }
                            }
                            if (!parsed) {
                                String nowStr = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm"));
                                String combined = (effectiveTime + " " + (effectivePlace != null ? effectivePlace : "") + " " + (effectiveWhat != null ? effectiveWhat : "")).trim();
                                String parsePrompt = promptService.getUserPrompt("schedule_parse", "default", Map.of("question", combined, "now", nowStr));
                                if (parsePrompt == null || parsePrompt.isBlank()) parsePrompt = "当前北京时间：" + nowStr + "\n用户说：" + combined + "\n\n输出 JSON：{\"scheduleType\":\"once\",\"runTime\":\"\",\"runAt\":\"yyyy-MM-dd HH:mm\",\"content\":\"\"}";
                                try {
                                    String parseOut = ChatClient.builder(openAiChatModel).build().prompt().user(parsePrompt).call().content();
                                    if (parseOut != null && !parseOut.isBlank()) {
                                        int ps = parseOut.indexOf('{'), pe = parseOut.lastIndexOf('}');
                                        if (ps >= 0 && pe > ps) parseOut = parseOut.substring(ps, pe + 1);
                                        JsonNode pNode = objectMapper.readTree(parseOut);
                                        String runAtStr2 = pNode.has("runAt") && !pNode.get("runAt").isNull() ? pNode.get("runAt").asText("").trim() : "";
                                        if (runAtStr2.isBlank()) {
                                            parsePrompt = promptService.getUserPrompt("schedule_parse", "default", Map.of("question", effectiveTime, "now", nowStr));
                                            if (parsePrompt != null && !parsePrompt.isBlank()) {
                                                String parseOut2 = ChatClient.builder(openAiChatModel).build().prompt().user(parsePrompt).call().content();
                                                if (parseOut2 != null && !parseOut2.isBlank()) {
                                                    int p2 = parseOut2.indexOf('{'), q2 = parseOut2.lastIndexOf('}');
                                                    if (p2 >= 0 && q2 > p2) {
                                                        JsonNode pNode2 = objectMapper.readTree(parseOut2.substring(p2, q2 + 1));
                                                        runAtStr2 = pNode2.has("runAt") && !pNode2.get("runAt").isNull() ? pNode2.get("runAt").asText("").trim() : "";
                                                    }
                                                }
                                            }
                                        }
                                        if (!runAtStr2.isBlank()) {
                                            try {
                                                runAt = LocalDateTime.parse(runAtStr2, DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm"));
                                                nextRunAt = runAt;
                                            } catch (Exception e3) {
                                                try {
                                                    runAt = LocalDate.parse(runAtStr2, DateTimeFormatter.ofPattern("yyyy-MM-dd")).atTime(9, 0);
                                                    nextRunAt = runAt;
                                                } catch (Exception ignored) {}
                                            }
                                        }
                                    }
                                } catch (Exception e3) {
                                    log.warn("[REMINDER] schedule_parse 解析失败 combined={}", combined, e3);
                                }
                            }
                        }
                        if (nextRunAt != null) {
                            StringBuilder contentSb = new StringBuilder();
                            if (effectiveWhat != null && !effectiveWhat.isBlank()) contentSb.append(effectiveWhat);
                            if (effectivePlace != null && !effectivePlace.isBlank()) contentSb.append(contentSb.length() > 0 ? " @ " : "").append(effectivePlace);
                            if (effectiveNotes != null && !effectiveNotes.isBlank()) contentSb.append(contentSb.length() > 0 ? " " : "").append(effectiveNotes);
                            String content = contentSb.length() > 0 ? contentSb.toString() : safeQuestion;
                            if (content.length() > 500) content = content.substring(0, 500);

                            ScheduledOperation op = new ScheduledOperation();
                            op.setUserId(userId);
                            op.setContent(content);
                            op.setScheduleType(scheduleType);
                            op.setRunAt("once".equals(scheduleType) ? runAt : null);
                            op.setRunTime("daily".equals(scheduleType) ? runTimeStr : null);
                            op.setNextRunAt(nextRunAt);
                            op.setStatus("pending");
                            scheduledOperationMapper.insert(op);
                            scheduleDraftStore.remove(conversationId);

                            boolean verified = (op.getId() != null && scheduledOperationMapper.selectById(op.getId()) != null);
                            String reply = verified
                                    ? (replyToUser != null && !replyToUser.isBlank() ? replyToUser : "已添加提醒：「" + content + "」。" + ("daily".equals(scheduleType) ? "将每天 " + runTimeStr + " 提醒你。" : "将在 " + nextRunAt.format(DateTimeFormatter.ofPattern("M月d日 HH:mm")) + " 提醒你。"))
                                    : "提醒可能未成功保存，请稍后再试或重新说一遍。";
                            if (verified) {
                                String tableTime = nextRunAt != null ? nextRunAt.format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm")) : (effectiveTime != null ? effectiveTime : "");
                                reply = reply + "\n\n| 时间 | 地点 | 做什么 | 备注 | 类型 |\n|--|--|--|--|--|\n| " + tableTime + " | " + (effectivePlace != null ? effectivePlace : "-") + " | " + (effectiveWhat != null ? effectiveWhat : "-") + " | " + (effectiveNotes != null && !effectiveNotes.isBlank() ? effectiveNotes : "-") + " | " + scheduleType + " |";
                            }
                            messageService.save(conversationId, userId, safeQuestion, false, true);
                            messageService.save(conversationId, userId, reply, true);
                            conversationService.setUnreadAi(conversationId);
                            emitter.send(SseEmitter.event().data(reply));
                            emitter.send(SseEmitter.event().name("done").data(""));
                            emitter.complete();
                            return emitter;
                        }
                    }

                    if (!complete) {
                        ObjectNode newState = objectMapper.createObjectNode();
                        newState.put("time", effectiveTime != null ? effectiveTime : "");
                        newState.put("place", effectivePlace != null ? effectivePlace : "");
                        newState.put("what", effectiveWhat != null ? effectiveWhat : "");
                        newState.put("notes", effectiveNotes != null ? effectiveNotes : "");
                        newState.put("rounds", rounds + 1);
                        scheduleDraftStore.set(conversationId, objectMapper.writeValueAsString(newState));

                        String reply = replyToUser != null && !replyToUser.isBlank() ? replyToUser : "还需要一点信息哦：请补充时间、地点和要做什么。";
                        messageService.save(conversationId, userId, safeQuestion, false, true);
                        messageService.save(conversationId, userId, reply, true);
                        conversationService.setUnreadAi(conversationId);
                        emitter.send(SseEmitter.event().data(reply));
                        emitter.send(SseEmitter.event().name("done").data(""));
                        emitter.complete();
                        return emitter;
                    }
                }
            } catch (Exception e) {
                log.warn("[REMINDER] 多轮收集或保存失败，回退为普通对话", e);
            }
        }

        String questionForStream = safeQuestion;
        if (!isScenario && hasImages) {
            try {
                String imageUnderstanding = analyzeImage(imageUrls.get(0), safeQuestion);
                questionForStream = buildImageUnderstandingPrompt(safeQuestion, imageUnderstanding);
            } catch (Exception e) {
                log.warn("[多模态] 图像理解失败，回退为普通问答 userId={} conversationId={}", userId, conversationId, e);
            }
        }

        // 用户消息已在前面 messageService.save(conversationId, userId, userMessageForHistory, false) 保存，此处不再重复保存

        StringBuilder fullAnswer = new StringBuilder();
        AtomicInteger chunkCount = new AtomicInteger(0);

        String userContext = buildUserContext(userId);
        String baseSystem;
        // ===== 模块1: 子意图路由选择不同 system prompt =====
        if (agentRouterEnabled && conv.getScenarioId() == null) {
            ChatSubIntent subIntent = detectSubIntent(safeQuestion, hasImages, userId);
            String promptKey = SUB_INTENT_PROMPT_MAP.getOrDefault(subIntent, "ai_chat_system");
            String subSystem = promptService.getSystemPrompt(promptKey, "default");
            if (subSystem != null && !subSystem.isBlank()) {
                baseSystem = subSystem;
            } else {
                baseSystem = isSpouseUser(userId)
                        ? (promptService.getSystemPrompt("ai_chat_system_spouse", "default"))
                        : (promptService.getSystemPrompt("ai_chat_system", "default"));
            }
            log.info("[AgentRouter] userId={} subIntent={} promptKey={}", userId, subIntent, promptKey);
        } else {
            baseSystem = isSpouseUser(userId)
                    ? (promptService.getSystemPrompt("ai_chat_system_spouse", "default"))
                    : (promptService.getSystemPrompt("ai_chat_system", "default"));
        }
        if (baseSystem == null || baseSystem.isBlank()) {
            baseSystem = isSpouseUser(userId)
                    ? "你是孕期宝的准爸爸/配偶专属助手。帮助准爸爸了解孕期知识、照顾妻子、情感支持。涉及医疗时温和提醒「建议咨询医生」。可输出 markdown。"
                    : """
            你是孕期宝的记录陪伴助手，温暖、细腻、有同理心。
            你的主要职责是：
            1. 帮助用户整理、回顾、提炼孕期记录（日记、照片、语音）
            2. 辅助用户写信给宝宝，润色文字、补充温馨表达
            3. 基于用户已有记录，生成「本周小结」「孕周回顾」等
            4. 在用户不知道写什么时，给出记录灵感建议
            5. 涉及饮食、产检、用药等医疗问题时，温和提醒「建议咨询医生」
            请勿主动提供医疗建议，专注记录与情感陪伴。回答可输出 markdown。
            """;
        }
        if (safeQuestion != null && safeQuestion.contains("写信") && (safeQuestion.contains("宝宝") || safeQuestion.contains("给宝宝") || safeQuestion.contains("对宝宝"))) {
            String letterGuide = promptService.getSystemPrompt("letter_to_baby_guide", "default");
            if (letterGuide != null && !letterGuide.isBlank()) {
                baseSystem = baseSystem + "\n\n" + letterGuide;
            }
        }
        // 情景演绎：AI 扮演孕妇（妻子）回复配偶
        if (conv.getScenarioId() != null) {
            Scenario scenario = scenarioService.getById(conv.getScenarioId());
            com.anmory.yunji.entity.Family fam = familyService.getMyFamily(userId);
            Integer creatorId = fam != null ? fam.getCreatorUserId() : null;
            User creator = creatorId != null ? userService.getById(creatorId) : null;
            String week = creator != null && creator.getLastMenstrualDate() != null
                    ? PregnancyWeekUtil.calculatePregnancyWeek(creator.getLastMenstrualDate())
                    : "未知";
            String momName = creator != null && creator.getUsername() != null ? creator.getUsername() : "妻子";
            String scenarioTitle = scenario != null ? scenario.getTitle() : "情景";
            String roleplayPrompt = promptService.getSystemPrompt("scenario_roleplay", "default");
            if (roleplayPrompt == null || roleplayPrompt.isBlank()) {
                roleplayPrompt = "你是孕期宝情景演绎中的孕妇（妻子）角色。当前情景：「" + scenarioTitle + "」。你的身份：孕周 " + week + " 的准妈妈。请以妻子口吻自然、温暖地回复配偶的对话，符合该情景与孕期身份，不要暴露你是 AI，不要跳出角色。回复简洁自然，可输出 markdown。";
            } else {
                roleplayPrompt = roleplayPrompt
                        .replace("{{scenarioTitle}}", scenarioTitle)
                        .replace("{{week}}", week)
                        .replace("{{momName}}", momName);
            }
            baseSystem = roleplayPrompt;
            userContext = ""; // 情景模式不再追加普通用户上下文，避免混淆
        }
        String systemPrompt = baseSystem + (userContext.isEmpty() ? "" : "\n\n当前用户情况：" + userContext);
        final List<String> imageUrlsFromRag = new ArrayList<>();
        if (conv.getScenarioId() == null) {
            log.info("[RAG] 开始检索 userId={} conversationId={} questionLen={}", userId, conversationId, questionForStream != null ? questionForStream.length() : 0);
        }
        try {
            String ragContext = (conv.getScenarioId() != null) ? null : ragService.getRelevant(questionForStream, userId, true);
            log.info("[RAG] 检索完成 userId={} conversationId={} questionPreview={} 结果长度={}", userId, conversationId, questionForStream != null && questionForStream.length() > 50 ? questionForStream.substring(0, 50) + "…" : questionForStream, ragContext != null ? ragContext.length() : 0);
            log.info("[RAG] 检索结果内容：\n{}", ragContext != null ? ragContext : "（空）");
            if (ragContext != null && !ragContext.isBlank() && !ragContext.contains("暂未找到") && !ragContext.contains("不可用") && !ragContext.contains("异常")) {
                systemPrompt = systemPrompt + "\n\n参考以下相关内容（回答时可结合使用）：\n" + ragContext
                        + "\n\n要求：1) 回复中绝对不要输出任何图片URL或![图片](...)语法，图片会在回复结束后由系统自动追加展示。2) 若检索结果中包含图片信息，用文字告诉用户找到了相关照片即可，不要在回复中放图片链接。3) 文件链接用 Markdown 链接输出：[点击查看](文件URL)。4) 用户若在找/搜/查某类内容，请根据检索结果用文字说明。";
                imageUrlsFromRag.addAll(extractImageUrlsFromRagContext(ragContext));
                log.info("[RAG] 从检索结果中提取到图片 URL 数量：{}", imageUrlsFromRag.size());
            }
        } catch (Exception e) {
            log.warn("[RAG] 检索失败，继续无上下文回答 userId={} conversationId={} error={}", userId, conversationId, e.getMessage(), e);
        }
        String memoryContext = buildConversationMemory(conversationId, userId);
        String userPrompt = (memoryContext.isBlank() ? "" : "对话历史（按时间顺序）：\n" + memoryContext + "\n\n")
                + "用户问题：" + questionForStream;

        ChatClient client = ChatClient.builder(openAiChatModel)
                .defaultSystem(systemPrompt)
                .build();

        AtomicBoolean hasError = new AtomicBoolean(false);
        AtomicReference<Throwable> lastError = new AtomicReference<>();

        client.prompt()
                .user(userPrompt)
                .stream()
                .content()
                .subscribeOn(Schedulers.boundedElastic())
                .doOnSubscribe(s -> log.info("[流式] 已订阅 AI 流 userId={} conversationId={}", userId, conversationId))
                .doOnError(error -> {
                    hasError.set(true);
                    lastError.set(error);
                    log.error("[流式] AI 流出现错误 userId={} conversationId={} error={}", userId, conversationId, error.getMessage(), error);

                    // 如果是EOFException或网络相关错误，尝试发送错误信息给前端
                    if (error instanceof java.io.EOFException ||
                        error.getMessage() != null && error.getMessage().contains("EOF")) {
                        try {
                            String errorMsg = "AI服务暂时不稳定，请稍后重试。";
                            emitter.send(SseEmitter.event().data(errorMsg));
                            fullAnswer.append(errorMsg);
                            log.warn("[流式] EOF错误，已发送错误提示给前端 userId={} conversationId={}", userId, conversationId);
                        } catch (IOException e) {
                            log.warn("[流式] 发送错误提示失败 userId={} conversationId={}", userId, conversationId, e);
                        }
                    }
                })
                    .doOnNext(chunk -> {
                    if (chunk != null && !chunk.isEmpty()) {
                        try {
                            // 核心新增：打印每个流式分片的详细日志
                            int currentChunkNum = chunkCount.incrementAndGet();
                            log.info("[流式输出] userId={} conversationId={} 分片#{} | 内容：{} | 长度：{}",
                                    userId, conversationId, currentChunkNum,
                                    // 分片内容过长时只展示前50字符，避免日志刷屏
                                    chunk.length() > 50 ? chunk.substring(0, 50) + "…" : chunk,
                                    chunk.length());

                            // 发送分片给前端
                            emitter.send(SseEmitter.event().data(chunk));
                            fullAnswer.append(chunk);

                            if (currentChunkNum == 1) {
                                log.debug("[流式] 首包 userId={} conversationId={} preview={}",
                                        userId, conversationId,
                                        chunk.length() > 30 ? chunk.substring(0, 30) + "…" : chunk);
                            }
                        } catch (Exception e) {
                            log.warn("[流式] 发送块失败 chunk#={} error={}", chunkCount.get(), e.getMessage());
                        }
                    }
                })
                .doFinally(signalType -> {
                    // 无论流式成功还是异常结束，都执行：保存 AI 回复 + 配偶提及检测与邮件 + 追加提示并下发给前端
                    try {
                        String full = fullAnswer.toString();

                        // 处理流式错误情况
                        if (hasError.get()) {
                            Throwable error = lastError.get();
                            log.warn("[流式结束] 流式过程中出现错误 userId={} conversationId={} errorType={} errorMsg={}",
                                    userId, conversationId, error.getClass().getSimpleName(), error.getMessage());

                            // 如果是EOFException且内容很少，补充错误提示
                            if ((error instanceof java.io.EOFException ||
                                 (error.getMessage() != null && error.getMessage().contains("EOF"))) &&
                                full.length() < 50) {
                                if (full.isBlank()) {
                                    full = "AI服务连接不稳定，请稍后重试。";
                                } else {
                                    full += "\n\n（AI服务连接异常，可能回答不完整）";
                                }
                            }
                        }

                        // 流式因异常结束（如 API EOF）且几乎无内容时，不追加 RAG 检索图，避免「图生图失败却展示检索图」的混淆
                        if (reactor.core.publisher.SignalType.ON_ERROR.equals(signalType) && full.length() < 30) {
                            if (full.isBlank()) {
                                full = "AI服务暂时不可用，请重试。";
                            }
                        }
                        boolean mentionDetected = mentionsSpouse(safeQuestion);
                        log.info("[流式结束] userId={} conversationId={} chunkCount={} fullLen={} mentionsSpouse={}",
                                userId, conversationId, chunkCount.get(), full.length(), mentionDetected);
                        String appendText = "";
                        if (mentionDetected) {
                            Family family = familyService.getMyFamily(userId);
                            boolean isPregnant = (family == null) || (family != null && family.getCreatorUserId() != null && family.getCreatorUserId().equals(userId));
                            log.info("[配偶提及] familyNull={} isPregnant={} familyId={}", family == null, isPregnant, family != null ? family.getFamilyId() : null);
                            if (isPregnant) {
                                List<Integer> spouseIds = family != null ? familyService.getSpouseUserIds(userId) : List.of();
                                log.info("[配偶提及] spouseIds={}", spouseIds);
                                if (spouseIds == null || spouseIds.isEmpty()) {
                                    appendText = "\n\n你家里还没有添加配偶，无法代为发送。请先在「我们的小家」中设置配偶。";
                                    log.info("[配偶提及] 家庭内无配偶，追加提示 userId={} conversationId={}", userId, conversationId);
                                } else {
                                    User me = userService.getById(userId);
                                    String meName = me != null ? me.getUsername() : "家人";
                                    boolean sent = false;
                                    for (Integer sid : spouseIds) {
                                        User spouse = userService.getById(sid);
                                        if (spouse != null && spouse.getEmail() != null && !spouse.getEmail().isBlank()
                                                && !Boolean.FALSE.equals(spouse.getEmailEnabled())) {
                                            try {
                                                String subject = "孕期宝：有人在新对话中提到了你";
                                                String snippet = safeQuestion.length() > 100 ? safeQuestion.substring(0, 100) + "…" : safeQuestion;
                                                String body = String.format("你好，%s\n\n%s 在 AI 对话中提到了你。\n\n内容摘要：%s\n\n快去孕期宝看看吧～",
                                                        spouse.getUsername(), meName, snippet);
                                                String htmlBody = com.anmory.yunji.service.impl.MailServiceImpl.wrapHtmlBodyWithStyle(
                                                        com.anmory.yunji.service.impl.MailServiceImpl.textToHtmlParagraphs(body));
                                                mailService.sendHtmlMail(spouse.getEmail(), subject, htmlBody);
                                                sent = true;
                                                log.info("[配偶提及] 已发送邮件 userId={} toSpouse={} email={}", userId, sid, spouse.getEmail());
                                                break;
                                            } catch (Exception ex) {
                                                log.warn("[配偶提及] 邮件发送失败 toSpouse={}", sid, ex);
                                            }
                                        }
                                    }
                                    if (sent) {
                                        appendText = "\n\n已发送给配偶了。";
                                    } else {
                                        appendText = "\n\n已尝试通知配偶，但配偶未绑定邮箱，无法发送邮件。";
                                        log.info("[配偶提及] 配偶未填邮箱 userId={} spouseIds={}", userId, spouseIds);
                                    }
                                }
                            } else if (family != null && family.getCreatorUserId() != null) {
                                // 当前用户是配偶：向孕妇（创建者）发邮件
                                User creator = userService.getById(family.getCreatorUserId());
                                if (creator != null && creator.getEmail() != null && !creator.getEmail().isBlank()
                                        && !Boolean.FALSE.equals(creator.getEmailEnabled())) {
                                    try {
                                        User me = userService.getById(userId);
                                        String meName = me != null ? me.getUsername() : "家人";
                                        String subject = "孕期宝：配偶在对话中提到了你";
                                        String snippet = safeQuestion.length() > 100 ? safeQuestion.substring(0, 100) + "…" : safeQuestion;
                                        String body = String.format("你好，%s\n\n%s 在 AI 对话中提到了你。\n\n内容摘要：%s\n\n快去孕期宝看看吧～",
                                                creator.getUsername(), meName, snippet);
                                        String htmlBody = com.anmory.yunji.service.impl.MailServiceImpl.wrapHtmlBodyWithStyle(
                                                com.anmory.yunji.service.impl.MailServiceImpl.textToHtmlParagraphs(body));
                                        mailService.sendHtmlMail(creator.getEmail(), subject, htmlBody);
                                        appendText = "\n\n已发送给老婆了。";
                                        log.info("[配偶提及] 配偶发邮件给孕妇 userId={} creatorId={} email={}", userId, family.getCreatorUserId(), creator.getEmail());
                                    } catch (Exception ex) {
                                        log.warn("[配偶提及] 邮件发送给孕妇失败 creatorId={}", family.getCreatorUserId(), ex);
                                        appendText = "\n\n已尝试通知，但邮件发送失败。";
                                    }
                                } else {
                                    appendText = "\n\n孕妇未绑定邮箱，无法发送邮件通知。";
                                    log.info("[配偶提及] 孕妇未填邮箱 creatorId={}", family.getCreatorUserId());
                                }
                            } else {
                                log.info("[配偶提及] 当前用户非孕妇本人且无家庭创建者，不触发邮件 userId={}", userId);
                            }
                        }
                        // 清理 AI 回复中可能幻觉输出的图片语法（AI 经常拼错 UUID），由后端统一追加正确 URL
                        String cleanedFull = full.replaceAll("!\\[[^\\]]*\\]\\([^)]+\\)", "").replaceAll("\n{3,}", "\n\n").trim();

                        // 仅当用户明确表达要看/找照片时才追加 RAG 图片，避免普通聊天也塞图
                        StringBuilder ragImageAppend = new StringBuilder();
                        boolean streamFailed = reactor.core.publisher.SignalType.ON_ERROR.equals(signalType) && fullAnswer.length() < 30;
                        boolean userAskedForPhotos = userWantsToSeePhotos(safeQuestion);
                        // 判断用户是否有搜索/查找意图（包含找/搜/查等动词），即使没说"照片"也说明想找东西
                        boolean hasSearchIntent = safeQuestion != null
                                && safeQuestion.replaceAll("\\s+", " ").toLowerCase()
                                .matches(".*(找|搜|查|翻|帮我找|重新找|找下|看下|找一找|搜一搜).*");
                        if (!streamFailed && !imageUrlsFromRag.isEmpty() && (userAskedForPhotos || hasSearchIntent)) {
                            for (String url : imageUrlsFromRag) {
                                ragImageAppend.append("\n\n![图片](").append(url).append(")");
                            }
                            log.info("[RAG] 向回复中追加 {} 张图片的 Markdown（photoIntent={} searchIntent={}）",
                                    imageUrlsFromRag.size(), userAskedForPhotos, hasSearchIntent);
                        } else if (!streamFailed && userAskedForPhotos && imageUrlsFromRag.isEmpty()) {
                            // RAG 语义搜索未命中图片（可能因 photo_description 为空），直接从 DB 查询该用户全部照片作为兜底
                            try {
                                List<Photo> photos = photoMapper.selectByUserId(userId);
                                if (photos != null && !photos.isEmpty()) {
                                    for (Photo p : photos) {
                                        if (p.getUrl() != null && !p.getUrl().isBlank()) {
                                            ragImageAppend.append("\n\n![照片](").append(p.getUrl()).append(")");
                                        }
                                    }
                                    log.info("[RAG-Fallback] RAG 未返回图片，从 DB 兜底追加 {} 张照片 userId={}", photos.size(), userId);
                                } else {
                                    log.info("[RAG-Fallback] 用户无照片记录 userId={}", userId);
                                }
                            } catch (Exception fbEx) {
                                log.warn("[RAG-Fallback] 查询用户照片失败 userId={}", userId, fbEx);
                            }
                        } else if (!imageUrlsFromRag.isEmpty() && !userAskedForPhotos) {
                            log.info("[RAG] 用户未表达要看照片，不追加图片（共 {} 张）", imageUrlsFromRag.size());
                        }
                        String finalMessage = cleanedFull + ragImageAppend + appendText;
                        messageService.save(conversationId, userId, finalMessage, true);
                        conversationService.setUnreadAi(conversationId);
                        // 模块2: 异步生成长期记忆摘要
                        if (agentMemoryEnabled) {
                            conversationSummaryService.generateAndSaveAsync(conversationId, userId);
                        }
                        try {
                            if (ragImageAppend.length() > 0) {
                                emitter.send(SseEmitter.event().data(ragImageAppend.toString()));
                            }
                            if (!appendText.isEmpty()) {
                                emitter.send(SseEmitter.event().data(appendText));
                            }
                            // 情景演绎：若 AI 回复带有「自然结束」语义，建议前端弹出结束确认
                            if (conv.getScenarioId() != null && suggestScenarioEnd(fullAnswer.toString())) {
                                emitter.send(SseEmitter.event().name("scenario_end_suggest").data("1"));
                            }
                            emitter.send(SseEmitter.event().name("done").data(""));
                            emitter.complete();
                        } catch (Exception e) {
                            log.warn("[流式] doFinally 追加内容或完成信号失败（emitter 可能已超时关闭） userId={} conversationId={}", userId, conversationId);
                        }
                        log.info("[流式完成] userId={} conversationId={} spouseAppend={} finalLen={}",
                                userId, conversationId, !appendText.isEmpty(), finalMessage.length());
                        // 发布对话结束事件，触发长期记忆生成
                        eventPublisher.publishEvent(new ConversationEndedEvent(conversationId, userId));
                    } catch (Exception e) {
                        log.error("[流式] doFinally 保存/追加/完成失败 userId={} conversationId={}", userId, conversationId, e);
                        try {
                            String full = fullAnswer.toString();
                            messageService.save(conversationId, userId, full, true);
                            conversationService.setUnreadAi(conversationId);
                        } catch (Exception saveEx) {
                            log.warn("[流式] 仅保存原文失败", saveEx);
                        }
                        try {
                            emitter.send(SseEmitter.event().data("\n\n回复已保存，通知发送若失败请稍后在我们的小家中查看。"));
                            emitter.send(SseEmitter.event().name("done").data(""));
                            emitter.complete();
                        } catch (Exception ex) {
                            log.warn("[流式] 异常路径发送失败（emitter 可能已关闭）");
                        }
                    }
                })
                .doOnError(err -> {
                    log.error("[流式] 异常 userId={} conversationId={} chunkCount={}", userId, conversationId, chunkCount.get(), err);
                    try {
                        emitter.send(SseEmitter.event().data("\n\n生成出错，请重试。"));
                        fullAnswer.append("\n\n生成出错，请重试。");
                    } catch (Exception ignored) {}
                    // 不在此处 complete，由 doFinally 统一保存并完成，以便配偶提及逻辑仍可执行
                })
                .subscribe();

        return emitter;
    }

    /**
     * 非流式对话（兼容旧前端）：一次性返回完整回复。
     */
    @PostMapping("/chat")
    public Result<String> chat(@RequestParam Integer userId,
                               @RequestParam Integer conversationId,
                               @RequestParam String question) {

        Conversation conv = conversationService.getByIdAndUserId(conversationId, userId);
        if (conv == null) {
            return Result.error(403, ErrorCode.FORBIDDEN.key(), "会话不存在或无权限");
        }

        messageService.save(conversationId, userId, question, false);

        String systemPrompt = isSpouseUser(userId)
                ? promptService.getSystemPrompt("ai_chat_system_spouse", "default")
                : promptService.getSystemPrompt("ai_chat_system_non_stream", "default");
        if (systemPrompt == null || systemPrompt.isBlank()) {
            systemPrompt = isSpouseUser(userId)
                    ? "你是孕期宝的准爸爸/配偶专属助手。帮助准爸爸了解孕期知识、照顾妻子、情感支持。涉及医疗时温和提醒「建议咨询医生」。可输出 markdown。"
                    : """
            你是孕期宝的记录陪伴助手，温暖、细腻、有同理心。
            主要职责：帮助整理记录、写信给宝宝、回顾时光、提供记录灵感。
            涉及医疗问题时温和提醒「建议咨询医生」。专注记录与情感陪伴，可输出 markdown。
            """;
        }

        ChatClient client = ChatClient.builder(openAiChatModel)
                .defaultSystem(systemPrompt)
                .build();

        String memoryContext = buildConversationMemory(conversationId, userId);
        String userPrompt = (memoryContext.isBlank() ? "" : "对话历史（按时间顺序）：\n" + memoryContext + "\n\n")
                + "用户问题：" + question;
        String answer = client.prompt().user(userPrompt).call().content();
        messageService.save(conversationId, userId, answer, true);
        conversationService.setUnreadAi(conversationId);

        return Result.success(answer);
    }

    private boolean isSpouseUser(Integer userId) {
        if (userId == null) return false;
        User user = userService.getById(userId);
        if (user == null || !"family_member".equals(user.getUserType())) return false;
        return familyMemberMapper.findSpouseByUserId(userId) != null;
    }

    private String buildUserContext(Integer userId) {
        User user = userService.getById(userId);
        if (user == null) return "";
        StringBuilder sb = new StringBuilder();
        if (user.getLastMenstrualDate() != null) {
            String week = PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate());
            sb.append("孕周 ").append(week);
        }
        if (user.getPregnancyTime() != null) {
            if (sb.length() > 0) sb.append("；");
            sb.append("预产期 ").append(user.getPregnancyTime().toLocalDate());
        }
        try {
            int textCount = memoService.getTextByUserId(userId) != null ? memoService.getTextByUserId(userId).size() : 0;
            int photoCount = memoService.getPhotoByUserId(userId) != null ? memoService.getPhotoByUserId(userId).size() : 0;
            int voiceCount = memoService.getVoiceByUserId(userId) != null ? memoService.getVoiceByUserId(userId).size() : 0;
            int total = textCount + photoCount + voiceCount + (memoService.getFileByUserId(userId) != null ? memoService.getFileByUserId(userId).size() : 0);
            if (total > 0) {
                if (sb.length() > 0) sb.append("；");
                sb.append("已有 ").append(total).append(" 条孕期记录");
            }
        } catch (Exception e) {
            log.debug("获取记录数失败", e);
        }
        return sb.toString();
    }

    /**
     * 会话记忆：按时间顺序拼接历史消息，并做长度限制，保证长上下文对话可持续。
     */
    /**
     * 从 RAG 检索结果文本中提取图片 URL（[URL] xxx、裸 https 且含 /photo/ 或图片扩展名）。
     * 用于在流式结束后强制追加到回复，保证前端能渲染图片。
     */
    private List<String> extractImageUrlsFromRagContext(String ragContext) {
        if (ragContext == null || ragContext.isBlank()) {
            return List.of();
        }
        List<String> urls = new ArrayList<>();
        // 1) [URL] https://... 或 【URL】https://...
        Pattern urlLabel = Pattern.compile("(?:\\[URL\\]|【URL】)\\s*(https?://[^\\s\\]\\)]+)");
        Matcher m = urlLabel.matcher(ragContext);
        while (m.find()) {
            String u = m.group(1).trim();
            if (u.endsWith(",") || u.endsWith(".")) u = u.replaceAll("[,.]$", "");
            if (isImageUrl(u)) urls.add(u);
        }
        // 2) 裸的 https 链接：含 /photo/ 或常见图片扩展名（拆成两个简单正则，避免复杂字符类导致 Unclosed group）
        String noSpaces = "[^\\s\\]\"'<>]+";
        Pattern photoUrl = Pattern.compile("(https?://" + noSpaces + "/photo/" + noSpaces + ")", Pattern.CASE_INSENSITIVE);
        m = photoUrl.matcher(ragContext);
        while (m.find()) {
            String u = m.group(1).trim();
            if (isImageUrl(u) && !urls.contains(u)) urls.add(u);
        }
        Pattern extUrl = Pattern.compile("(https?://" + noSpaces + "\\.(?:jpg|jpeg|png|gif|webp|bmp)(?:[?&#][^\\s\\]\"'<>]*)?)", Pattern.CASE_INSENSITIVE);
        m = extUrl.matcher(ragContext);
        while (m.find()) {
            String u = m.group(1).trim();
            if (isImageUrl(u) && !urls.contains(u)) urls.add(u);
        }
        return urls;
    }

    private boolean isImageUrl(String url) {
        if (url == null || url.length() < 10) return false;
        String lower = url.toLowerCase();
        return lower.contains("/photo/") || lower.endsWith(".jpg") || lower.contains(".jpg?")
                || lower.endsWith(".jpeg") || lower.contains(".jpeg?")
                || lower.endsWith(".png") || lower.contains(".png?")
                || lower.endsWith(".gif") || lower.contains(".gif?")
                || lower.endsWith(".webp") || lower.contains(".webp?");
    }

    /**
     * 判断用户当前问题是否明确表达「要看/找/查/发 照片/图片」。
     * 仅当意图清晰为查看照片时才在回复中强制追加 RAG 图片，避免普通聊天也塞图。
     */
    private boolean userWantsToSeePhotos(String question) {
        if (question == null || question.isBlank()) return false;
        String q = question.trim();
        if (q.length() > 500) q = q.substring(0, 500);
        String lower = q.replaceAll("\\s+", " ").toLowerCase();
        // 明确要看/找/查/发/给我 图或照片
        if (lower.matches(".*(找|搜|查|看|要|发|给我|有没有|展示|显示|调出|翻出).*(图|照片|图片|相片|照).*")) return true;
        if (lower.matches(".*(图|照片|图片|相片|照).*(找|搜|查|看|要|发|给我|有没有|展示|显示|调出|翻出).*")) return true;
        if (lower.matches(".*(看下|看看|想看|想找|想查|发一下|发给我|发我).*(图|照片|图片|相片).*")) return true;
        if (lower.matches(".*(之前的|以前的|那天|那天拍的|记录里的).*(图|照片|图片).*")) return true;
        if (lower.matches(".*(图呢|照片呢|图片呢|有图吗|有照片吗).*")) return true;
        return false;
    }

    /** 情景演绎：根据 AI 回复内容判断是否带有「自然结束」语义，用于建议用户结束情景并生成报告 */
    private boolean suggestScenarioEnd(String aiReply) {
        if (aiReply == null || aiReply.isBlank()) return false;
        String tail = aiReply.length() > 200 ? aiReply.substring(aiReply.length() - 200) : aiReply;
        String normalized = tail.replaceAll("\\s+", " ");
        return normalized.contains("先这样") || normalized.contains("那就这样") || normalized.contains("晚安")
                || normalized.contains("早点休息") || normalized.contains("下次再聊") || normalized.contains("先聊到这")
                || normalized.contains("改天再聊") || normalized.contains("拜拜") || normalized.contains("再见")
                || normalized.contains("先这样吧") || normalized.contains("好了，就这样") || normalized.contains("好的，就这样");
    }

    private String buildConversationMemory(Integer conversationId, Integer userId) {
        List<Message> history = messageService.getHistory(conversationId);
        if (history == null || history.isEmpty()) {
            return "";
        }
        final int maxChars = 18_000;
        StringBuilder tailFirst = new StringBuilder();
        for (int i = history.size() - 1; i >= 0; i--) {
            Message m = history.get(i);
            if (m == null || m.getContent() == null || m.getContent().isBlank()) continue;
            String role = Boolean.TRUE.equals(m.getIsAi()) ? "助手" : "用户";
            String line = role + "：" + m.getContent().trim() + "\n";
            if (tailFirst.length() + line.length() > maxChars) {
                break;
            }
            tailFirst.insert(0, line);
        }
        // ===== 模块2: 长期记忆注入 =====
        if (agentMemoryEnabled && userId != null && !tailFirst.toString().isBlank()) {
            try {
                List<String> summaries = conversationSummaryService.getRecentSummaries(userId, 3);
                if (summaries != null && !summaries.isEmpty()) {
                    String memorySection = "【历史对话记忆】\n" + String.join("\n", summaries) + "\n\n";
                    tailFirst.insert(0, memorySection);
                }
            } catch (Exception e) {
                log.warn("[长期记忆] 检索失败 userId={}", userId, e);
            }
        }
        return tailFirst.toString();
    }

    /**
     * 模块6: 计算帖子作者的孕周与查看者的相似度评分
     * 孕周差越小，相似度越高
     */
    private int pregnancyWeekSimilarity(int postAuthorId, int viewerWeek) {
        try {
            User author = userService.getById(postAuthorId);
            if (author == null || author.getLastMenstrualDate() == null) return 0;
            int authorWeek = Integer.parseInt(
                    PregnancyWeekUtil.calculatePregnancyWeek(author.getLastMenstrualDate()).replaceAll("\\D", ""));
            if (authorWeek <= 0) return 0;
            int diff = Math.abs(authorWeek - viewerWeek);
            return Math.max(0, 42 - diff); // 42周满分，差1周扣1分
        } catch (Exception e) {
            return 0;
        }
    }

    private List<String> uploadUserImages(Integer userId, List<MultipartFile> images) {
        if (images == null || images.isEmpty()) {
            return List.of();
        }
        return images.stream()
                .filter(f -> f != null && !f.isEmpty())
                .map(f -> aliOssUtil.uploadChatImage(userId, f))
                .toList();
    }

    private String buildUserMessageContent(String question, List<String> imageUrls) {
        StringBuilder sb = new StringBuilder();
        for (String url : imageUrls) {
            sb.append("![用户上传图片](").append(url).append(")\n");
        }
        if (question != null && !question.isBlank()) {
            if (sb.length() > 0) {
                sb.append("\n");
            }
            sb.append(question);
        }
        return sb.length() > 0 ? sb.toString() : "（空消息）";
    }

    private ChatIntent detectIntent(String question, boolean hasImage) {
        if (!hasImage && question != null && question.trim().contains("提醒")) {
            return ChatIntent.REMINDER;
        }
        String q = question != null ? question.trim() : "";
        // 有图且用户明确表达「生成/画/变体/风格/改图」等，直接判为图生图，避免被识别成图像理解
        if (hasImage && (q.contains("生成") || q.contains("画") || q.contains("变体") || q.contains("风格") || q.contains("改图")
                || q.contains("做一张") || q.contains("帮我画") || q.contains("画一张") || q.contains("生成图") || q.contains("做图")
                || q.contains("画成") || q.contains("转成") || q.contains("变成"))) {
            return ChatIntent.IMAGE_TO_IMAGE;
        }
        // 短句且无图片、无画图/生成关键词时直接走对话，不调 LLM 意图识别，避免阻塞流式首包
        if (!hasImage && q.length() > 0 && q.length() <= 20
                && !q.contains("画") && !q.contains("生成") && !q.contains("图") && !q.contains("提醒")
                && !q.contains("找") && !q.contains("搜") && !q.contains("查")) {
            return ChatIntent.TEXT_CHAT;
        }
        try {
            // ===== 模块1: 新版多意图路由（使用子意图检测） =====
            if (agentRouterEnabled) {
                return hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
            }
            // ===== 原有意图检测逻辑 =====
            String systemPrompt = promptService.getSystemPrompt("intent_detect", "default");
            if (systemPrompt == null || systemPrompt.isBlank()) {
                systemPrompt = "你是多模态意图识别器。你只能返回以下5个标签之一（不得返回其他字符）：\nTEXT_CHAT\nTEXT_TO_IMAGE\nIMAGE_TO_IMAGE\nIMAGE_UNDERSTANDING\nREMINDER\n规则：\n1) 无图片输入时，返回 TEXT_CHAT、TEXT_TO_IMAGE 或 REMINDER。\n2) 有图片输入时，只能返回 IMAGE_TO_IMAGE 或 IMAGE_UNDERSTANDING。\n3) 用户明确要求「生成图/画图/改图/风格迁移/变体」时，才返回 *_TO_IMAGE。\n4) 用户说「找图/搜图/查图/查找图片」等查找、检索意图时，必须返回 TEXT_CHAT（无图）或 IMAGE_UNDERSTANDING（有图），不能返回 *_TO_IMAGE。\n5) 用户是问图片内容、解释图片时，返回 IMAGE_UNDERSTANDING。\n6) 用户要求提醒、定时时，返回 REMINDER。";
            }
            String userPrompt = promptService.getUserPrompt("intent_detect", "default",
                    Map.of("hasImage", String.valueOf(hasImage), "question", question != null ? question : ""));
            if (userPrompt == null || userPrompt.isBlank()) {
                userPrompt = "hasImage=" + hasImage + "\n用户输入：" + (question == null ? "" : question);
            }
            String raw = ChatClient.builder(openAiChatModel)
                    .defaultSystem(systemPrompt)
                    .build()
                    .prompt()
                    .user(userPrompt)
                    .call()
                    .content();
            if (raw == null) {
                return hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
            }
            String token = raw.trim().toUpperCase();
            boolean isSearchIntent = (q.contains("找") || q.contains("搜") || q.contains("查") || q.contains("看看")) && !q.contains("生成") && !q.contains("画") && !q.contains("做图");
            if (isSearchIntent && ("TEXT_TO_IMAGE".equals(token) || "IMAGE_TO_IMAGE".equals(token))) {
                return hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
            }
            return switch (token) {
                case "TEXT_TO_IMAGE" -> hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_TO_IMAGE;
                case "IMAGE_TO_IMAGE" -> hasImage ? ChatIntent.IMAGE_TO_IMAGE : ChatIntent.TEXT_CHAT;
                case "IMAGE_UNDERSTANDING" -> hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
                case "REMINDER" -> hasImage ? ChatIntent.TEXT_CHAT : ChatIntent.REMINDER;
                default -> hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
            };
        } catch (Exception e) {
            log.warn("[多模态] 意图识别失败，使用默认策略", e);
            return hasImage ? ChatIntent.IMAGE_UNDERSTANDING : ChatIntent.TEXT_CHAT;
        }
    }

    /** 模块1: 检测细粒度子意图，用于选择不同的 system prompt */
    private ChatSubIntent detectSubIntent(String question, boolean hasImage, Integer userId) {
        if (question == null) return ChatSubIntent.DAILY_CHAT;
        String q = question.toLowerCase();

        // Fast-path: 关键词匹配
        if (q.contains("提醒") || q.contains("定时") || q.contains("闹钟"))
            return ChatSubIntent.REMINDER;
        if (hasImage && (q.contains("生成") || q.contains("画") || q.contains("风格") || q.contains("改图")))
            return ChatSubIntent.IMAGE_GENERATE;
        if (hasImage) return ChatSubIntent.IMAGE_UNDERSTAND;

        // 健康相关关键词
        String[] healthKw = {"疼", "痛", "不舒服", "头晕", "恶心", "孕吐", "水肿", "出血", "肚子疼",
                "糖耐", "唐筛", "b超", "产检", "体重", "高血压", "贫血", "发烧", "感冒", "失眠",
                "宫缩", "见红", "破水", "胎动", "营养", "叶酸", "钙片", "铁剂", "用药", "药"};
        for (String kw : healthKw) {
            if (q.contains(kw)) return ChatSubIntent.HEALTH_CONSULT;
        }

        // 情感相关关键词
        String[] emotionKw = {"焦虑", "害怕", "担心", "不开心", "哭", "崩溃", "压力", "烦躁",
                "抑郁", "孤独", "委屈", "心情不好", "心情差", "受不了", "撑不住"};
        for (String kw : emotionKw) {
            if (q.contains(kw)) return ChatSubIntent.EMOTION_SUPPORT;
        }

        // 记录相关关键词
        String[] recordKw = {"帮我写", "帮我记", "总结", "周报", "月报", "日记", "给宝宝的信",
                "灵感", "润色", "修改", "记录一下", "写一段"};
        for (String kw : recordKw) {
            if (q.contains(kw)) return ChatSubIntent.RECORD_ASSIST;
        }

        // 知识查询关键词
        String[] knowledgeKw = {"什么是", "为什么", "怎么做", "什么时候", "正常吗", "有关系吗",
                "可以吃", "可以喝", "能吃", "能喝", "可以运动", "可以开车", "可以坐飞机",
                " nt ", "bpd", "hc ", "ac ", "fl ", "efw"};
        for (String kw : knowledgeKw) {
            if (q.contains(kw)) return ChatSubIntent.KNOWLEDGE_QUERY;
        }

        // 短消息走默认闲聊（不调 LLM 避免延迟）
        if (q.length() <= 15) return ChatSubIntent.DAILY_CHAT;

        // LLM 检测（仅长消息触发）
        try {
            String systemPrompt = promptService.getSystemPrompt("intent_detect_v2", "default");
            if (systemPrompt == null || systemPrompt.isBlank()) return ChatSubIntent.DAILY_CHAT;
            String week = "";
            try {
                var user = userService.getById(userId);
                if (user != null && user.getLastMenstrualDate() != null)
                    week = PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate().toString());
            } catch (Exception ignored) {}
            String userPrompt = promptService.getUserPrompt("intent_detect_v2", "default",
                    Map.of("hasImage", String.valueOf(hasImage), "question", question, "week", week));
            if (userPrompt == null || userPrompt.isBlank()) return ChatSubIntent.DAILY_CHAT;
            String raw = ChatClient.builder(openAiChatModel)
                    .defaultSystem(systemPrompt).build()
                    .prompt().user(userPrompt).call().content();
            if (raw != null) {
                return switch (raw.trim().toUpperCase()) {
                    case "HEALTH_CONSULT" -> ChatSubIntent.HEALTH_CONSULT;
                    case "EMOTION_SUPPORT" -> ChatSubIntent.EMOTION_SUPPORT;
                    case "RECORD_ASSIST" -> ChatSubIntent.RECORD_ASSIST;
                    case "KNOWLEDGE_QUERY" -> ChatSubIntent.KNOWLEDGE_QUERY;
                    case "IMAGE_GENERATE" -> ChatSubIntent.IMAGE_GENERATE;
                    case "IMAGE_UNDERSTAND" -> ChatSubIntent.IMAGE_UNDERSTAND;
                    case "REMINDER" -> ChatSubIntent.REMINDER;
                    default -> ChatSubIntent.DAILY_CHAT;
                };
            }
        } catch (Exception e) {
            log.warn("[AgentRouter] 子意图检测失败，使用默认 DAILY_CHAT", e);
        }
        return ChatSubIntent.DAILY_CHAT;
    }

    private String buildImageUnderstandingPrompt(String userQuestion, String imageUnderstanding) {
        String q = (userQuestion == null || userQuestion.isBlank())
                ? "请基于图片给出温暖、细腻的描述与建议。"
                : userQuestion;
        return "图像理解结果：\n" + imageUnderstanding + "\n\n用户补充问题：\n" + q + "\n\n请结合两者回答。";
    }

    private String generateImageFromText(Integer userId, String question) throws Exception {
        String prompt = (question == null || question.isBlank())
                ? "请生成一张温馨、治愈风格的孕期插画。"
                : question;
        ObjectNode body = objectMapper.createObjectNode();
        body.put("model", MODEL_IMAGE);
        ArrayNode messages = body.putArray("messages");
        ObjectNode user = messages.addObject();
        user.put("role", "user");
        ArrayNode content = user.putArray("content");
        content.addObject().put("type", "text").put("text", prompt);
        String contentText = callAiChatCompletions(body);
        return extractAndUploadGeneratedImage(userId, contentText);
    }

    /**
     * 图生图：单图用 Gemini（MODEL_IMAGE），多图用万相 wan2.6-image。
     * 单图不依赖 DASHSCOPE_API_KEY；多图需配置 DASHSCOPE_API_KEY。
     */
    private String generateImageFromImage(Integer userId, String question, List<String> imageUrls) throws Exception {
        if (imageUrls == null || imageUrls.isEmpty()) {
            throw new BusinessException(ErrorCode.VALIDATION_ERROR.code(), ErrorCode.VALIDATION_ERROR.key(), "图生图至少需要 1 张参考图");
        }
        String prompt = (question == null || question.isBlank())
                ? "参考以上图片的风格与内容，生成一张风格柔和、细节清晰的高质量图像。"
                : question.trim();
        if (imageUrls.size() == 1) {
            return generateImageFromImageGemini(userId, prompt, imageUrls.get(0));
        }
        if (dashscopeApiKey == null || dashscopeApiKey.isBlank()) {
            throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "多图图生图需配置 DASHSCOPE_API_KEY");
        }
        List<String> images = imageUrls.size() > 4 ? imageUrls.subList(0, 4) : imageUrls;
        String generatedImageUrl = callWanxImageEdit(prompt, images);
        byte[] bytes = downloadImageToBytes(generatedImageUrl);
        return aliOssUtil.uploadChatImage(userId, bytes, "png");
    }

    /** 单图图生图：走 Gemini（MODEL_IMAGE），不依赖万相 API Key */
    private String generateImageFromImageGemini(Integer userId, String prompt, String imageUrl) throws Exception {
        ObjectNode body = objectMapper.createObjectNode();
        body.put("model", MODEL_IMAGE);
        ArrayNode messages = body.putArray("messages");
        ObjectNode user = messages.addObject();
        user.put("role", "user");
        ArrayNode content = user.putArray("content");
        content.addObject().put("type", "text").put("text", prompt);
        content.addObject().put("type", "image_url").putObject("image_url").put("url", imageUrl);
        String contentText = callAiChatCompletions(body);
        return extractAndUploadGeneratedImage(userId, contentText);
    }

    /**
     * 调用万相 wan2.6-image 图像编辑同步接口，请求体格式见阿里云文档。
     * 返回生成结果中第一张图片的 URL（有效期 24 小时，调用方需及时下载并转存）。
     */
    private String callWanxImageEdit(String prompt, List<String> imageUrls) throws Exception {
        log.info("[万相生图被调用，多图生成一张图]");
        ObjectNode input = objectMapper.createObjectNode();
        ArrayNode messages = input.putArray("messages");
        ObjectNode userMsg = messages.addObject();
        userMsg.put("role", "user");
        ArrayNode content = userMsg.putArray("content");
        content.addObject().put("text", prompt);
        for (String url : imageUrls) {
            if (url != null && !url.isBlank()) {
                content.addObject().put("image", url);
            }
        }
        ObjectNode body = objectMapper.createObjectNode();
        body.put("model", "wan2.6-image");
        body.set("input", input);
        ObjectNode parameters = objectMapper.createObjectNode();
        parameters.put("prompt_extend", true);
        parameters.put("watermark", false);
        parameters.put("n", 1);
        parameters.put("enable_interleave", false);
        parameters.put("size", "1K");
        body.set("parameters", parameters);

        String payload = objectMapper.writeValueAsString(body);
        RequestBody requestBody = RequestBody.create(payload, okhttp3.MediaType.parse("application/json; charset=utf-8"));
        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(30, TimeUnit.SECONDS)
                .readTimeout(120, TimeUnit.SECONDS)
                .writeTimeout(60, TimeUnit.SECONDS)
                .build();
        Request request = new Request.Builder()
                .url(WANX_IMAGE_EDIT_URL)
                .post(requestBody)
                .addHeader("Authorization", "Bearer " + dashscopeApiKey.trim())
                .addHeader("Content-Type", "application/json; charset=utf-8")
                .build();
        try (Response response = client.newCall(request).execute()) {
            String bodyText = response.body() != null ? response.body().string() : "";
            if (!response.isSuccessful()) {
                log.warn("[万相图生图] 请求失败 code={} body={}", response.code(), bodyText);
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "图生图服务暂时不可用，请稍后重试");
            }
            JsonNode root = objectMapper.readTree(bodyText);
            JsonNode code = root.path("code");
            if (!code.isMissingNode() && !code.asText().isBlank()) {
                String msg = root.path("message").asText("未知错误");
                log.warn("[万相图生图] 业务错误 code={} message={}", code.asText(), msg);
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), msg);
            }
            JsonNode choices = root.path("output").path("choices");
            if (!choices.isArray() || choices.isEmpty()) {
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "图生图返回为空，请稍后重试");
            }
            JsonNode firstChoice = choices.get(0);
            JsonNode msgContent = firstChoice.path("message").path("content");
            if (!msgContent.isArray()) {
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "图生图返回格式异常，请稍后重试");
            }
            for (JsonNode item : msgContent) {
                if ("image".equals(item.path("type").asText(null)) && item.has("image")) {
                    return item.path("image").asText();
                }
            }
            throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "未获取到生成图片，请稍后重试");
        }
    }

    private byte[] downloadImageToBytes(String imageUrl) throws IOException {
        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(60, TimeUnit.SECONDS)
                .build();
        Request request = new Request.Builder().url(imageUrl).get().build();
        try (Response response = client.newCall(request).execute()) {
            if (!response.isSuccessful() || response.body() == null) {
                throw new IOException("下载图片失败: " + response.code());
            }
            return response.body().bytes();
        }
    }

    private String analyzeImage(String imageUrl, String userQuestion) throws Exception {
        ObjectNode body = objectMapper.createObjectNode();
        body.put("model", MODEL_TEXT_CHAT);
        body.put("temperature", 0.2);
        body.put("top_p", 0.7);
        ArrayNode messages = body.putArray("messages");
        String imgSysPrompt = promptService.getSystemPrompt("image_understanding_system", "default");
        if (imgSysPrompt == null || imgSysPrompt.isBlank()) {
            imgSysPrompt = "你是图像理解助手。请准确提炼图片中的主体、场景、情绪和关键细节，输出自然中文段落。";
        }
        messages.addObject().put("role", "system").put("content", imgSysPrompt);

        ObjectNode user = messages.addObject();
        user.put("role", "user");
        ArrayNode content = user.putArray("content");
        content.addObject().put("type", "image_url")
                .putObject("image_url").put("url", imageUrl).put("detail", "high");
        String ask;
        if (userQuestion == null || userQuestion.isBlank()) {
            ask = promptService.getUserPrompt("image_understanding_user_empty", "default", Map.of());
        } else {
            ask = promptService.getUserPrompt("image_understanding_user", "default", Map.of("userQuestion", userQuestion));
        }
        if (ask == null || ask.isBlank()) {
            ask = (userQuestion == null || userQuestion.isBlank())
                    ? "请先理解这张图片，再给出温暖、细腻的描述。"
                    : "请先理解这张图片，再结合这句话重点分析：" + userQuestion;
        }
        content.addObject().put("type", "text").put("text", ask);
        return callAiChatCompletions(body);
    }

    private String callAiChatCompletions(ObjectNode body) throws Exception {
        String base = aiBaseUrl.endsWith("/") ? aiBaseUrl.substring(0, aiBaseUrl.length() - 1) : aiBaseUrl;
        String url = base + "/v1/chat/completions";
        String payload = objectMapper.writeValueAsString(body);
        RequestBody requestBody = RequestBody.create(payload, okhttp3.MediaType.parse("application/json; charset=utf-8"));
        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(30, TimeUnit.SECONDS)
                .readTimeout(120, TimeUnit.SECONDS)
                .writeTimeout(120, TimeUnit.SECONDS)
                .build();
        Request request = new Request.Builder()
                .url(url)
                .post(requestBody)
                .addHeader("Authorization", "Bearer " + aiApiKey)
                .addHeader("Content-Type", "application/json; charset=utf-8")
                .addHeader("Content-Length", String.valueOf(payload.getBytes(StandardCharsets.UTF_8).length))
                .build();
        try (Response response = client.newCall(request).execute()) {
            String bodyText = response.body() != null ? response.body().string() : "";
            if (!response.isSuccessful()) {
                log.warn("AI 请求失败 code={} body={}", response.code(), bodyText);
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "AI 服务暂时不可用，请稍后重试");
            }
            JsonNode root = objectMapper.readTree(bodyText);
            String content = root.path("choices").path(0).path("message").path("content").asText("").trim();
            if (content.isEmpty()) {
                throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "AI 返回为空，请稍后重试");
            }
            return content;
        }
    }

    private String extractAndUploadGeneratedImage(Integer userId, String modelContent) {
        Matcher matcher = DATA_IMAGE_PATTERN.matcher(modelContent == null ? "" : modelContent);
        if (!matcher.find()) {
            throw new BusinessException(ErrorCode.AI_SERVICE_ERROR.code(), ErrorCode.AI_SERVICE_ERROR.key(), "生成图片失败，请稍后重试");
        }
        String ext = matcher.group(1);
        String base64 = matcher.group(2);
        byte[] bytes = Base64.getDecoder().decode(base64);
        return aliOssUtil.uploadChatImage(userId, bytes, ext);
    }

    private enum ChatIntent {
        TEXT_CHAT,
        TEXT_TO_IMAGE,
        IMAGE_TO_IMAGE,
        IMAGE_UNDERSTANDING,
        REMINDER
    }

    /** 模块1: 细粒度子意图 —— 映射到不同的 system prompt */
    private enum ChatSubIntent {
        DAILY_CHAT,        // → ai_chat_system (原有)
        HEALTH_CONSULT,    // → ai_chat_health
        EMOTION_SUPPORT,   // → ai_chat_emotion
        RECORD_ASSIST,     // → ai_chat_record
        KNOWLEDGE_QUERY,   // → ai_chat_knowledge
        IMAGE_GENERATE,    // → 图生图流程
        IMAGE_UNDERSTAND,  // → 图片理解流程
        REMINDER,          // → 提醒流程
    }

    /** 子意图 → system prompt key 映射 */
    private static final Map<ChatSubIntent, String> SUB_INTENT_PROMPT_MAP = Map.of(
            ChatSubIntent.DAILY_CHAT, "ai_chat_system",
            ChatSubIntent.HEALTH_CONSULT, "ai_chat_health",
            ChatSubIntent.EMOTION_SUPPORT, "ai_chat_emotion",
            ChatSubIntent.RECORD_ASSIST, "ai_chat_record",
            ChatSubIntent.KNOWLEDGE_QUERY, "ai_chat_knowledge"
    );

    /** 模块1: Feature Flag */
    @Value("${agent.router.enabled:false}")
    private boolean agentRouterEnabled;

    /** 模块2: 长期记忆 Feature Flag */
    @Value("${agent.memory.enabled:false}")
    private boolean agentMemoryEnabled;

    @GetMapping("/community/templates/public")
    public Result<List<AiTemplate>> listPublicTemplates() {
        return Result.success(aiTemplateMapper.listPublicTemplates());
    }

    @GetMapping("/community/templates/mine")
    public Result<List<AiTemplate>> listMyTemplates(@RequestParam Integer userId) {
        return Result.success(aiTemplateMapper.listByUserId(userId));
    }

    @PostMapping("/community/templates/create")
    public Result<AiTemplate> createTemplate(@RequestParam Integer userId,
                                             @RequestParam String title,
                                             @RequestParam String promptText,
                                             @RequestParam(required = false) String category,
                                             @RequestParam(defaultValue = "false") boolean isPublic) {
        AiTemplate template = new AiTemplate();
        template.setUserId(userId);
        template.setTitle(title);
        template.setPromptText(promptText);
        template.setCategory(category);
        template.setIsPublic(isPublic);
        template.setUsageCount(0);
        aiTemplateMapper.insert(template);
        return Result.success(template);
    }

    @PostMapping("/community/templates/toggle-public")
    public Result<Boolean> toggleTemplatePublic(@RequestParam Integer userId,
                                                @RequestParam Integer templateId,
                                                @RequestParam boolean isPublic) {
        return Result.success(aiTemplateMapper.updatePublicStatus(templateId, userId, isPublic) > 0);
    }

    @GetMapping("/community/posts/public/latest")
    public Result<List<Map<String, Object>>> listPublicLatestPosts(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize) {
        int offset = (page - 1) * pageSize;
        return Result.success(withAuthor(aiGenerationPostMapper.listPublicLatestPaged(pageSize, offset)));
    }

    @GetMapping("/community/posts/public/recommended")
    public Result<List<Map<String, Object>>> listPublicRecommendedPosts(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) Integer userId) {
        int offset = (page - 1) * pageSize;
        List<AiGenerationPost> posts = aiGenerationPostMapper.listPublicRecommendedPaged(pageSize * 3, 0);
        // 模块6: 按孕周相似度排序（获取比需要更多的帖子再排序截断）
        if (userId != null) {
            User viewer = userService.getById(userId);
            if (viewer != null && viewer.getLastMenstrualDate() != null) {
                try {
                    int viewerWeek = Integer.parseInt(
                            PregnancyWeekUtil.calculatePregnancyWeek(viewer.getLastMenstrualDate()).replaceAll("\\D", ""));
                    if (viewerWeek > 0) {
                        posts.sort((a, b) -> {
                            int scoreA = pregnancyWeekSimilarity(a.getUserId(), viewerWeek);
                            int scoreB = pregnancyWeekSimilarity(b.getUserId(), viewerWeek);
                            return Integer.compare(scoreB, scoreA); // 相似度高的排前面
                        });
                    }
                } catch (Exception ignored) {}
            }
        }
        // 分页截断
        int from = Math.min(offset, posts.size());
        int to = Math.min(offset + pageSize, posts.size());
        List<AiGenerationPost> paged = posts.subList(from, to);
        return Result.success(withAuthor(paged));
    }

    @GetMapping("/community/posts/mine")
    public Result<List<Map<String, Object>>> listMyPosts(@RequestParam Integer userId) {
        return Result.success(withAuthor(aiGenerationPostMapper.listByUserId(userId)));
    }

    @PostMapping("/community/posts/toggle-public")
    public Result<Boolean> togglePostPublic(@RequestParam Integer userId,
                                            @RequestParam Integer postId,
                                            @RequestParam boolean isPublic) {
        if (isPublic) {
            User user = userService.getById(userId);
            if (Boolean.TRUE.equals(user != null ? user.getIsSpouse() : null)) {
                return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "配偶不可将作品公开到社区");
            }
        }
        return Result.success(aiGenerationPostMapper.updatePublicStatus(postId, userId, isPublic) > 0);
    }

    @PostMapping("/community/image-to-image")
    public Result<Map<String, Object>> communityImageToImage(@RequestParam Integer userId,
                                                             @RequestParam("image") MultipartFile image,
                                                             @RequestParam(required = false) Integer templateId,
                                                             @RequestParam(required = false) String prompt,
                                                             @RequestParam(defaultValue = "false") boolean publishPost,
                                                             @RequestParam(defaultValue = "false") boolean publishTemplate,
                                                             @RequestParam(required = false) String templateTitle,
                                                             @RequestParam(required = false) String category) throws Exception {
        if (image == null || image.isEmpty()) {
            return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "请上传1张图片");
        }
        if (image.getSize() > 10 * 1024 * 1024) {
            return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "图片不能超过10MB");
        }
        if (publishPost) {
            User user = userService.getById(userId);
            if (Boolean.TRUE.equals(user != null ? user.getIsSpouse() : null)) {
                return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "配偶不可将作品公开到社区");
            }
        }

        String inputImageUrl = aliOssUtil.uploadChatImage(userId, image);
        String finalPrompt = buildCommunityPrompt(templateId, prompt);
        String outputImageUrl = generateImageFromImage(userId, finalPrompt, List.of(inputImageUrl));

        Integer savedTemplateId = templateId;
        if (savedTemplateId == null && templateTitle != null && !templateTitle.isBlank()) {
            AiTemplate t = new AiTemplate();
            t.setUserId(userId);
            t.setTitle(templateTitle.trim());
            t.setPromptText(finalPrompt);
            t.setCategory(category);
            t.setIsPublic(publishTemplate);
            t.setUsageCount(1);
            aiTemplateMapper.insert(t);
            savedTemplateId = t.getTemplateId();
        } else if (savedTemplateId != null) {
            aiTemplateMapper.incrementUsageCount(savedTemplateId);
        }

        AiGenerationPost post = new AiGenerationPost();
        post.setUserId(userId);
        post.setTemplateId(savedTemplateId);
        post.setInputImageUrl(inputImageUrl);
        try {
            post.setInputImageUrls(objectMapper.writeValueAsString(List.of(inputImageUrl)));
        } catch (Exception ignored) {
            post.setInputImageUrls(null);
        }
        post.setOutputImageUrl(outputImageUrl);
        post.setPromptText(finalPrompt);
        // 模块6: 内容审核
        if (publishPost && !contentModerationService.isSafe(finalPrompt)) {
            publishPost = false;
            log.warn("[内容审核] communityImageToImage 作品未通过审核，降级为私有 userId={}", userId);
        }
        post.setIsPublic(publishPost);
        aiGenerationPostMapper.insert(post);

        Map<String, Object> data = new HashMap<>();
        data.put("postId", post.getPostId());
        data.put("templateId", savedTemplateId);
        data.put("inputImageUrl", inputImageUrl);
        data.put("outputImageUrl", outputImageUrl);
        data.put("isPublic", publishPost);
        return Result.success(data);
    }

    private String buildCommunityPrompt(Integer templateId, String prompt) {
        String basePrompt = promptService.getUserPrompt("community_image_base", "default", Map.of());
        if (basePrompt == null || basePrompt.isBlank()) {
            basePrompt = "请基于输入的B超或孕期图片，生成一张温暖、真实、柔和光线的新生儿想象照。\n要求：五官自然、皮肤细节真实、避免恐怖/畸形元素，构图干净，高清。";
        }
        if (templateId != null) {
            AiTemplate t = aiTemplateMapper.findById(templateId);
            if (t != null && t.getPromptText() != null && !t.getPromptText().isBlank()) {
                basePrompt = t.getPromptText();
            }
        }
        if (prompt == null || prompt.isBlank()) {
            return basePrompt;
        }
        return basePrompt + "\n补充要求：" + prompt;
    }

    private List<Map<String, Object>> withAuthor(List<AiGenerationPost> posts) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (AiGenerationPost post : posts) {
            Map<String, Object> item = new HashMap<>();
            item.put("post", post);
            User author = userService.getById(post.getUserId());
            item.put("authorName", author != null ? author.getUsername() : "用户");
            item.put("likeCount", aiGenerationPostLikeMapper.countByPostId(post.getPostId()));
            item.put("commentCount", aiGenerationPostCommentMapper.listByPostId(post.getPostId()).size());
            out.add(item);
        }
        return out;
    }

    @GetMapping("/community/post/like/count")
    public Result<Integer> getCommunityLikeCount(@RequestParam Integer postId) {
        return Result.success(aiGenerationPostLikeMapper.countByPostId(postId));
    }

    @GetMapping("/community/post/like/status")
    public Result<Boolean> getCommunityLikeStatus(@RequestParam Integer postId, @RequestParam Integer userId) {
        return Result.success(aiGenerationPostLikeMapper.findByPostAndUser(postId, userId) != null);
    }

    @PostMapping("/community/post/like/toggle")
    public Result<Map<String, Object>> toggleCommunityLike(@RequestParam Integer postId, @RequestParam Integer userId) {
        AiGenerationPostLike existing = aiGenerationPostLikeMapper.findByPostAndUser(postId, userId);
        boolean liked;
        if (existing != null) {
            aiGenerationPostLikeMapper.deleteByPostAndUser(postId, userId);
            liked = false;
        } else {
            AiGenerationPostLike like = new AiGenerationPostLike();
            like.setPostId(postId);
            like.setUserId(userId);
            aiGenerationPostLikeMapper.insert(like);
            liked = true;
        }
        int count = aiGenerationPostLikeMapper.countByPostId(postId);
        return Result.success(Map.of("liked", liked, "count", count));
    }

    @GetMapping("/community/post/comments")
    public Result<List<Map<String, Object>>> getCommunityComments(@RequestParam Integer postId,
                                                                  @RequestParam(required = false) Integer requestUserId) {
        List<AiGenerationPostComment> comments = aiGenerationPostCommentMapper.listByPostId(postId);
        List<Map<String, Object>> result = new ArrayList<>();
        for (AiGenerationPostComment c : comments) {
            User u = userService.getById(c.getUserId());
            Map<String, Object> row = new HashMap<>();
            row.put("commentId", c.getCommentId());
            row.put("postId", c.getPostId());
            row.put("parentCommentId", c.getParentCommentId());
            row.put("userId", c.getUserId());
            row.put("username", u != null ? u.getUsername() : "用户");
            row.put("userType", u != null ? u.getUserType() : null);
            row.put("content", c.getContent());
            row.put("createdAt", c.getCreatedAt());
            row.put("updatedAt", c.getUpdatedAt());
            row.put("likeCount", aiGenerationPostCommentLikeMapper.countByCommentId(c.getCommentId()));
            row.put("isLiked", requestUserId != null && aiGenerationPostCommentLikeMapper.findByCommentAndUser(c.getCommentId(), requestUserId) != null);
            result.add(row);
        }
        return Result.success(result);
    }

    @PostMapping("/community/post/comment")
    public Result<AiGenerationPostComment> addCommunityComment(@RequestParam Integer postId,
                                                               @RequestParam Integer userId,
                                                               @RequestParam String content,
                                                               @RequestParam(required = false) Integer parentCommentId) {
        if (content == null || content.trim().isEmpty()) {
            return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "评论内容不能为空");
        }
        // 模块6: 评论内容审核
        if (!contentModerationService.isSafe(content)) {
            return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "评论内容未通过审核");
        }
        AiGenerationPostComment comment = new AiGenerationPostComment();
        comment.setPostId(postId);
        comment.setParentCommentId(parentCommentId);
        comment.setUserId(userId);
        comment.setContent(content.trim());
        aiGenerationPostCommentMapper.insert(comment);
        return Result.success(comment);
    }

    @PostMapping("/community/post/comment/like/toggle")
    public Result<Map<String, Object>> toggleCommentLike(@RequestParam Integer commentId,
                                                         @RequestParam Integer userId) {
        AiGenerationPostCommentLike existing = aiGenerationPostCommentLikeMapper.findByCommentAndUser(commentId, userId);
        boolean liked;
        if (existing != null) {
            aiGenerationPostCommentLikeMapper.deleteByCommentAndUser(commentId, userId);
            liked = false;
        } else {
            AiGenerationPostCommentLike like = new AiGenerationPostCommentLike();
            like.setCommentId(commentId);
            like.setUserId(userId);
            aiGenerationPostCommentLikeMapper.insert(like);
            liked = true;
        }
        int count = aiGenerationPostCommentLikeMapper.countByCommentId(commentId);
        return Result.success(Map.of("liked", liked, "count", count));
    }

    @PutMapping("/community/post/comment")
    public Result<Boolean> updateCommunityComment(@RequestParam Integer commentId,
                                                  @RequestParam Integer userId,
                                                  @RequestParam String content) {
        AiGenerationPostComment existed = aiGenerationPostCommentMapper.findById(commentId);
        if (existed == null) return Result.error(404, ErrorCode.NOT_FOUND.key(), "评论不存在");
        if (!existed.getUserId().equals(userId)) return Result.error(403, ErrorCode.FORBIDDEN.key(), "无权限编辑此评论");
        if (content == null || content.trim().isEmpty()) return Result.error(422, ErrorCode.VALIDATION_ERROR.key(), "评论内容不能为空");
        return Result.success(aiGenerationPostCommentMapper.updateContent(commentId, content.trim()) > 0);
    }

    @DeleteMapping("/community/post/comment")
    public Result<Boolean> deleteCommunityComment(@RequestParam Integer commentId,
                                                  @RequestParam Integer userId) {
        AiGenerationPostComment existed = aiGenerationPostCommentMapper.findById(commentId);
        if (existed == null) return Result.success(false);
        if (!existed.getUserId().equals(userId)) return Result.error(403, ErrorCode.FORBIDDEN.key(), "无权限删除此评论");
        return Result.success(aiGenerationPostCommentMapper.deleteById(commentId) > 0);
    }

    /** 产检提醒：调用 AI 生成，不存库，conversationId 随意传 */
    @GetMapping("/prenatalReminder")
    public Result<String> prenatalReminder(@RequestParam Integer userId,
                                          @RequestParam(required = false) Integer conversationId) {
        User user = userService.getById(userId);
        if (user == null) return Result.error(404, ErrorCode.NOT_FOUND.key(), "用户不存在");
        String week = user.getLastMenstrualDate() != null
                ? PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate()) : "未知";
        String promptStr = promptService.getUserPrompt("prenatal_reminder", "default", Map.of("week", week));
        if (promptStr == null || promptStr.isBlank()) promptStr = "用户当前孕周" + week + "，请用1-2句话简洁提醒产检注意事项，不要换行，直接给出一段话。";
        String result = ChatClient.builder(openAiChatModel).build()
                .prompt().user(promptStr).call().content();
        return Result.success(result != null ? result.trim() : "");
    }

    /** 宝宝成长：调用 AI 生成，不存库 */
    @GetMapping("/babyGrowth")
    public Result<String> babyGrowth(@RequestParam Integer userId,
                                    @RequestParam(defaultValue = "0") int week,
                                    @RequestParam(required = false) Integer conversationId) {
        User user = userService.getById(userId);
        if (user == null) return Result.error(404, ErrorCode.NOT_FOUND.key(), "用户不存在");
        int w = week > 0 ? week : 0;
        if (w == 0 && user.getLastMenstrualDate() != null) {
            try {
                String ws = PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate()).replaceAll("\\D", "");
                w = ws.isEmpty() ? 20 : Math.min(52, Math.max(4, Integer.parseInt(ws)));
            } catch (Exception e) {
                w = 20;
            }
        }
        if (w == 0) w = 20;
        if (w < 4) w = 4;
        if (w > 52) w = 52;
        String promptStr = promptService.getUserPrompt("baby_growth", "default", Map.of("week", String.valueOf(w)));
        if (promptStr == null || promptStr.isBlank()) promptStr = "用户当前孕" + w + "周，请用2-3句话描述宝宝本周发育情况，温馨简洁，不要换行。";
        String result = ChatClient.builder(openAiChatModel).build()
                .prompt().user(promptStr).call().content();
        return Result.success(result != null ? result.trim() : "");
    }

    /** 本周小贴士：调用 AI 生成一行提示 */
    @GetMapping("/weeklyTip")
    public Result<String> weeklyTip(@RequestParam Integer userId,
                                   @RequestParam(defaultValue = "0") int week) {
        User user = userService.getById(userId);
        if (user == null) return Result.error(404, ErrorCode.NOT_FOUND.key(), "用户不存在");
        int w = week > 0 ? week : 0;
        if (w == 0 && user.getLastMenstrualDate() != null) {
            try {
                String ws = PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate()).replaceAll("\\D", "");
                w = ws.isEmpty() ? 20 : Math.min(52, Math.max(4, Integer.parseInt(ws)));
            } catch (Exception e) {
                w = 20;
            }
        }
        if (w == 0) w = 20;
        if (w < 4) w = 4;
        if (w > 52) w = 52;
        String promptStr = promptService.getUserPrompt("weekly_tip", "default", Map.of("week", String.valueOf(w)));
        if (promptStr == null || promptStr.isBlank()) promptStr = "孕" + w + "周：请用一句话给出本周最重要的孕期提示，不超过30字，不要换行、不要序号、不要引号，直接输出内容。";
        String result = ChatClient.builder(openAiChatModel).build()
                .prompt().user(promptStr).call().content();
        if (result != null) {
            result = result.replaceAll("[\\r\\n]+", " ").trim();
        }
        return Result.success(result != null ? result : "保持好心情，注意均衡饮食");
    }

    /** 本周提醒 AI：基于上周摘要 + 当前孕周，生成 ≤20 字提示；供主页「本周小贴士」优先使用 */
    @GetMapping("/weeklyReminder")
    public Result<String> weeklyReminder(@RequestParam Integer userId,
                                         @RequestParam(defaultValue = "0") int week) {
        User user = userService.getById(userId);
        if (user == null) return Result.error(404, ErrorCode.NOT_FOUND.key(), "用户不存在");
        int w = week > 0 ? week : 0;
        if (w == 0 && user.getLastMenstrualDate() != null) {
            try {
                String ws = PregnancyWeekUtil.calculatePregnancyWeek(user.getLastMenstrualDate()).replaceAll("\\D", "");
                w = ws.isEmpty() ? 20 : Math.min(52, Math.max(4, Integer.parseInt(ws)));
            } catch (Exception e) {
                w = 20;
            }
        }
        if (w == 0) w = 20;
        if (w < 4) w = 4;
        if (w > 52) w = 52;
        String lastWeekSummary = "";
        try {
            lastWeekSummary = emotionPregnancyService.getLastWeekSummary(userId);
        } catch (Exception e) {
            log.debug("getLastWeekSummary failed, using empty", e);
        }
        if (lastWeekSummary == null) lastWeekSummary = "暂无上周记录";
        String userPrompt = promptService.getUserPrompt("weekly_reminder_ai", "default",
                Map.of("week", String.valueOf(w), "lastWeekSummary", lastWeekSummary));
        String systemPrompt = promptService.getSystemPrompt("weekly_reminder_ai", "default");
        if (userPrompt == null || userPrompt.isBlank()) {
            userPrompt = "当前孕周：" + w + "周。上周情况：" + lastWeekSummary + "。请生成一句本周提醒（严格不超过20字），直接输出内容。";
        }
        var builder = ChatClient.builder(openAiChatModel).build().prompt();
        if (systemPrompt != null && !systemPrompt.isBlank()) builder = builder.system(systemPrompt);
        String result = builder.user(userPrompt).call().content();
        if (result != null) {
            result = result.replaceAll("[\\r\\n]+", " ").trim();
            if (result.length() > 20) result = result.substring(0, 20);
        }
        return Result.success(result != null ? result : "保持好心情，注意均衡饮食");
    }
}
