# MySQL 数据库评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统的 MySQL 数据库进行全面性能评估，确保在高并发场景下的稳定性、响应速度和数据一致性。

---

## 二、核心评估指标

### 2.1 查询性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| QPS (Queries Per Second) | 每秒查询数 | 生产环境 ≥ 1000，峰值 ≥ 3000 | `SHOW GLOBAL STATUS LIKE 'Questions'` |
| TPS (Transactions Per Second) | 每秒事务数 | ≥ 500 | `SHOW GLOBAL STATUS LIKE 'Com_commit' + 'Com_rollback'` |
| 慢查询比例 | 慢查询占总查询比例 | < 1% | `Slow_queries / Questions` |
| 平均查询延迟 | 单次查询平均响应时间 | < 10ms | `pt-query-digest` 分析 |
| 95分位查询延迟 | 95%查询的响应时间 | < 50ms | 慢查询日志分析 |

### 2.2 连接池性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 连接池使用率 | 活跃连接/最大连接 | < 80% | HikariCP metrics |
| 连接等待时间 | 获取连接的平均等待时间 | < 5ms | `connection-timeout` 监控 |
| 连接泄漏检测 | 未释放的连接数 | = 0 | `leak-detection-threshold` |
| 空闲连接数 | 连接池中空闲连接 | ≥ min-idle | HikariCP metrics |

**当前配置参考** (`application.yml`):
```yaml
spring:
  datasource:
    hikari:
      connection-timeout: 20000        # 连接超时 20秒
      initialization-fail-timeout: -1  # 初始化失败不超时
      minimum-idle: 5                  # 最小空闲连接
      maximum-pool-size: 20            # 最大连接数
```

### 2.3 索引效率指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 索引命中率 | 索引扫描/全表扫描比例 | > 95% | `Handler_read_first / Handler_read_next` |
| 全表扫描次数 | 无索引查询次数 | < 100/小时 | `SHOW GLOBAL STATUS LIKE 'Select_scan'` |
| 临时表创建率 | 查询创建临时表比例 | < 5% | `Created_tmp_tables / Questions` |
| 磁盘临时表比例 | 磁盘临时表/总临时表 | < 10% | `Created_tmp_disk_tables / Created_tmp_tables` |
| 索引冗余度 | 未使用索引占比 | < 10% | `sys.schema_unused_indexes` |

### 2.4 缓冲池性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| Buffer Pool 命中率 | 内存读取命中率 | > 99% | `Innodb_buffer_pool_read_requests / (Innodb_buffer_pool_read_requests + Innodb_buffer_pool_reads)` |
| Buffer Pool 使用率 | 已使用/总大小 | 70%-90% | `SHOW ENGINE INNODB STATUS` |
| 脏页比例 | 未刷盘的脏页占比 | < 75% | `Innodb_buffer_pool_pages_dirty / Innodb_buffer_pool_pages_total` |
| 页面读取延迟 | 单次页面读取时间 | < 1ms | `Innodb_buffer_pool_wait_free` |

### 2.5 锁与事务指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 锁等待次数 | 等待锁的次数 | < 10/分钟 | `Innodb_row_lock_waits` |
| 平均锁等待时间 | 每次锁等待平均时间 | < 50ms | `Innodb_row_lock_time_avg` |
| 死锁次数 | 死锁发生次数 | = 0 | `Innodb_deadlocks` |
| 事务回滚率 | 回滚事务/总事务 | < 1% | `Com_rollback / (Com_commit + Com_rollback)` |
| 长事务检测 | 超过60秒的事务 | = 0 | `information_schema.innodb_trx` |

### 2.6 主从复制指标（如适用）

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 主从延迟 | Seconds_Behind_Master | < 1s | `SHOW SLAVE STATUS` |
| 复制线程状态 | SQL/IO线程运行状态 | Yes | `SHOW SLAVE STATUS` |
| 中继日志积压 | Relay Log 大小 | < 100MB | `Relay_Log_Space` |
| 复制错误次数 | 复制错误计数 | = 0 | `Last_Errno` |

---

## 三、评估方法

### 3.1 实时监控采集脚本

