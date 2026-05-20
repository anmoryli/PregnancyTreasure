#!/usr/bin/env python3
"""04 - Redis 缓存性能测试"""
import time, statistics
import redis

REDIS_HOST = "localhost"
REDIS_PORT = 6379
N_OPS = 500
BATCH_SIZE = 100
KEY_PREFIX = "_perf_test_"

def get_conn():
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

def server_info(r):
    """Redis 服务信息"""
    print(f"\n## Redis 服务信息")
    info = r.info()
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 版本 | {info['redis_version']} |")
    print(f"| 运行模式 | {info.get('redis_mode', 'standalone')} |")
    print(f"| 运行天数 | {info['uptime_in_days']} 天 |")
    print(f"| 已用内存 | {info['used_memory_human']} |")
    print(f"| RSS 内存 | {info.get('used_memory_rss_human', 'N/A')} |")
    print(f"| 内存碎片率 | {info.get('mem_fragmentation_ratio', 'N/A')} |")
    print(f"| 峰值内存 | {info.get('used_memory_peak_human', 'N/A')} |")
    print(f"| 最大内存限制 | {info.get('maxmemory_human', '无限制')} |")
    print(f"| 淘汰策略 | {info.get('maxmemory_policy', 'N/A')} |")
    db_size = sum(info.get(f'db{i}', {}).get('keys', 0) for i in range(16))
    print(f"| Key 总数 | {db_size} |")
    print(f"| 连接客户端 | {info['connected_clients']} |")
    print(f"| 累计命中 | {info['keyspace_hits']} |")
    print(f"| 累计未命中 | {info['keyspace_misses']} |")
    total = info['keyspace_hits'] + info['keyspace_misses']
    hit_rate = (info['keyspace_hits'] / total * 100) if total > 0 else 0
    print(f"| 命中率 | {hit_rate:.2f}% |")

def single_rw_test(r):
    """单次读写延迟"""
    print(f"\n## 单次读写延迟 (各 {N_OPS} 次)")
    # Write
    write_latencies = []
    for i in range(N_OPS):
        key = f"{KEY_PREFIX}write_{i}"
        start = time.perf_counter()
        r.set(key, f"value_{i}_" + "x" * 100)
        elapsed = (time.perf_counter() - start) * 1000
        write_latencies.append(elapsed)

    # Read
    read_latencies = []
    for i in range(N_OPS):
        key = f"{KEY_PREFIX}write_{i}"
        start = time.perf_counter()
        r.get(key)
        elapsed = (time.perf_counter() - start) * 1000
        read_latencies.append(elapsed)

    def stats(latencies, label):
        latencies.sort()
        p50 = latencies[int(len(latencies)*0.50)]
        p95 = latencies[int(len(latencies)*0.95)]
        p99 = latencies[int(len(latencies)*0.99)]
        print(f"| {label} 最小 | {min(latencies):.3f} ms |")
        print(f"| {label} P50 | {p50:.3f} ms |")
        print(f"| {label} P95 | {p95:.3f} ms |")
        print(f"| {label} P99 | {p99:.3f} ms |")
        print(f"| {label} 平均 | {statistics.mean(latencies):.3f} ms |")
        print(f"| {label} 最大 | {max(latencies):.3f} ms |")
        print(f"| {label} 吞吐量 | {len(latencies)/(sum(latencies)/1000):.0f} ops/s |")

    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    stats(write_latencies, "写入")
    stats(read_latencies, "读取")

def pipeline_test(r):
    """Pipeline 批量操作吞吐"""
    print(f"\n## Pipeline 批量吞吐 (batch={BATCH_SIZE}, 10轮)")
    times = []
    for _ in range(10):
        pipe = r.pipeline()
        for i in range(BATCH_SIZE):
            pipe.set(f"{KEY_PREFIX}pipe_{i}", f"batch_value_{i}")
        start = time.perf_counter()
        pipe.execute()
        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

    total_ops = BATCH_SIZE * 10
    total_time = sum(times)
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 总操作数 | {total_ops} |")
    print(f"| 总耗时 | {total_time:.2f} ms |")
    print(f"| 平均每批 | {statistics.mean(times):.2f} ms |")
    print(f"| Pipeline 吞吐 | {total_ops/(total_time/1000):.0f} ops/s |")

def cleanup(r):
    """清理测试数据"""
    print(f"\n## 清理测试数据")
    keys = r.keys(f"{KEY_PREFIX}*")
    if keys:
        r.delete(*keys)
        print(f"[OK] 已清理 {len(keys)} 个测试 key")
    else:
        print("[OK] 无需清理")

def main():
    print("=" * 70)
    print("Redis 缓存性能测试")
    print("=" * 70)
    r = get_conn()
    r.ping()
    print(f"[OK] 已连接 Redis: {REDIS_HOST}:{REDIS_PORT}")
    server_info(r)
    single_rw_test(r)
    pipeline_test(r)
    cleanup(r)
    r.close()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
