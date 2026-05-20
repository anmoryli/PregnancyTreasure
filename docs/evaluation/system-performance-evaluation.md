# 系统性能参数评估方案

## 一、评估目标

对孕期宝——多模态情感记忆智能胎语时光系统系统进行全面性能评估，包括API响应时间、并发处理能力、吞吐量、资源利用率等关键指标，确保系统在生产环境中的稳定性和可扩展性。

---

## 二、核心评估指标

### 2.1 API 性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 响应时间(P50) | 50%请求的响应时间 | < 100ms | APM监控 |
| 响应时间(P95) | 95%请求的响应时间 | < 500ms | APM监控 |
| 响应时间(P99) | 99%请求的响应时间 | < 1000ms | APM监控 |
| 错误率 | 失败请求占比 | < 0.1% | 错误日志统计 |
| 吞吐量(RPS) | 每秒请求数 | ≥ 500 | Nginx/网关统计 |
| 接口可用性 | 接口正常服务时间比例 | > 99.9% | 监控系统 |

### 2.2 并发处理指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 最大并发用户数 | 系统支持的最大在线用户 | ≥ 5000 | 压力测试 |
| 并发请求处理能力 | 同时处理的请求数 | ≥ 200 | 压力测试 |
| 请求队列长度 | 等待处理的请求数 | < 100 | Tomcat监控 |
| 连接池使用率 | 连接池占用比例 | < 80% | HikariCP监控 |
| 线程池使用率 | 线程池占用比例 | < 80% | Tomcat监控 |
| 请求超时率 | 超时请求占比 | < 0.01% | 日志统计 |

### 2.3 JVM 性能指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 堆内存使用率 | 堆内存占用比例 | < 80% | JMX监控 |
| GC频率 | GC发生频率 | Young GC < 10次/分钟 | GC日志 |
| GC停顿时间 | GC导致的STW时间 | < 100ms | GC日志 |
| Full GC频率 | Full GC发生频率 | < 1次/小时 | GC日志 |
| 堆外内存使用 | 直接内存使用量 | < 1GB | JMX监控 |
| 线程数 | 活跃线程数量 | < 500 | JMX监控 |

### 2.4 CPU 与内存指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| CPU使用率 | CPU占用比例 | < 70% | 系统监控 |
| CPU负载 | 系统负载（1/5/15分钟） | < 核心数 | 系统监控 |
| 内存使用率 | 系统内存占用比例 | < 80% | 系统监控 |
| 交换分区使用 | Swap使用量 | = 0 | 系统监控 |
| 上下文切换次数 | 进程切换频率 | < 10000/秒 | 系统监控 |
| 中断次数 | 硬件中断频率 | < 5000/秒 | 系统监控 |

### 2.5 磁盘 I/O 指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 磁盘使用率 | 磁盘空间占用比例 | < 80% | df命令 |
| IOPS | 每秒IO操作数 | < 阈值的80% | iostat |
| 磁盘读写速率 | 读写吞吐量 | < 阈值的80% | iostat |
| IO等待时间 | IO等待占比 | < 20% | iostat |
| 磁盘队列深度 | 待处理IO请求数 | < 32 | iostat |

### 2.6 网络指标

| 指标名称 | 说明 | 评估标准 | 采集方式 |
|---------|------|---------|---------|
| 网络带宽使用率 | 带宽占用比例 | < 70% | 网络监控 |
| TCP连接数 | 当前TCP连接数 | < 65535 | netstat |
| 连接建立速率 | 新建连接速率 | < 1000/秒 | 网络监控 |
| 丢包率 | 网络丢包比例 | < 0.01% | 网络监控 |
| 网络延迟 | 网络往返时间 | < 10ms | ping/监控 |
| DNS解析时间 | DNS解析延迟 | < 50ms | 监控 |

---

## 三、评估方法

### 3.1 JVM 性能监控脚本

```bash
#!/bin/bash
# ========================================
# JVM 性能监控脚本
# ========================================

JAVA_PID=$(pgrep -f "yunji")

echo "=== JVM 性能快照 $(date '+%Y-%m-%d %H:%M:%S') ==="

# 1. 堆内存使用
echo "--- 堆内存使用 ---"
jstat -gc $JAVA_PID

# 2. GC统计
echo ""
echo "--- GC统计 ---"
jstat -gcutil $JAVA_PID

# 3. 类加载统计
echo ""
echo "--- 类加载统计 ---"
jstat -class $JAVA_PID

# 4. 编译统计
echo ""
echo "--- JIT编译统计 ---"
jstat -compiler $JAVA_PID

# 5. 线程堆栈
echo ""
echo "--- 线程概要 ---"
jstack $JAVA_PID | grep "^\"" | wc -l
echo "总线程数: $(jstack $JAVA_PID | grep -c "^\")"

# 6. 堆内存详情
echo ""
echo "--- 堆内存详情 ---"
jmap -heap $JAVA_PID
```