```sql
-- ========================================
-- MySQL 性能快照采集脚本
-- 执行频率：每5分钟
-- ========================================

-- 1. 全局状态快照
SELECT
    VARIABLE_NAME,
    VARIABLE_VALUE,
    NOW() as snapshot_time
FROM performance_schema.global_status
WHERE VARIABLE_NAME IN (
    'Questions',
    'Queries',
    'Slow_queries',
    'Connections',
    'Aborted_connects',
    'Aborted_clients',
    'Bytes_received',
    'Bytes_sent',
    'Com_commit',
    'Com_rollback',
    'Select_scan',
    'Select_full_join',
    'Created_tmp_tables',
    'Created_tmp_disk_tables',
    'Innodb_row_lock_waits',
    'Innodb_row_lock_time',
    'Innodb_row_lock_time_avg',
    'Innodb_deadlocks',
    'Innodb_buffer_pool_read_requests',
    'Innodb_buffer_pool_reads',
    'Innodb_buffer_pool_pages_dirty',
    'Innodb_buffer_pool_pages_total'
);

-- 2. 当前连接状态
SELECT
    COUNT(*) as total_connections,
    SUM(CASE WHEN command != 'Sleep' THEN 1 ELSE 0 END) as active_connections,
    SUM(CASE WHEN time > 60 THEN 1 ELSE 0 END) as long_running_connections
FROM information_schema.processlist;

-- 3. 长事务检测
SELECT
    trx_id,
    trx_state,
    trx_started,
    TIMESTAMPDIFF(SECOND, trx_started, NOW()) as running_seconds,
    trx_mysql_thread_id,
    trx_query
FROM information_schema.innodb_trx
WHERE TIMESTAMPDIFF(SECOND, trx_started, NOW()) > 60;

-- 4. 锁等待检测
SELECT
    r.trx_id as waiting_trx_id,
    r.trx_mysql_thread_id as waiting_thread,
    r.trx_query as waiting_query,
    b.trx_id as blocking_trx_id,
    b.trx_mysql_thread_id as blocking_thread,
    b.trx_query as blocking_query
FROM information_schema.innodb_lock_waits w
JOIN information_schema.innodb_trx b ON b.trx_id = w.blocking_trx_id
JOIN information_schema.innodb_trx r ON r.trx_id = w.requesting_trx_id;

-- 5. 慢查询统计（最近1小时）
SELECT
    digest_text,
    count_star as exec_count,
    avg_timer_wait/1000000000 as avg_latency_ms,
    max_timer_wait/1000000000 as max_latency_ms,
    sum_rows_examined,
    sum_rows_sent
FROM performance_schema.events_statements_summary_by_digest
WHERE last_seen > DATE_SUB(NOW(), INTERVAL 1 HOUR)
ORDER BY sum_timer_wait DESC
LIMIT 20;
```

### 3.2 索引优化评估脚本

```sql
-- ========================================
-- 索引健康度评估
-- ========================================

-- 1. 查找冗余索引
SELECT
    table_schema,
    table_name,
    redundant_index_name,
    dominant_index_name
FROM sys.schema_redundant_indexes;

-- 2. 查找未使用索引
SELECT
    object_schema,
    object_name,
    index_name
FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE index_name IS NOT NULL
  AND count_star = 0
  AND object_schema = 'yunfu'
ORDER BY object_schema, object_name;

-- 3. 查找缺失索引建议
SELECT
    table_schema,
    table_name,
    suggested_index_columns,
    estimated_impact
FROM sys.schema_index_usage_advisor;

-- 4. 全表扫描查询
SELECT
    query_sample_text,
    query_sample_seen,
    no_index_used_count,
    no_good_index_used_count
FROM performance_schema.events_statements_summary_by_digest
WHERE no_index_used_count > 0
  OR no_good_index_used_count > 0
ORDER BY no_index_used_count DESC
LIMIT 10;

-- 5. 表统计信息检查
SELECT
    table_schema,
    table_name,
    table_rows,
    ROUND(data_length/1024/1024, 2) as data_mb,
    ROUND(index_length/1024/1024, 2) as index_mb,
    ROUND(data_free/1024/1024, 2) as free_mb,
    auto_increment,
    table_comment
FROM information_schema.tables
WHERE table_schema = 'yunfu'
ORDER BY data_length DESC;
```

### 3.3 性能基准测试脚本

