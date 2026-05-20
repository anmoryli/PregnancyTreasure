package com.anmory.yunji.graph.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * Neo4j 连接配置属性
 *
 * 支持的配置项：
 * - 基础连接：URI、用户名、密码
 * - 连接池：最大连接数、空闲超时
 * - 超时设置：连接超时、查询超时
 * - 安全：加密、信任设置
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Data
@Component
@ConfigurationProperties(prefix = "graph.neo4j")
public class Neo4jProperties {

    /**
     * Neo4j 服务器 URI
     * 格式：bolt://host:port 或 neo4j://host:port
     * 示例：bolt://localhost:7687
     */
    private String uri = "bolt://localhost:7687";

    /**
     * 用户名
     */
    private String username = "neo4j";

    /**
     * 密码
     */
    private String password = "password";

    /**
     * 数据库名称
     * 默认为 neo4j，企业版可配置多个数据库
     */
    private String database = "neo4j";

    // ==================== 连接池配置 ====================

    /**
     * 最大连接池大小
     */
    private int maxConnectionPoolSize = 50;

    /**
     * 最小空闲连接数
     */
    private int minIdleConnectionPoolSize = 5;

    /**
     * 连接空闲超时时间（毫秒）
     */
    private long connectionIdleTimeoutMs = 30000L;

    /**
     * 连接最大生命周期（毫秒）
     */
    private long connectionMaxLifetimeMs = 3600000L;

    /**
     * 连接获取超时时间（毫秒）
     */
    private long connectionAcquisitionTimeoutMs = 60000L;

    // ==================== 超时配置 ====================

    /**
     * 连接超时时间（毫秒）
     */
    private long connectionTimeoutMs = 30000L;

    /**
     * 查询超时时间（毫秒）
     */
    private long queryTimeoutMs = 60000L;

    /**
     * 事务超时时间（毫秒）
     */
    private long transactionTimeoutMs = 120000L;

    // ==================== 安全配置 ====================

    /**
     * 是否启用加密
     */
    private boolean encrypted = false;

    /**
     * 信任策略
     * trust-all-certificates, trust-system-ca-signed-certificates, trust-custom-ca-signed-certificates
     */
    private String trustStrategy = "trust-all-certificates";

    /**
     * 自定义 CA 证书路径（当 trustStrategy 为 trust-custom-ca-signed-certificates 时使用）
     */
    private String customCaCertPath;

    // ==================== 重试配置 ====================

    /**
     * 是否启用重试
     */
    private boolean retryEnabled = true;

    /**
     * 最大重试次数
     */
    private int maxRetryCount = 3;

    /**
     * 重试初始延迟（毫秒）
     */
    private long retryInitialDelayMs = 1000L;

    /**
     * 重试最大延迟（毫秒）
     */
    private long retryMaxDelayMs = 30000L;

    // ==================== 日志配置 ====================

    /**
     * 是否启用查询日志
     */
    private boolean queryLogEnabled = true;

    /**
     * 慢查询阈值（毫秒）
     */
    private long slowQueryThresholdMs = 1000L;

    // ==================== 功能开关 ====================

    /**
     * 是否启用图谱功能
     */
    private boolean enabled = false;

    /**
     * 是否启用异步写入
     */
    private boolean asyncWriteEnabled = true;

    /**
     * 异步写入队列大小
     */
    private int asyncWriteQueueSize = 10000;

    /**
     * 批量写入大小
     */
    private int batchSize = 1000;
}