### 3.2 系统资源监控脚本

```bash
#!/bin/bash
# ========================================
# 系统资源监控脚本
# ========================================

echo "=== 系统资源快照 $(date '+%Y-%m-%d %H:%M:%S') ==="

# 1. CPU使用率
echo "--- CPU使用率 ---"
top -bn1 | head -5

# 2. 内存使用
echo ""
echo "--- 内存使用 ---"
free -h

# 3. 磁盘使用
echo ""
echo "--- 磁盘使用 ---"
df -h | grep -E "^/dev|^Filesystem"

# 4. 磁盘IO
echo ""
echo "--- 磁盘IO (每秒) ---"
iostat -x 1 3 | tail -n +4

# 5. 网络连接
echo ""
echo "--- 网络连接统计 ---"
netstat -s | head -20

# 6. TCP连接状态
echo ""
echo "--- TCP连接状态 ---"
netstat -n | awk '/^tcp/ {print $6}' | sort | uniq -c

# 7. 系统负载
echo ""
echo "--- 系统负载 ---"
cat /proc/loadavg

# 8. 进程资源使用TOP10
echo ""
echo "--- CPU占用TOP10 ---"
ps aux --sort=-%cpu | head -11

echo ""
echo "--- 内存占用TOP10 ---"
ps aux --sort=-%mem | head -11
```

### 3.3 JMeter 压力测试配置

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!--
  孕期宝——多模态情感记忆智能胎语时光系统系统压力测试计划
  测试场景：用户登录 + 备忘录列表查询
-->
<jmeterTestPlan version="1.2">
  <hashTree>
    <TestPlan guiclass="TestPlanGui" testclass="TestPlan" testname="孕期宝——多模态情感记忆智能胎语时光系统压力测试">
      <elementProp name="TestPlan.user_defined_variables" elementType="Arguments">
        <collectionProp name="Arguments.arguments">
          <elementProp name="BASE_URL" elementType="Argument">
            <stringProp name="Argument.name">BASE_URL</stringProp>
            <stringProp name="Argument.value">http://localhost:8080</stringProp>
          </elementProp>
        </collectionProp>
      </elementProp>
    </TestPlan>
    <hashTree>
      <ThreadGroup guiclass="ThreadGroupGui" testclass="ThreadGroup" testname="并发用户测试">
        <stringProp name="ThreadGroup.num_threads">200</stringProp>
        <stringProp name="ThreadGroup.ramp_time">60</stringProp>
        <boolProp name="ThreadGroup.scheduler">true</boolProp>
        <stringProp name="ThreadGroup.duration">300</stringProp>
      </ThreadGroup>
      <hashTree>
        <!-- 用户登录接口 -->
        <HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" testname="用户登录">
          <stringProp name="HTTPSampler.domain">${BASE_URL}</stringProp>
          <stringProp name="HTTPSampler.path">/api/user/login</stringProp>
          <stringProp name="HTTPSampler.method">POST</stringProp>
          <boolProp name="HTTPSampler.postBodyRaw">true</boolProp>
          <elementProp name="HTTPsampler.Arguments" elementType="Arguments">
            <collectionProp name="Arguments.arguments">
              <elementProp name="" elementType="HTTPArgument">
                <stringProp name="Argument.value">{"phone":"13800138000","password":"123456"}</stringProp>
              </elementProp>
            </collectionProp>
          </elementProp>
        </HTTPSamplerProxy>
        <hashTree/>

        <!-- 备忘录列表接口 -->
        <HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" testname="备忘录列表">
          <stringProp name="HTTPSampler.domain">${BASE_URL}</stringProp>
          <stringProp name="HTTPSampler.path">/api/memo/list</stringProp>
          <stringProp name="HTTPSampler.method">GET</stringProp>
        </HTTPSamplerProxy>
        <hashTree/>

        <!-- 结果监听器 -->
        <ResultCollector guiclass="SummaryReport" testclass="ResultCollector" testname="汇总报告">
          <boolProp name="ResultCollector.error_logging">false</boolProp>
        </ResultCollector>
        <hashTree/>
      </hashTree>
    </hashTree>
  </hashTree>
