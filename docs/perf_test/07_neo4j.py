#!/usr/bin/env python3
"""07 - Neo4j 图数据库性能测试 (临时 Docker)"""
import subprocess, time, statistics

NEO4J_IMAGE = "neo4j:5-community"
CONTAINER_NAME = "neo4j-perf-test"
NEO4J_PORT = 7687
NEO4J_HTTP_PORT = 7474
NEO4J_USER = "neo4j"
NEO4J_PASS = "test123456"

def start_neo4j():
    """启动 Neo4j Docker 容器"""
    print(f"\n## 启动 Neo4j Docker")
    # 清理旧容器
    subprocess.run(['docker', 'rm', '-f', CONTAINER_NAME], capture_output=True)
    result = subprocess.run([
        'docker', 'run', '-d',
        '--name', CONTAINER_NAME,
        '-p', f'{NEO4J_PORT}:7687',
        '-p', f'{NEO4J_HTTP_PORT}:7474',
        '-e', f'NEO4J_AUTH={NEO4J_USER}/{NEO4J_PASS}',
        '-e', 'NEO4J_server_memory_heap_initial__size=128m',
        '-e', 'NEO4J_server_memory_heap_max__size=256m',
        '-e', 'NEO4J_server_memory_pagecache_size=64m',
        '--memory=512m',
        '--cpus=2',
        NEO4J_IMAGE
    ], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"[OK] Neo4j 容器已启动: {result.stdout.strip()}")
        print("[等待 Neo4j 启动 (60s)...")
        time.sleep(60)
        return True
    else:
        print(f"[ERROR] 启动失败: {result.stderr}")
        return False

def stop_neo4j():
    """停止并删除 Neo4j"""
    print(f"\n## 清理 Neo4j")
    subprocess.run(['docker', 'stop', CONTAINER_NAME], capture_output=True)
    subprocess.run(['docker', 'rm', CONTAINER_NAME], capture_output=True)
    print(f"[OK] Neo4j 容器已清理")

