# Redis 缓存评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统的 Redis 缓存进行全面性能评估，确保在高并发场景下的缓存命中率、响应速度和内存使用效率，保障系统的稳定性和可扩展性。

---

## 二、核心评估指标

### 2.1 缓存性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 缓存命中率 | 缓存成功/总请求比例 | > 90% | `keyspace_hits / (keyspace_hits + keyspace_misses)` |
| 缓存穿透率 | 未命中且DB也无数据的比例 | < 1% | 业务日志统计 |
| 缓存雪崩检测 | 大量Key同时过期 | 0次/天 | 监控瞬时命中率骤降 |
| 缓存击穿检测 | 热点Key过期瞬间大量请求 | < 10次/天 | 监控Key过期时的QPS峰值 |
| 平均响应延迟 | 单次操作平均响应时间 | < 1ms | `redis-cli --latency` |
| 99分位延迟 | 99%请求的响应时间 | < 5ms | `redis-cli --latency-history` |

### 2.2 内存使用指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 内存使用率 | 已用内存/最大内存 | < 80% | `used_memory / maxmemory` |
| 内存碎片率 | 实际内存/分配内存 | 1.0-1.5 | `used_memory_rss / used_memory` |
| 键平均内存 | 每个Key平均占用 | < 1KB | `used_memory / keys` |
| 大Key检测 | 单Key超过10KB的数量 | = 0 | `redis-cli --bigkeys` |
| 过期键占比 | 设置了TTL的Key比例 | > 80% | `expires / keys` |
| 内存淘汰次数 | 触发淘汰策略的次数 | = 0 | `evicted_keys` |

### 2.3 连接与并发指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 连接数 | 当前客户端连接数 | < maxclients的50% | `connected_clients` |
| 连接使用率 | 当前连接/最大连接 | < 50% | `connected_clients / maxclients` |
| 拒绝连接数 | 因超限拒绝的连接数 | = 0 | `rejected_connections` |
| 阻塞客户端数 | 等待阻塞命令的客户端 | < 10 | `blocked_clients` |
| 连接输入缓冲 | 输入缓冲区总大小 | < 100MB | `client list` 统计 |
| 连接输出缓冲 | 输出缓冲区总大小 | < 100MB | `client list` 统计 |

### 2.4 持久化指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| RDB最近保存时间 | 上次RDB保存时间 | < 5分钟 | `rdb_last_save_time` |
| RDB保存状态 | 最近RDB是否成功 | ok | `rdb_last_bgsave_status` |
| RDBfork耗时 | RDB保存fork耗时 | < 1秒 | `rdb_last_bgsave_time_sec` |
| AOF最近重写时间 | 上次AOF重写时间 | < 10分钟 | `aof_last_rewrite_time_sec` |
| AOF当前大小 | AOF文件大小 | < 1GB | `aof_current_size` |
| AOF重写状态 | 最近AOF重写是否成功 | ok | `aof_last_bgrewrite_status` |

### 2.5 主从复制指标（如适用）

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 主从同步状态 | 主从是否正常同步 | connected | `master_link_status` |
| 主从延迟 | 从库落后主库的字节数 | < 1MB | `master_repl_offset - slave_repl_offset` |
| 从库连接数 | 连接的从库数量 | = 预期从库数 | `connected_slaves` |
| 复制积压缓冲 | 复制积压缓冲区大小 | < 100MB | `repl_backlog_size` |

### 2.6 集群指标（如适用）

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 集群状态 | 集群是否健康 | ok | `cluster_state` |
| 槽分配完整度 | 槽是否全部分配 | 16384/16384 | `cluster_slots_assigned` |
| 集群节点数 | 集群节点总数 | = 预期节点数 | `cluster_known_nodes` |
| 集群故障节点 | 失败的节点数 | = 0 | `cluster_stats_messages_fail` |

---

## 三、评估方法

### 3.1 实时监控采集脚本