```sql
-- ========================================
-- 关键业务查询性能基准测试
-- ========================================

-- 测试1: 用户登录查询
EXPLAIN ANALYZE
SELECT * FROM user WHERE phone = '13800138000';

-- 测试2: 备忘录列表查询
EXPLAIN ANALYZE
SELECT * FROM memo WHERE user_id = 1 ORDER BY create_time DESC LIMIT 20;

-- 测试3: 家庭成员查询
EXPLAIN ANALYZE
SELECT fm.*, f.family_name
FROM family_member fm
JOIN family f ON fm.family_id = f.id
WHERE fm.user_id = 1;

-- 测试4: 会话消息查询
EXPLAIN ANALYZE
SELECT * FROM message
WHERE conversation_id = 1
ORDER BY create_time DESC
LIMIT 50;

-- 测试5: 产检报告查询
EXPLAIN ANALYZE
SELECT * FROM check_report WHERE user_id = 1 ORDER BY check_date DESC;

-- 测试6: AI对话上下文检索（关联查询）
EXPLAIN ANALYZE
SELECT m.*, c.title
FROM message m
JOIN conversation c ON m.conversation_id = c.id
WHERE c.user_id = 1 AND m.role = 'assistant'
ORDER BY m.create_time DESC
LIMIT 10;
```

---

## 四、评估评分标准

### 4.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| 查询性能 | 25% | QPS≥3000, 慢查询<0.5% | QPS≥1500, 慢查询<1% | QPS≥500, 慢查询<5% | QPS<500 或 慢查询>5% |
| 连接池效率 | 20% | 使用率<60%, 等待<1ms | 使用率<80%, 等待<5ms | 使用率<90%, 等待<20ms | 使用率≥90% 或 等待>20ms |
| 索引效率 | 20% | 命中率>99%, 无全表扫描 | 命中率>95%, 全表扫描<50/h | 命中率>90%, 全表扫描<200/h | 命中率≤90% 或 全表扫描>200/h |
| 缓冲池性能 | 15% | 命中率>99.5% | 命中率>99% | 命中率>95% | 命中率≤95% |
| 锁与事务 | 10% | 无锁等待, 无死锁 | 锁等待<10/min, 无死锁 | 锁等待<50/min, 无死锁 | 有死锁 或 锁等待>50/min |
| 主从复制 | 10% | 延迟<0.1s | 延迟<1s | 延迟<10s | 延迟≥10s |

### 4.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | 系统运行良好，性能指标优秀 | 保持现状，定期巡检 |
| 🟡 中风险 | 70-84 | 部分指标接近阈值，需关注 | 制定优化计划，1周内执行 |
| 🟠 高风险 | 60-69 | 多项指标不达标，性能下降 | 立即优化，24小时内处理 |
| 🔴 严重风险 | <60 | 系统存在严重性能问题 | 紧急处理，暂停新功能上线 |

---

## 五、优化建议模板

### 5.1 慢查询优化流程

```
1. 识别慢查询
   - 开启慢查询日志: slow_query_log = ON
   - 设置阈值: long_query_time = 1

2. 分析执行计划
   - EXPLAIN ANALYZE [SQL语句]
   - 关注 type、key、rows、Extra 字段

3. 优化策略
   - 添加合适索引
   - 改写SQL避免全表扫描
   - 分解大查询为小查询
   - 使用覆盖索引

4. 验证效果
   - 对比优化前后的执行时间
   - 确保索引被正确使用
```

### 5.2 连接池调优参数

| 参数 | 推荐值 | 说明 |
|-----|-------|------|
| maximum-pool-size | CPU核心数 * 2 + 磁盘数 | 最大连接数 |
| minimum-idle | 与 maximum 相同 | 最小空闲连接，减少连接创建开销 |
| connection-timeout | 20000ms | 获取连接超时时间 |
| idle-timeout | 600000ms | 空闲连接存活时间 |
| max-lifetime | 1800000ms | 连接最大存活时间 |
| leak-detection-threshold | 60000ms | 连接泄漏检测阈值 |

### 5.3 关键配置参数

