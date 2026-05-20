#!/usr/bin/env python3
"""03 - MySQL 数据库性能测试"""
import time, statistics
import pymysql

MYSQL_HOST = "175.24.205.213"
MYSQL_PORT = 3306
MYSQL_USER = "username"
MYSQL_PASS = "lmjnb666"
MYSQL_DB = "yunfu"

def get_conn():
    return pymysql.connect(host=MYSQL_HOST, port=MYSQL_PORT, user=MYSQL_USER,
                           password=MYSQL_PASS, database=MYSQL_DB, charset='utf8mb4',
                           connect_timeout=10, read_timeout=10)

def connection_latency():
    """连接建立延迟"""
    print(f"\n## 连接建立延迟 (5次)")
    latencies = []
    for _ in range(5):
        start = time.perf_counter()
        conn = get_conn()
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)
        conn.close()
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 平均连接延迟 | {statistics.mean(latencies):.1f} ms |")
    print(f"| 最小 | {min(latencies):.1f} ms |")
    print(f"| 最大 | {max(latencies):.1f} ms |")

def table_stats(conn):
    """表统计"""
    print(f"\n## 数据库表统计")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='yunfu'")
    total_tables = cur.fetchone()[0]

    cur.execute("""
        SELECT table_name, table_rows,
               ROUND(data_length/1024/1024, 2) as data_mb,
               ROUND(index_length/1024/1024, 2) as idx_mb,
               table_collation
        FROM information_schema.tables
        WHERE table_schema='yunfu'
        ORDER BY table_rows DESC
        LIMIT 15
    """)
    rows = cur.fetchall()
    print(f"| 表名 | 行数(估) | 数据大小(MB) | 索引大小(MB) |")
    print(f"|------|----------|-------------|-------------|")
    for r in rows:
        print(f"| {r[0]} | {r[1] or 0} | {r[2]} | {r[3]} |")
    print(f"| **总表数** | **{total_tables}** | | |")

def query_latency(conn):
    """常见查询延迟"""
    print(f"\n## 常见查询延迟 (各10次)")
    queries = [
        ("用户列表 (SELECT * FROM user LIMIT 20)", "SELECT * FROM user LIMIT 20"),
        ("记录列表 (SELECT * FROM memo WHERE user_id=1)", "SELECT * FROM memo WHERE user_id=1 LIMIT 20"),
        ("会话历史 (SELECT * FROM message WHERE conversation_id=1)", "SELECT * FROM message WHERE conversation_id=1 LIMIT 50"),
        ("通知列表 (SELECT * FROM user_notification WHERE user_id=1)", "SELECT * FROM user_notification WHERE user_id=1 LIMIT 20"),
        ("索引查找 (EXPLAIN user)", "EXPLAIN SELECT * FROM user WHERE user_id=1"),
        ("COUNT 查询 (memo)", "SELECT COUNT(*) FROM memo"),
        ("COUNT 查询 (message)", "SELECT COUNT(*) FROM message"),
    ]
    print(f"| 查询描述 | 平均延迟 | P95 | 最小 | 最大 |")
    print(f"|----------|---------|-----|------|------|")
    cur = conn.cursor()
    for desc, sql in queries:
        latencies = []
        for _ in range(10):
            try:
                start = time.perf_counter()
                cur.execute(sql)
                cur.fetchall()
                elapsed = (time.perf_counter() - start) * 1000
                latencies.append(elapsed)
            except Exception as e:
                latencies.append(-1)
        latencies = [l for l in latencies if l >= 0]
        if latencies:
            latencies.sort()
            p95 = latencies[int(len(latencies)*0.95)]
            print(f"| {desc} | {statistics.mean(latencies):.2f} ms | {p95:.2f} ms | {min(latencies):.2f} ms | {max(latencies):.2f} ms |")
        else:
            print(f"| {desc} | error | | | |")

def index_status(conn):
    """索引使用情况"""
    print(f"\n## 索引与慢查询状态")
    cur = conn.cursor()
    # MySQL 版本
    cur.execute("SELECT VERSION()")
    version = cur.fetchone()[0]
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| MySQL 版本 | {version} |")

    # 索引数量
    cur.execute("SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='yunfu'")
    idx_count = cur.fetchone()[0]
    print(f"| 索引总数 | {idx_count} |")

    # 表数量
    cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='yunfu'")
    tbl_count = cur.fetchone()[0]
    print(f"| 业务表数量 | {tbl_count} |")

    # 缓冲池
    try:
        cur.execute("SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_reads'")
        reads = int(cur.fetchone()[1])
        cur.execute("SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read_requests'")
        requests = int(cur.fetchone()[1])
        if requests > 0:
            hit_rate = (1 - reads / requests) * 100
            print(f"| 缓冲池命中率 | {hit_rate:.2f}% |")
    except:
        pass

    # 慢查询
    try:
        cur.execute("SHOW GLOBAL STATUS LIKE 'Slow_queries'")
        slow = cur.fetchone()[1]
        print(f"| 累计慢查询数 | {slow} |")
    except:
        pass

    # 连接数
    try:
        cur.execute("SHOW GLOBAL STATUS LIKE 'Threads_connected'")
        conn_count = cur.fetchone()[1]
        print(f"| 当前连接数 | {conn_count} |")
        cur.execute("SHOW GLOBAL VARIABLES LIKE 'max_connections'")
        max_conn = cur.fetchone()[1]
        print(f"| 最大连接数 | {max_conn} |")
    except:
        pass

def main():
    print("=" * 70)
    print("MySQL 数据库性能测试")
    print("=" * 70)
    conn = get_conn()
    print(f"[OK] 已连接 MySQL: {MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}")
    table_stats(conn)
    query_latency(conn)
    index_status(conn)
    connection_latency()
    conn.close()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