```bash
#!/bin/bash
# ========================================
# Redis 性能快照采集脚本
# 执行频率：每1分钟
# ========================================

REDIS_HOST="175.24.205.213"
REDIS_PORT="6379"
REDIS_CLI="redis-cli -h $REDIS_HOST -p $REDIS_PORT"

echo "=== Redis 性能快照 $(date '+%Y-%m-%d %H:%M:%S') ==="

# 1. 基本信息
echo "--- 基本信息 ---"
$REDIS_CLI INFO server | grep -E "redis_version|uptime_in_days|connected_clients"

# 2. 内存使用
echo "--- 内存使用 ---"
$REDIS_CLI INFO memory | grep -E "used_memory_human|used_memory_rss_human|mem_fragmentation_ratio|maxmemory_human"

# 3. 统计信息
echo "--- 统计信息 ---"
$REDIS_CLI INFO stats | grep -E "total_connections_received|total_commands_processed|instantaneous_ops_per_sec|keyspace_hits|keyspace_misses|evicted_keys"

# 4. 持久化信息
echo "--- 持久化信息 ---"
$REDIS_CLI INFO persistence | grep -E "rdb_last_save_time|rdb_last_bgsave_status|rdb_last_bgsave_time_sec|aof_last_bgrewrite_status|aof_last_rewrite_time_sec"

# 5. 键空间信息
echo "--- 键空间信息 ---"
$REDIS_CLI INFO keyspace

# 6. 缓慢日志
echo "--- 最近慢日志 ---"
$REDIS_CLI SLOWLOG GET 10

# 7. 客户端连接
echo "--- 客户端连接 TOP 10 ---"
$REDIS_CLI CLIENT LIST | awk '{print $2}' | cut -d= -f2 | sort | uniq -c | sort -rn | head -10
```

### 3.2 缓存命中率计算

```bash
#!/bin/bash
# 计算 Redis 缓存命中率

REDIS_CLI="redis-cli -h 175.24.205.213 -p 6379"

# 获取命中率相关指标
HITS=$($REDIS_CLI INFO stats | grep keyspace_hits | cut -d: -f2 | tr -d '\r')
MISSES=$REDIS_CLI INFO stats | grep keyspace_misses | cut -d: -f2 | tr -d '\r')

# 计算命中率
if [ -n "$HITS" ] && [ -n "$MISSES" ]; then
    TOTAL=$((HITS + MISSES))
    if [ $TOTAL -gt 0 ]; then
        HIT_RATE=$(echo "scale=4; $HITS / $TOTAL * 100" | bc)
        echo "缓存命中率: $HIT_RATE%"
        echo "命中次数: $HITS"
        echo "未命中次数: $MISSES"
    else
        echo "暂无数据"
    fi
fi
```

### 3.3 大Key检测脚本

```bash
#!/bin/bash
# 大Key检测脚本

REDIS_CLI="redis-cli -h 175.24.205.213 -p 6379"

echo "=== 大Key检测结果 ==="

# 使用 --bigkeys 扫描
$REDIS_CLI --bigkeys -i 0.01

# 查找大于 10KB 的 String Key
echo ""
echo "=== 自定义大Key检测 (>10KB) ==="
for key in $($REDIS_CLI SCAN 0 COUNT 1000 | tail -n +2); do
    type=$($REDIS_CLI TYPE $key)
    if [ "$type" = "string" ]; then
        size=$($REDIS_CLI STRLEN $key)
        if [ $size -gt 10240 ]; then
            echo "String Key: $key, Size: $((size/1024))KB"
        fi
    fi
done
```

### 3.4 延迟检测

```bash
#!/bin/bash
# Redis 延迟检测

REDIS_HOST="175.24.205.213"
REDIS_PORT="6379"

echo "=== Redis 延迟检测 ==="

# 1. 网络延迟
echo "--- 网络延迟 ---"
redis-cli -h $REDIS_HOST -p $REDIS_PORT --latency

# 2. 延迟历史 (采样100次)
echo ""
echo "--- 延迟历史 (采样100次) ---"
redis-cli -h $REDIS_HOST -p $REDIS_PORT --latency-history -i 100

# 3. 内部延迟检测
echo ""
echo "--- 内部延迟 ---"
redis-cli -h $REDIS_HOST -p $REDIS_PORT DEBUG SLEEP 0.1
```