</jmeterTestPlan>
```

### 3.4 性能基准测试用例

```python
#!/usr/bin/env python3
"""
孕期宝——多模态情感记忆智能胎语时光系统系统性能基准测试
使用 locust 进行压力测试
依赖: locust, requests
"""

from locust import HttpUser, task, between
import random

class YunqibaoUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """用户初始化 - 登录获取token"""
        response = self.client.post("/api/user/login", json={
            "phone": "13800138000",
            "password": "123456"
        })
        if response.status_code == 200:
            self.token = response.json().get("data", {}).get("token")
        else:
            self.token = None

    @task(10)
    def get_memo_list(self):
        """获取备忘录列表 - 高频操作"""
        if self.token:
            self.client.get(
                "/api/memo/list",
                headers={"Authorization": f"Bearer {self.token}"},
                name="/api/memo/list"
            )

    @task(5)
    def get_family_info(self):
        """获取家庭信息 - 中频操作"""
        if self.token:
            self.client.get(
                "/api/family/info",
                headers={"Authorization": f"Bearer {self.token}"},
                name="/api/family/info"
            )

    @task(3)
    def chat_with_ai(self):
        """AI对话 - 中频操作"""
        if self.token:
            self.client.post(
                "/api/chat/send",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "message": "今天宝宝发育怎么样？",
                    "conversationId": 1
                },
                name="/api/chat/send"
            )

    @task(2)
    def get_check_report(self):
        """获取产检报告 - 低频操作"""
        if self.token:
            self.client.get(
                "/api/check-report/list",
                headers={"Authorization": f"Bearer {self.token}"},
                name="/api/check-report/list"
            )

    @task(1)
    def create_memo(self):
        """创建备忘录 - 低频操作"""
        if self.token:
            self.client.post(
                "/api/memo/create",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "title": f"测试备忘录-{random.randint(1, 10000)}",
                    "content": "这是一条测试备忘录内容",
                    "memoType": "text"
                },
                name="/api/memo/create"
            )


# 运行命令:
# locust -f performance_test.py --host=http://localhost:8080
```

---

## 四、API 性能基线

### 4.1 核心接口性能要求

| 接口 | 接口名称 | QPS要求 | P95延迟 | P99延迟 | 错误率 |
|-----|---------|--------|--------|--------|-------|
| POST /api/user/login | 用户登录 | 200 | < 200ms | < 500ms | < 0.1% |
| GET /api/user/info | 用户信息 | 500 | < 50ms | < 100ms | < 0.1% |
| GET /api/memo/list | 备忘录列表 | 300 | < 100ms | < 200ms | < 0.1% |
| POST /api/memo/create | 创建备忘录 | 100 | < 200ms | < 500ms | < 0.1% |
| GET /api/family/info | 家庭信息 | 200 | < 100ms | < 200ms | < 0.1% |
| POST /api/chat/send | AI对话 | 50 | < 3000ms | < 5000ms | < 1% |
| GET /api/check-report/list | 产检报告列表 | 100 | < 200ms | < 500ms | < 0.1% |
| GET /api/knowledge/search | 知识搜索 | 50 | < 500ms | < 1000ms | < 0.1% |

### 4.2 接口分级标准

| 级别 | 说明 | P99延迟要求 | 可用性要求 | 示例接口 |
|-----|------|-----------|----------|---------|
| P0 - 核心关键 | 影响核心业务流程 | < 100ms | 99.99% | 登录、支付 |
| P1 - 重要 | 重要功能入口 | < 500ms | 99.9% | 备忘录、家庭 |
| P2 - 一般 | 常规功能 | < 1000ms | 99.5% | AI对话、知识搜索 |
| P3 - 低优先级 | 非关键功能 | < 3000ms | 99% | 数据导出、统计报表 |

---

## 五、JVM 调优参数

### 5.1 推荐JVM配置

```bash
# ========================================
# 孕期宝——多模态情感记忆智能胎语时光系统后端服务 JVM 配置
# ========================================

# 堆内存配置（根据服务器内存调整）
-Xms4g                          # 初始堆大小
-Xmx4g                          # 最大堆大小

# 新生代配置
-Xmn2g                          # 新生代大小
-XX:SurvivorRatio=8             # Eden:Survivor比例

# 元空间配置
-XX:MetaspaceSize=256m
-XX:MaxMetaspaceSize=512m

# GC配置（G1垃圾收集器）
-XX:+UseG1GC
-XX:MaxGCPauseMillis=200        # 最大GC停顿目标
-XX:G1HeapRegionSize=16m        # Region大小
-XX:InitiatingHeapOccupancyPercent=45