def run_queries():
    """执行图查询测试"""
    from neo4j import GraphDatabase

    print(f"\n## 连接 Neo4j")
    driver = GraphDatabase.driver(f"bolt://localhost:{NEO4J_PORT}", auth=(NEO4J_USER, NEO4J_PASS))
    driver.verify_connectivity()
    print(f"[OK] 已连接 Neo4j")

    with driver.session() as session:
        # 创建孕产关系图数据
        print(f"\n## 创建孕产关系图数据")
        session.run("MATCH (n) DETACH DELETE n")

        # 创建节点和关系
        session.run("""
            CREATE (u1:User {user_id: 1, name: '张三', user_type: 'pregnant'})
            CREATE (u2:User {user_id: 2, name: '李四', user_type: 'family_member'})
            CREATE (f1:Family {family_id: 1, invite_code: 'ABC123'})
            CREATE (fm1:FamilyMember {member_id: 1, relationship: 'creator'})
            CREATE (fm2:FamilyMember {member_id: 2, relationship: '配偶'})
            CREATE (m1:Memo {memo_id: 1, type: 'text', created_at: '2026-01-15'})
            CREATE (m2:Memo {memo_id: 2, type: 'photo', created_at: '2026-01-20'})
            CREATE (m3:Memo {memo_id: 3, type: 'voice', created_at: '2026-02-01'})
            CREATE (m4:Memo {memo_id: 4, type: 'text', created_at: '2026-02-10'})
            CREATE (m5:Memo {memo_id: 5, type: 'file', created_at: '2026-02-15'})
            CREATE (c1:Conversation {conv_id: 1, title: '产检咨询'})
            CREATE (c2:Conversation {conv_id: 2, title: '情绪支持'})
            CREATE (msg1:Message {msg_id: 1, content: '宝宝今天踢我了'})
            CREATE (msg2:Message {msg_id: 2, content: '产检一切正常'})
            CREATE (t1:Task {task_id: 1, title: '陪老婆散步', status: 'completed'})
            CREATE (t2:Task {task_id: 2, title: '准备待产包', status: 'pending'})

            CREATE (u1)-[:CREATES_FAMILY]->(f1)
            CREATE (u2)-[:JOINS_FAMILY]->(f1)
            CREATE (u1)-[:IS_MEMBER_OF]->(fm1)
            CREATE (u2)-[:IS_MEMBER_OF]->(fm2)
            CREATE (u1)-[:OWNS_MEMO]->(m1)
            CREATE (u1)-[:OWNS_MEMO]->(m2)
            CREATE (u1)-[:OWNS_MEMO]->(m3)
            CREATE (u1)-[:OWNS_MEMO]->(m4)
            CREATE (u1)-[:OWNS_MEMO]->(m5)
            CREATE (u1)-[:HAS_CONVERSATION]->(c1)
            CREATE (u1)-[:HAS_CONVERSATION]->(c2)
            CREATE (c1)-[:CONTAINS_MESSAGE]->(msg1)
            CREATE (c2)-[:CONTAINS_MESSAGE]->(msg2)
            CREATE (f1)-[:HAS_TASK]->(t1)
            CREATE (f1)-[:HAS_TASK]->(t2)
            CREATE (u2)-[:ASSIGNED_TO]->(t1)
            CREATE (u2)-[:ASSIGNED_TO]->(t2)
            CREATE (fm2)-[:IS_SPOUSE]->(u2)
        """)
        print(f"[OK] 图数据已创建")

        # 统计
        stats = session.run("""
            MATCH (n) RETURN labels(n)[0] as label, count(*) as count
            UNION ALL
            MATCH ()-[r]->() RETURN type(r) as label, count(*) as count
        """)
        print(f"\n## 图数据统计")
        print(f"| 节点/关系 | 类型 | 数量 |")
        print(f"|----------|------|------|")
        for record in stats:
            print(f"| 节点 | {record['label']} | {record['count']} |")

        # 查询性能测试
        queries = [
            ("1跳: 用户的所有记录", "MATCH (u:User {user_id:1})-[:OWNS_MEMO]->(m:Memo) RETURN m"),
            ("1跳: 家庭的所有任务", "MATCH (f:Family {family_id:1})-[:HAS_TASK]->(t:Task) RETURN t"),
            ("2跳: 配偶被分配的任务", "MATCH (u:User {user_id:2})-[:ASSIGNED_TO]->(t:Task) RETURN t"),
            ("2跳: 用户→会话→消息", "MATCH (u:User {user_id:1})-[:HAS_CONVERSATION]->(c:Conversation)-[:CONTAINS_MESSAGE]->(m:Message) RETURN m"),
            ("3跳: 配偶的家庭任务(通过成员关系)", "MATCH (u:User {user_id:2})-[:JOINS_FAMILY]->(f:Family)-[:HAS_TASK]->(t:Task) RETURN t"),
            ("3跳: 配偶能看到的记录(通过家庭)", "MATCH (u:User {user_id:2})-[:JOINS_FAMILY]->(f:Family)<-[:CREATES_FAMILY]-(owner:User)-[:OWNS_MEMO]->(m:Memo) RETURN m"),
            ("聚合: 用户记录数统计", "MATCH (u:User {user_id:1})-[:OWNS_MEMO]->(m:Memo) RETURN m.type as type, count(*) as cnt"),
        ]

        print(f"\n## 图查询性能 (各20次)")
        print(f"| 查询描述 | 跳数 | P50(ms) | P95(ms) | 平均(ms) | 最大(ms) |")
        print(f"|----------|------|---------|---------|----------|----------|")

        for desc, query in queries:
            latencies = []
            for _ in range(20):
                start = time.perf_counter()
                list(session.run(query))
                elapsed = (time.perf_counter() - start) * 1000
                latencies.append(elapsed)

            latencies.sort()
            hops = desc.split(":")[0].replace("跳", "").strip()
            p50 = latencies[int(len(latencies)*0.50)]
            p95 = latencies[int(len(latencies)*0.95)]
            avg = statistics.mean(latencies)
            mx = max(latencies)
            print(f"| {desc.split(':',1)[1].strip()} | {hops} | {p50:.2f} | {p95:.2f} | {avg:.2f} | {mx:.2f} |")

        # 清理图数据
        session.run("MATCH (n) DETACH DELETE n")

    driver.close()

def main():
    print("=" * 70)
    print("Neo4j 图数据库性能测试 (临时 Docker)")
    print("=" * 70)

    if not start_neo4j():
        print("[ERROR] 无法启动 Neo4j, 跳过测试")
        return

    try:
        run_queries()
    except Exception as e:
        print(f"[ERROR] 测试异常: {e}")
    finally:
        stop_neo4j()

    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
