package com.anmory.yunji.websocket;

import com.anmory.yunji.properties.QwenOmniProperties;
import lombok.extern.slf4j.Slf4j;
import okhttp3.*;
import okio.ByteString;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;

/**
 * Qwen-Omni-Realtime WebSocket 处理器
 * 使用 OkHttp 作为客户端连接阿里云，解决 Java-WebSocket header 传递问题
 */
@Slf4j
@Component
public class QwenOmniWebSocketHandler extends TextWebSocketHandler {

    private final QwenOmniProperties properties;
    private final OkHttpClient okHttpClient;

    // 存储前端会话与阿里云 WebSocket 的映射
    private final Map<String, WebSocket> aliConnections = new ConcurrentHashMap<>();
    // 存储阿里云 WebSocket 与前端会话的映射
    private final Map<WebSocket, WebSocketSession> clientSessions = new ConcurrentHashMap<>();

    public QwenOmniWebSocketHandler(QwenOmniProperties properties) {
        this.properties = properties;
        this.okHttpClient = new OkHttpClient.Builder()
                .connectTimeout(30, TimeUnit.SECONDS)
                .readTimeout(0, TimeUnit.MINUTES)    // 不超时，长连接
                .writeTimeout(30, TimeUnit.SECONDS)
                .pingInterval(20, TimeUnit.SECONDS)   // 心跳保活
                .build();
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession session) throws Exception {
        log.info("前端 WebSocket 连接建立: sessionId={}", session.getId());

        String aliWsUrl = properties.getWebsocketUrl() + "?model=" + properties.getModel();
        String apiKey = properties.getApiKey();

        if (apiKey == null || apiKey.isBlank()) {
            log.error("DASHSCOPE_API_KEY 未配置");
            session.close(new CloseStatus(1011, "DASHSCOPE_API_KEY 未配置"));
            return;
        }

        Request request = new Request.Builder()
                .url(aliWsUrl)
                .addHeader("Authorization", "Bearer " + apiKey)
                .build();

        WebSocket aliWs = okHttpClient.newWebSocket(request, new WebSocketListener() {
            @Override
            public void onOpen(WebSocket webSocket, Response response) {
                log.info("阿里云 WebSocket 连接建立: sessionId={}", session.getId());
            }

            @Override
            public void onMessage(WebSocket webSocket, String text) {
                try {
                    if (session.isOpen()) {
                        session.sendMessage(new TextMessage(text));
                    }
                } catch (Exception e) {
                    log.error("转发阿里云消息到前端失败: sessionId={}", session.getId(), e);
                }
            }

            @Override
            public void onMessage(WebSocket webSocket, ByteString bytes) {
                // 忽略二进制消息
            }

            @Override
            public void onClosing(WebSocket webSocket, int code, String reason) {
                webSocket.close(1000, null);
                log.info("阿里云 WebSocket 正在关闭: sessionId={}, code={}, reason={}",
                        session.getId(), code, reason);
            }

            @Override
            public void onClosed(WebSocket webSocket, int code, String reason) {
                log.info("阿里云 WebSocket 已关闭: sessionId={}, code={}, reason={}",
                        session.getId(), code, reason);
                aliConnections.remove(session.getId());
                clientSessions.remove(webSocket);
                try {
                    if (session.isOpen()) {
                        session.close(new CloseStatus(1011, "阿里云连接关闭: " + code + " " + reason));
                    }
                } catch (Exception e) {
                    log.error("关闭前端会话失败: sessionId={}", session.getId(), e);
                }
            }

            @Override
            public void onFailure(WebSocket webSocket, Throwable t, Response response) {
                String respBody = "";
                if (response != null) {
                    respBody = " HTTP " + response.code();
                    try {
                        respBody += " " + (response.body() != null ? response.body().string() : "");
                    } catch (Exception ignored) {}
                }
                log.error("阿里云 WebSocket 错误: sessionId={}, error={}{}",
                        session.getId(), t.getMessage(), respBody);
                aliConnections.remove(session.getId());
                clientSessions.remove(webSocket);
                try {
                    if (session.isOpen()) {
                        session.close(new CloseStatus(1011, "阿里云连接失败: " + t.getMessage()));
                    }
                } catch (Exception e) {
                    log.error("关闭前端会话失败: sessionId={}", session.getId(), e);
                }
            }
        });

        aliConnections.put(session.getId(), aliWs);
        clientSessions.put(aliWs, session);
        log.info("阿里云 WebSocket 连接中: sessionId={}", session.getId());
    }

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        WebSocket aliWs = aliConnections.get(session.getId());
        if (aliWs != null) {
            boolean sent = aliWs.send(message.getPayload());
            if (!sent) {
                log.warn("发送到阿里云失败（队列满）: sessionId={}", session.getId());
            }
        } else {
            log.warn("阿里云连接未建立或已关闭: sessionId={}", session.getId());
        }
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) throws Exception {
        log.info("前端 WebSocket 连接关闭: sessionId={}, status={}", session.getId(), status);

        WebSocket aliWs = aliConnections.remove(session.getId());
        if (aliWs != null) {
            clientSessions.remove(aliWs);
            try {
                aliWs.close(1000, "前端断开");
            } catch (Exception e) {
                log.warn("关闭阿里云连接失败: sessionId={}", session.getId(), e);
            }
        }
    }

    @Override
    public void handleTransportError(WebSocketSession session, Throwable exception) throws Exception {
        log.error("WebSocket 传输错误: sessionId={}", session.getId(), exception);
    }
}
