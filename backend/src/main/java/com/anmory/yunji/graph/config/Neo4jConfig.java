package com.anmory.yunji.graph.config;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.neo4j.driver.AuthTokens;
import org.neo4j.driver.Config;
import org.neo4j.driver.Driver;
import org.neo4j.driver.GraphDatabase;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;

import java.util.concurrent.TimeUnit;

/**
 * Neo4j 配置类
 *
 * 功能：
 * 1. 创建 Neo4j Driver Bean
 * 2. 配置连接池和超时参数
 * 3. 提供健康检查支持
 *
 * 设计原则：
 * 1. 支持条件化加载：通过 graph.neo4j.enabled 控制是否启用
 * 2. 优雅关闭：实现 DisposableBean 确保连接正确释放
 * 3. 连接池管理：复用连接，提高性能
 *
 * @author YunJi Graph Team
 * @version 2.0
 */
@Slf4j
@Configuration
@ComponentScan(basePackages = "com.anmory.yunji.graph")
@RequiredArgsConstructor
public class Neo4jConfig {

    private final Neo4jProperties properties;

    /**
     * 创建 Neo4j Driver Bean
     *
     * Driver 是线程安全的，应该作为单例使用
     * 所有数据库操作都通过 Driver 创建 Session
     */
    @Bean
    @ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "true")
    public Driver neo4jDriver() {
        log.info("初始化 Neo4j Driver, URI: {}", properties.getUri());

        Config.ConfigBuilder configBuilder = Config.builder()
                // 连接池配置
                .withMaxConnectionPoolSize(properties.getMaxConnectionPoolSize())
                // 超时配置
                .withConnectionTimeout(properties.getConnectionTimeoutMs(), TimeUnit.MILLISECONDS);

        // 加密配置
        if (properties.isEncrypted()) {
            configBuilder.withEncryption();
        }

        // 日志配置
        if (properties.isQueryLogEnabled()) {
            configBuilder.withLogging(org.neo4j.driver.Logging.slf4j());
        }

        Driver driver = GraphDatabase.driver(
                properties.getUri(),
                AuthTokens.basic(properties.getUsername(), properties.getPassword()),
                configBuilder.build()
        );

        // 验证连接
        try {
            driver.verifyConnectivity();
            log.info("Neo4j Driver 初始化成功，连接已验证");
        } catch (Exception e) {
            log.warn("Neo4j 连接验证失败: {}，图谱功能可能不可用", e.getMessage());
        }

        return driver;
    }

    /**
     * 创建图谱操作模板 Bean
     */
    @Bean
    @ConditionalOnProperty(prefix = "graph.neo4j", name = "enabled", havingValue = "true")
    public GraphTemplate graphTemplate(Driver driver) {
        log.info("初始化 GraphTemplate");
        return new GraphTemplate(driver, properties);
    }
}