# GC日志配置
-Xlog:gc*:file=logs/gc.log:time,uptime:filecount=10,filesize=100m

# OOM时生成堆转储
-XX:+HeapDumpOnOutOfMemoryError
-XX:HeapDumpPath=logs/heapdump.hprof

# 性能优化
-XX:+UseStringDeduplication     # 字符串去重
-XX:+ParallelRefProcEnabled    # 并行引用处理
-XX:MaxDirectMemorySize=1g      # 直接内存限制

# JVM增强
-XX:+AlwaysPreTouch            # 启动时预分配内存
-XX:+UseCompressedOops         # 压缩指针（堆<32G时有效）
-XX:+UseCompressedClassPointers
```

### 5.2 GC 分析工具

```bash
# ========================================
# GC 日志分析
# ========================================

# 1. 使用 GCEasy 在线分析
# 上传 gc.log 到 https://gceasy.io/

# 2. 使用 GCViewer 本地分析
java -jar gcviewer.jar gc.log gc.png

# 3. 统计GC次数和时间
grep "GC" gc.log | wc -l
grep "Total" gc.log

# 4. 查看Full GC
grep "Full GC" gc.log

# 5. 实时GC监控
jstat -gcutil <pid> 1000
```

---

## 六、Tomcat 配置优化

### 6.1 推荐配置

```yaml
# application.yml Tomcat 配置优化
server:
  tomcat:
    threads:
      max: 200                    # 最大工作线程数
      min-spare: 20               # 最小空闲线程数
    max-connections: 10000        # 最大连接数
    accept-count: 100             # 等待队列长度
    connection-timeout: PT10M     # 连接超时 10分钟
    async-timeout: 600000         # 异步请求超时
  servlet:
    encoding:
      charset: UTF-8
      enabled: true
      force: true
```

### 6.2 线程池监控

```java
/**
 * Tomcat 线程池监控端点
 */
@RestController
@RequestMapping("/actuator")
public class ThreadPoolMonitorController {

    @Autowired
    private TomcatWebServer tomcatWebServer;

    @GetMapping("/threadpool")
    public Map<String, Object> getThreadPoolStatus() {
        Connector connector = tomcatWebServer.getTomcat().getConnector();
        ProtocolHandler handler = connector.getProtocolHandler();
        Executor executor = handler.getExecutor();

        if (executor instanceof ThreadPoolExecutor) {
            ThreadPoolExecutor tpe = (ThreadPoolExecutor) executor;
            return Map.of(
                "activeThreads", tpe.getActiveCount(),
                "corePoolSize", tpe.getCorePoolSize(),
                "maxPoolSize", tpe.getMaximumPoolSize(),
                "queueSize", tpe.getQueue().size(),
                "completedTasks", tpe.getCompletedTaskCount(),
                "poolSize", tpe.getPoolSize()
            );
        }
        return Collections.emptyMap();
    }
}
```

---

## 七、评估评分标准

### 7.1 综合评分表

| 评估维度 | 权重 | 优秀(90-100) | 良好(70-89) | 及格(60-69) | 不及格(<60) |
|---------|------|-------------|------------|------------|------------|
| API性能 | 30% | P99<200ms, 错误率<0.01% | P99<500ms, 错误率<0.1% | P99<1s, 错误率<1% | P99≥1s 或 错误率≥1% |
| 并发能力 | 20% | 5000用户并发 | 2000用户并发 | 500用户并发 | <500用户并发 |
| JVM健康 | 20% | GC停顿<50ms, 无Full GC | GC停顿<100ms | GC停顿<200ms | GC停顿≥200ms |
| CPU/内存 | 15% | CPU<50%, 内存<60% | CPU<70%, 内存<80% | CPU<85%, 内存<90% | CPU或内存>90% |
| 网络/IO | 15% | 带宽<50%, IO等待<10% | 带宽<70%, IO等待<20% | 带宽<85%, IO等待<30% | 带宽或IO等待超限 |

### 7.2 风险等级定义

| 风险等级 | 分值范围 | 描述 | 建议动作 |
|---------|---------|------|---------|
| 🟢 低风险 | ≥85 | 系统性能优良 | 保持现状，定期巡检 |
| 🟡 中风险 | 70-84 | 部分指标需关注 | 制定优化计划 |
| 🟠 高风险 | 60-69 | 性能下降，需优化 | 立即优化，扩容准备 |
| 🔴 严重风险 | <60 | 存在严重性能问题 | 紧急处理，考虑重构 |

---

## 八、性能优化建议

### 8.1 接口优化策略

```
1. 数据库优化
   - 添加合适索引
   - 优化慢查询SQL
   - 使用读写分离
   - 分库分表（大数据量）

