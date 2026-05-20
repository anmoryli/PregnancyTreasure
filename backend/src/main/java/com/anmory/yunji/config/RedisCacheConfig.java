package com.anmory.yunji.config;

import org.springframework.cache.CacheManager;
import org.springframework.cache.annotation.CachingConfigurer;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.cache.concurrent.ConcurrentMapCacheManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * 本地内存缓存配置（替代 Redis）。
 * 用户、家庭成员等热点数据 TTL 通过定期清理或重启自动失效。
 */
@Configuration
@EnableCaching
public class RedisCacheConfig implements CachingConfigurer {

    @Bean
    public CacheManager cacheManager() {
        return new ConcurrentMapCacheManager("user", "familyMembers");
    }
}
