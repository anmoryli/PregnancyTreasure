#!/usr/bin/env python3
"""08 - Spring Boot API 性能测试"""
import time, statistics, requests

BASE_URL = "http://localhost:9677"

# 先尝试获取一个有效的用户 token (或使用公开接口)
def get_test_token():
    """尝试登录获取 token"""
    try:
        resp = requests.post(f"{BASE_URL}/api/user/login",
                             json={"username": "test", "password": "test"},
                             timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('data', {}).get('token', '') or data.get('token', '')
    except:
        pass
    return None

def api_latency_test():
    """API 接口延迟测试"""
    token = get_test_token()
    headers = {}
    if token:
        headers['Authorization'] = f'Bearer {token}'

    print(f"\n## Spring Boot API 延迟 (各10次)")

    endpoints = [
        ("GET /api/user/health", f"{BASE_URL}/api/user/health", "GET"),
        ("GET /api/article/list", f"{BASE_URL}/api/article/list", "GET"),
        ("GET /api/ai/daily-warm?userId=1", f"{BASE_URL}/api/ai/daily-warm?userId=1", "GET"),
        ("GET /api/scenario/list", f"{BASE_URL}/api/scenario/list", "GET"),
        ("GET /api/relax-music/list", f"{BASE_URL}/api/relax-music/list", "GET"),
        ("GET /api/goal/templates", f"{BASE_URL}/api/goal/templates", "GET"),
    ]

    # 如果有 token, 加一些需要认证的接口
    if token:
        endpoints += [
            ("GET /api/notifications/list", f"{BASE_URL}/api/notifications/list", "GET"),
            ("GET /api/notifications/unreadCount", f"{BASE_URL}/api/notifications/unreadCount", "GET"),
        ]

    print(f"| 接口 | 平均延迟 | P95 | 最小 | 最大 | 状态码 |")
    print(f"|------|---------|-----|------|------|--------|")

    for name, url, method in endpoints:
        latencies = []
        status_codes = []
        for _ in range(10):
            try:
                start = time.perf_counter()
                if method == "GET":
                    resp = requests.get(url, headers=headers, timeout=10)
                else:
                    resp = requests.post(url, headers=headers, timeout=10)
                elapsed = (time.perf_counter() - start) * 1000
                latencies.append(elapsed)
                status_codes.append(resp.status_code)
            except Exception as e:
                latencies.append(-1)
                status_codes.append(0)

        valid = [l for l in latencies if l >= 0]
        if valid:
            valid.sort()
            p95 = valid[int(len(valid)*0.95)]
            mode_code = max(set(status_codes), key=status_codes.count) if status_codes else 0
            print(f"| {name} | {statistics.mean(valid):.1f} ms | {p95:.1f} ms | {min(valid):.1f} ms | {max(valid):.1f} ms | {mode_code} |")
        else:
            print(f"| {name} | timeout/error | | | | {max(set(status_codes)) if status_codes else 'N/A'} |")

def sse_test():
    """SSE 流式对话延迟测试"""
    print(f"\n## SSE 流式对话延迟测试")
    # 先获取 token
    token = get_test_token()
    if not token:
        print("[SKIP] 无法获取 token, 跳过 SSE 测试")
        return

    headers = {'Authorization': f'Bearer {token}'}

    # 测试非流式 /api/ai/chat 延迟
    print(f"\n### 非流式对话 /api/ai/chat (2次)")
    for i in range(2):
        try:
            start = time.perf_counter()
            resp = requests.post(f"{BASE_URL}/api/ai/chat",
                               json={"message": "你好", "userId": 1, "conversationId": 1},
                               headers=headers, timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            print(f"| 第{i+1}次 | {elapsed:.0f} ms | 状态码: {resp.status_code} |")
        except Exception as e:
            print(f"| 第{i+1}次 | error: {str(e)[:50]} |")

def service_status():
    """各服务健康检查"""
    print(f"\n## 服务健康检查")
    services = [
        ("Spring Boot (9677)", f"{BASE_URL}/api/user/health"),
        ("RAG 服务 (8004)", "http://localhost:8004/health"),
        ("Next.js (3000)", "http://localhost:3000"),
        ("Milvus (9091)", "http://localhost:9091/healthz"),
    ]
    print(f"| 服务 | URL | 状态 | 响应时间 |")
    print(f"|------|-----|------|----------|")
    for name, url in services:
        try:
            start = time.perf_counter()
            resp = requests.get(url, timeout=5)
            elapsed = (time.perf_counter() - start) * 1000
            status = "OK" if resp.status_code < 500 else f"ERROR ({resp.status_code})"
            print(f"| {name} | {url} | {status} | {elapsed:.0f} ms |")
        except Exception as e:
            print(f"| {name} | {url} | DOWN | timeout |")

def main():
    print("=" * 70)
    print("Spring Boot API 性能测试")
    print("=" * 70)
    service_status()
    api_latency_test()
    sse_test()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