### 3.5 内存分析脚本

```bash
#!/bin/bash
# Redis 内存使用分析

REDIS_CLI="redis-cli -h 175.24.205.213 -p 6379"

echo "=== Redis 内存详细分析 ==="

# 获取内存信息
MEMORY_INFO=$($REDIS_CLI INFO memory)

echo "$MEMORY_INFO" | while read line; do
    case $line in
        used_memory:*) echo "已用内存: $(echo $line | cut -d: -f2 | awk '{printf "%.2f MB", $1/1024/1024}')" ;;
        used_memory_rss:*) echo "RSS内存: $(echo $line | cut -d: -f2 | awk '{printf "%.2f MB", $1/1024/1024}')" ;;
        used_memory_peak:*) echo "内存峰值: $(echo $line | cut -d: -f2 | awk '{printf "%.2f MB", $1/1024/1024}')" ;;
        mem_fragmentation_ratio:*) echo "内存碎片率: $(echo $line | cut -d: -f2)" ;;
        mem_allocator:*) echo "内存分配器: $(echo $line | cut -d: -f2)" ;;
    esac
done

# 分析键的内存使用
echo ""
echo "=== 键内存使用统计 ==="
$REDIS_CLI MEMORY USAGE user:1
$REDIS_CLI MEMORY USAGE familyMembers:1
```

---

## 四、孕期宝——多模态情感记忆智能胎语时光系统业务缓存配置评估

### 4.1 当前缓存配置分析

**配置文件**: `RedisCacheConfig.java`

```java
// 当前配置
@Configuration
@EnableCaching
public class RedisCacheConfig {

    // 默认缓存配置
    @Bean
    public RedisCacheManager cacheManager(RedisConnectionFactory factory) {
        RedisCacheConfiguration config = RedisCacheConfiguration.defaultCacheConfig()
            .entryTtl(Duration.ofMinutes(10))  // 默认TTL 10分钟
            .serializeValuesWith(RedisSerializationContext.SerializationPair
                .fromSerializer(new GenericJackson2JsonRedisSerializer()));

        // user缓存专用配置
        RedisCacheConfiguration userConfig = config
            .entryTtl(Duration.ofMinutes(10))
            .serializeValuesWith(/* User序列化器 */);

        // familyMembers缓存专用配置
        RedisCacheConfiguration familyConfig = config
            .entryTtl(Duration.ofMinutes(5));

        Map<String, RedisCacheConfiguration> cacheConfigs = new HashMap<>();
        cacheConfigs.put("user", userConfig);
        cacheConfigs.put("familyMembers", familyConfig);

        return RedisCacheManager.builder(factory)
            .cacheDefaults(config)
            .withInitialCacheConfigurations(cacheConfigs)
            .build();
    }
}
```

### 4.2 缓存策略评估

| 缓存名称 | TTL | 适用场景 | 评估结果 | 建议优化 |
|---------|-----|---------|---------|---------|
| user | 10分钟 | 用户基本信息 | 🟢 合理 | 添加主动失效机制 |
| familyMembers | 5分钟 | 家庭成员列表 | 🟢 合理 | 考虑增加随机偏移 |
| 默认缓存 | 10分钟 | 通用缓存 | 🟡 可优化 | 根据业务差异化配置 |
| AI对话上下文 | 未配置 | 对话历史 | 🔴 需优化 | 建议配置缓存 |

### 4.3 容错机制评估

**当前实现**: `CacheErrorHandler`