```ini
[mysqld]
# InnoDB 配置
innodb_buffer_pool_size = 物理内存的 70%
innodb_log_file_size = 1G
innodb_flush_log_at_trx_commit = 1
innodb_flush_method = O_DIRECT

# 连接配置
max_connections = 500
wait_timeout = 28800
interactive_timeout = 28800

# 慢查询配置
slow_query_log = ON
long_query_time = 1
slow_query_log_file = /var/log/mysql/slow.log

# 日志配置
log_error = /var/log/mysql/error.log
log_queries_not_using_indexes = ON
```

---

## 六、评估报告模板

### MySQL 性能评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**数据库版本**: MySQL 8.0.x
**数据库规模**: XX GB，XX 张表，XX 万行数据

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| 查询性能 | XX | 🟢/🟡/🟠/🔴 |
| 连接池效率 | XX | 🟢/🟡/🟠/🔴 |
| 索引效率 | XX | 🟢/🟡/🟠/🔴 |
| 缓冲池性能 | XX | 🟢/🟡/🟠/🔴 |
| 锁与事务 | XX | 🟢/🟡/🟠/🔴 |
| 主从复制 | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. 关键指标详情

```
[填写具体采集的指标数据]
```

#### 3. 发现的问题

| 序号 | 问题描述 | 严重程度 | 影响范围 |
|-----|---------|---------|---------|
| 1 | XXX | 高/中/低 | XXX |

#### 4. 优化建议

| 序号 | 优化建议 | 预期效果 | 优先级 |
|-----|---------|---------|-------|
| 1 | XXX | XXX | P0/P1/P2 |

#### 5. 后续计划

- [ ] 优化项1
- [ ] 优化项2

---

## 七、监控告警配置

### Prometheus 告警规则

```yaml
groups:
  - name: mysql_alerts
    rules:
      - alert: MySQLSlowQueriesHigh
        expr: rate(mysql_global_status_slow_queries[5m]) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "MySQL慢查询数量过高"
          description: "慢查询速率: {{ $value }}/秒"

      - alert: MySQLConnectionPoolExhausted
        expr: mysql_connection_pool_usage > 0.9
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "MySQL连接池即将耗尽"
          description: "连接池使用率: {{ $value | humanizePercentage }}"

      - alert: MySQLReplicationLag
        expr: mysql_replication_lag_seconds > 10
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "MySQL主从复制延迟过高"
          description: "复制延迟: {{ $value }}秒"

      - alert: MySQLDeadlockDetected
        expr: increase(mysql_global_status_innodb_deadlocks[5m]) > 0
        labels:
          severity: critical
        annotations:
          summary: "MySQL检测到死锁"
          description: "5分钟内发生死锁次数: {{ $value }}"
```

---

## 八、附录：孕期宝——多模态情感记忆智能胎语时光系统业务表性能基线

### 8.1 核心表性能要求

| 表名 | 预估数据量 | 查询QPS要求 | 写入TPS要求 | 平均响应时间 |
|-----|----------|-----------|-----------|------------|
| user | 10万 | 500 | 50 | < 5ms |
| memo | 100万 | 1000 | 200 | < 10ms |
| message | 1000万 | 2000 | 500 | < 10ms |
| conversation | 50万 | 500 | 100 | < 5ms |
| check_report | 20万 | 100 | 50 | < 20ms |
| family | 10万 | 200 | 50 | < 5ms |
| family_member | 30万 | 300 | 100 | < 5ms |

### 8.2 推荐索引清单

```sql
-- 用户表索引
ALTER TABLE user ADD INDEX idx_phone (phone);
ALTER TABLE user ADD INDEX idx_create_time (create_time);

-- 备忘录表索引
ALTER TABLE memo ADD INDEX idx_user_create (user_id, create_time);
ALTER TABLE memo ADD INDEX idx_user_type (user_id, memo_type);

-- 消息表索引
ALTER TABLE message ADD INDEX idx_conversation_time (conversation_id, create_time);
ALTER TABLE message ADD INDEX idx_create_time (create_time);

-- 会话表索引
ALTER TABLE conversation ADD INDEX idx_user_update (user_id, update_time);

-- 产检报告索引
ALTER TABLE check_report ADD INDEX idx_user_date (user_id, check_date);

-- 家庭成员索引
ALTER TABLE family_member ADD INDEX idx_user_family (user_id, family_id);
ALTER TABLE family_member ADD INDEX idx_family_role (family_id, role);
```

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