2. 缓存优化
   - 增加Redis缓存层
   - 使用本地缓存（Caffeine）
   - 合理设置TTL
   - 防止缓存穿透/雪崩

3. 代码优化
   - 减少不必要的对象创建
   - 使用异步处理（@Async）
   - 批量操作替代循环
   - 使用连接池复用

4. 架构优化
   - 服务拆分（微服务）
   - 消息队列削峰
   - CDN加速静态资源
   - 负载均衡
```

### 8.2 JVM 调优策略

```
1. 内存调优
   - 合理设置堆大小
   - 调整新生代比例
   - 监控内存泄漏

2. GC调优
   - 选择合适的GC算法
   - 调整GC触发阈值
   - 减少Full GC频率

3. 线程调优
   - 合理设置线程池大小
   - 避免线程阻塞
   - 监控死锁
```

---

## 九、评估报告模板

### 系统性能评估报告

**评估时间**: YYYY-MM-DD HH:mm:ss
**评估人员**: XXX
**测试环境**: 生产/测试

#### 1. 综合评分

| 维度 | 得分 | 风险等级 |
|-----|-----|---------|
| API性能 | XX | 🟢/🟡/🟠/🔴 |
| 并发能力 | XX | 🟢/🟡/🟠/🔴 |
| JVM健康 | XX | 🟢/🟡/🟠/🔴 |
| CPU/内存 | XX | 🟢/🟡/🟠/🔴 |
| 网络/IO | XX | 🟢/🟡/🟠/🔴 |
| **总分** | **XX** | **🟢/🟡/🟠/🔴** |

#### 2. API性能详情

| 接口 | QPS | P50延迟 | P95延迟 | P99延迟 | 错误率 |
|-----|-----|--------|--------|--------|-------|
| /api/user/login | XX | XX ms | XX ms | XX ms | XX% |

#### 3. JVM性能详情

```
堆内存使用率: XX%
Young GC频率: XX 次/分钟
Young GC平均停顿: XX ms
Full GC频率: XX 次/小时
Full GC平均停顿: XX ms
活跃线程数: XX
```

#### 4. 系统资源详情

```
CPU使用率: XX%
内存使用率: XX%
磁盘使用率: XX%
网络带宽使用: XX%
```

#### 5. 发现的问题

| 序号 | 问题描述 | 严重程度 | 影响范围 |
|-----|---------|---------|---------|
| 1 | XXX | 高/中/低 | XXX |

#### 6. 优化建议

| 序号 | 优化建议 | 预期效果 | 优先级 |
|-----|---------|---------|-------|
| 1 | XXX | XXX | P0/P1/P2 |

---

## 十、监控告警配置

### Prometheus 告警规则

```yaml
groups:
  - name: system_alerts
    rules:
      - alert: HighCPULoad
        expr: 100 - (avg by(instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "CPU使用率过高"
          description: "CPU使用率: {{ $value | printf \"%.1f\" }}%"

      - alert: HighMemoryUsage
        expr: (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100 > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "内存使用率过高"
          description: "内存使用率: {{ $value | printf \"%.1f\" }}%"

      - alert: HighDiskUsage
        expr: (1 - (node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay"})) * 100 > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "磁盘使用率过高"
          description: "磁盘使用率: {{ $value | printf \"%.1f\" }}%"

      - alert: JVMHeapUsageHigh
        expr: jvm_memory_used_bytes{area="heap"} / jvm_memory_max_bytes{area="heap"} > 0.85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "JVM堆内存使用率过高"
          description: "堆内存使用率: {{ $value | humanizePercentage }}"

      - alert: JVMGCPauseHigh
        expr: rate(jvm_gc_pause_seconds_sum[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "JVM GC停顿时间过长"
          description: "GC停顿比率: {{ $value | humanizePercentage }}"

      - alert: APIErrorRateHigh
        expr: rate(http_server_requests_seconds_count{status=~"5.."}[5m]) / rate(http_server_requests_seconds_count[5m]) > 0.01
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "API错误率过高"
          description: "错误率: {{ $value | humanizePercentage }}"

      - alert: APILatencyHigh
        expr: histogram_quantile(0.99, rate(http_server_requests_seconds_bucket[5m])) > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "API延迟过高"
          description: "P99延迟: {{ $value | humanizeDuration }}"
```

---

**文档版本**: v1.0
**最后更新**: 2026-03-31
**维护人员**: 孕期宝——多模态情感记忆智能胎语时光系统技术团队