```java
// 当前容错实现
@Override
public CacheErrorHandler errorHandler() {
    return new CacheErrorHandler() {
        @Override
        public void handleCacheGetError(RuntimeException exception, Cache cache, Object key) {
            // Redis故障时静默降级到MySQL
            log.warn("Redis get error, fallback to DB: {}", exception.getMessage());
        }

        @Override
        public void handleCachePutError(RuntimeException exception, Cache cache, Object key, Object value) {
            log.warn("Redis put error: {}", exception.getMessage());
        }
        // ... 其他方法
    };
}
```

**评估结果**: 🟢 优秀 - 实现了完善的降级机制

---

## 五、评估评分标准

### 5.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| 缓存命中率 | 30% | >95% | >90% | >80% | ≤80% |
| 响应延迟 | 25% | P99<1ms | P99<5ms | P99<10ms | P99≥10ms |
| 内存使用 | 20% | 使用率<60%, 无大Key | 使用率<80%, 大Key<5 | 使用率<90%, 大Key<20 | 使用率≥90% 或 大Key≥20 |
| 连接管理 | 15% | 使用率<30%, 无阻塞 | 使用率<50%, 阻塞<5 | 使用率<70%, 阻塞<20 | 使用率≥70% 或 阻塞≥20 |
| 持久化 | 10% | RDB/AOF都正常, fork<500ms | RDB/AOF都正常, fork<1s | 单持久化正常 | 持久化异常 |

### 5.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | 缓存系统运行良好 | 保持现状，定期巡检 |
| 🟡 中风险 | 70-84 | 部分指标接近阈值 | 优化配置，1周内执行 |
| 🟠 高风险 | 60-69 | 性能下降，需优化 | 立即优化，24小时内处理 |
| 🔴 严重风险 | <60 | 存在严重问题 | 紧急处理，考虑扩容 |

---

## 六、优化建议

### 6.1 缓存穿透防护

```java
// 方案1: 布隆过滤器
@Service
public class BloomFilterService {

    private final BloomFilter<String> userBloomFilter;

    public BloomFilterService() {
        this.userBloomFilter = BloomFilter.create(
            Funnels.stringFunnel(Charset.defaultCharset()),
            1000000,  // 预计元素数量
            0.01      // 误判率
        );
    }

    public boolean mightContain(String key) {
        return userBloomFilter.mightContain(key);
    }
}

// 方案2: 空值缓存
@Cacheable(value = "user", key = "#id", unless = "#result == null")
public User getUserById(Long id) {
    User user = userMapper.selectById(id);
    if (user == null) {
        // 缓存空对象，短TTL
        cacheManager.getCache("user").put(id, NullValue.INSTANCE);
    }
    return user;
}
```

### 6.2 缓存雪崩防护

```java
// 方案: TTL随机偏移
@Service
public class CacheService {

    private final Random random = new Random();

    public void setWithRandomExpire(String key, Object value, long baseExpireSeconds) {
        // 基础时间 + 随机偏移(0-20%)
        long randomOffset = (long) (baseExpireSeconds * 0.2 * random.nextDouble());
        long expireSeconds = baseExpireSeconds + randomOffset;

        redisTemplate.opsForValue().set(key, value, expireSeconds, TimeUnit.SECONDS);
    }
}
```

### 6.3 缓存击穿防护

```java
// 方案: 分布式锁 + 双重检查
@Service
public class CachePenetrationService {

    @Autowired
    private RedissonClient redissonClient;

    public User getUserWithLock(Long userId) {
        String cacheKey = "user:" + userId;

        // 1. 先查缓存
        User user = (User) redisTemplate.opsForValue().get(cacheKey);
        if (user != null) {
            return user;
        }

        // 2. 获取分布式锁
        RLock lock = redissonClient.getLock("lock:user:" + userId);
        try {
            if (lock.tryLock(10, 30, TimeUnit.SECONDS)) {
                // 3. 双重检查
                user = (User) redisTemplate.opsForValue().get(cacheKey);
                if (user != null) {
                    return user;
                }

                // 4. 查数据库
                user = userMapper.selectById(userId);

                // 5. 写缓存
                if (user != null) {
                    redisTemplate.opsForValue().set(cacheKey, user, 10, TimeUnit.MINUTES);
                }

                return user;
            }
        } finally {
            if (lock.isHeldByCurrentThread()) {
                lock.unlock();
            }
        }

        return null;
    }
}
```

### 6.4 连接池优化配置

```yaml
# application.yml Redis连接池优化配置
spring:
  data:
    redis:
      host: ${REDIS_HOST:175.24.205.213}
      port: ${REDIS_PORT:6379}
      timeout: 3000ms
      lettuce:
        pool:
          max-active: 16      # 最大连接数（原8，建议增加）
          max-idle: 8         # 最大空闲连接
          min-idle: 4         # 最小空闲连接（原0，建议增加）
          max-wait: 3000ms    # 获取连接最大等待时间
        shutdown-timeout: 100ms
```

---

## 七、评估报告模板

### Redis 缓存性能评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**Redis版本**: 7.x
**部署模式**: 单机/主从/集群

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| 缓存命中率 | XX | 🟢/🟡/🟠/🔴 |
| 响应延迟 | XX | 🟢/🟡/🟠/🔴 |
| 内存使用 | XX | 🟢/🟡/🟠/🔴 |
| 连接管理 | XX | 🟢/🟡/🟠/🔴 |
| 持久化 | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. 关键指标详情

```
缓存命中率: XX%
平均响应延迟: XX ms
P99响应延迟: XX ms
内存使用率: XX%
连接数: XX
慢日志条数: XX
```

#### 3. 发现的问题

| 序号 | 问题描述 | 严重程度 | 影响范围 |
|-----|---------|---------|---------|
| 1 | XXX | 高/中/低 | XXX |

#### 4. 优化建议

| 序号 | 优化建议 | 预期效果 | 优先级 |
|-----|---------|---------|-------|
| 1 | XXX | XXX | P0/P1/P2 |

---

## 八、监控告警配置

### Prometheus 告警规则

```yaml
groups:
  - name: redis_alerts
    rules:
      - alert: RedisCacheHitRateLow
        expr: |
          redis_keyspace_hits_total / (redis_keyspace_hits_total + redis_keyspace_misses_total) < 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Redis缓存命中率过低"
          description: "当前命中率: {{ $value | humanizePercentage }}"

      - alert: RedisMemoryUsageHigh
        expr: redis_memory_used_bytes / redis_memory_max_bytes > 0.85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Redis内存使用率过高"
          description: "内存使用率: {{ $value | humanizePercentage }}"

      - alert: RedisConnectionPoolExhausted
        expr: redis_connected_clients / redis_maxclients > 0.8
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Redis连接数接近上限"
          description: "连接使用率: {{ $value | humanizePercentage }}"

      - alert: RedisLatencyHigh
        expr: redis_latency_seconds > 0.01
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Redis延迟过高"
          description: "当前延迟: {{ $value | humanizeDuration }}"

      - alert: RedisEvictedKeys
        expr: increase(redis_evicted_keys_total[5m]) > 0
        labels:
          severity: warning
        annotations:
          summary: "Redis触发内存淘汰"
          description: "5分钟内淘汰Key数: {{ $value }}"
```

---

## 九、孕期宝——多模态情感记忆智能胎语时光系统业务缓存基线

### 9.1 业务缓存性能要求

| 业务场景 | 缓存Key前缀 | QPS要求 | 命中率要求 | 平均延迟 |
|---------|-----------|--------|----------|---------|
| 用户登录 | user: | 500 | > 95% | < 1ms |
| 家庭成员 | familyMembers: | 300 | > 90% | < 1ms |
| AI对话 | conversation: | 200 | > 85% | < 2ms |
| 备忘录 | memo: | 100 | > 80% | < 2ms |

### 9.2 推荐缓存Key规范

```
# Key命名规范
{业务模块}:{具体标识}:{ID}

# 示例
user:info:12345
user:token:abc123
familyMembers:1
conversation:123:messages
memo:user:123:list
```

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
