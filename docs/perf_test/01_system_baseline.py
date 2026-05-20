#!/usr/bin/env python3
"""01 - 系统资源基线测试"""
import os, subprocess, json, time
import psutil

def get_docker_stats():
    """获取 Docker 容器资源使用"""
    result = subprocess.run(['docker', 'stats', '--no-stream', '--format', '{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}|{{.NetIO}}|{{.BlockIO}}|{{.PIDs}}'],
                           capture_output=True, text=True, timeout=30)
    lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip()]
    return lines

def get_jvm_info():
    """获取 Spring Boot JVM 进程信息"""
    result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
    for line in result.stdout.split('\n'):
        if 'yunqibao.jar' in line and 'grep' not in line:
            parts = line.split()
            pid = parts[1]
            try:
                proc = psutil.Process(int(pid))
                mem_info = proc.memory_info()
                cpu_pct = proc.cpu_percent(interval=1)
                return {
                    'pid': pid,
                    'cpu_percent': cpu_pct,
                    'rss_mb': round(mem_info.rss / 1024 / 1024, 1),
                    'vms_mb': round(mem_info.vms / 1024 / 1024, 1),
                    'threads': proc.num_threads(),
                }
            except:
                return None
    return None

def get_network_latency():
    """测量到各服务的网络延迟"""
    targets = {
        'MySQL (175.24.205.213)': '175.24.205.213',
        'Milvus (localhost:19530)': None,  # skip ping, check TCP
        'RAG (localhost:8004)': None,
        'Spring Boot (localhost:9677)': None,
    }
    results = {}
    for name, host in targets.items():
        if host:
            try:
                r = subprocess.run(['ping', '-c', '5', '-W', '2', host], capture_output=True, text=True, timeout=15)
                lines = r.stdout.split('\n')
                for l in lines:
                    if 'rtt' in l.lower() or 'avg' in l.lower():
                        parts = l.split('=')[-1].strip().split('/')
                        if len(parts) >= 2:
                            results[name] = f"{parts[0]}/{parts[1]}/{parts[2]}/{parts[3]} ms"
                            break
                if name not in results:
                    results[name] = 'timeout'
            except:
                results[name] = 'error'
        else:
            results[name] = 'local (skip)'
    return results

def main():
    print("=" * 70)
    print("系统资源基线测试报告")
    print("=" * 70)

    # CPU
    print(f"\n## CPU 信息")
    cpu_freq = psutil.cpu_freq()
    cpu_count = psutil.cpu_count()
    cpu_count_logical = psutil.cpu_count(logical=True)
    cpu_pct = psutil.cpu_percent(interval=2)
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| CPU 型号 | {cpu_freq and cpu_freq.current or 'N/A'} |")
    print(f"| 物理核心 | {cpu_count} |")
    print(f"| 逻辑核心 | {cpu_count_logical} |")
    print(f"| 当前使用率 | {cpu_pct}% |")

    # 内存
    print(f"\n## 内存信息")
    mem = psutil.virtual_memory()
    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 总内存 | {round(mem.total/1024/1024/1024, 1)} GB |")
    print(f"| 已用 | {round(mem.used/1024/1024/1024, 1)} GB ({mem.percent}%) |")
    print(f"| 可用 | {round(mem.available/1024/1024/1024, 1)} GB |")
    print(f"| Swap | {round(psutil.swap_memory().total/1024/1024/1024, 1)} GB |")

    # 磁盘
    print(f"\n## 磁盘信息")
    print(f"| 挂载点 | 总容量 | 已用 | 可用 | 使用率 |")
    print(f"|--------|--------|------|------|--------|")
    for p in psutil.disk_partitions():
        if p.mountpoint in ('/', '/boot', '/data'):
            try:
                u = psutil.disk_usage(p.mountpoint)
                print(f"| {p.mountpoint} | {round(u.total/1024**3,1)} GB | {round(u.used/1024**3,1)} GB | {round(u.free/1024**3,1)} GB | {u.percent}% |")
            except:
                pass

    # Docker
    print(f"\n## Docker 容器资源")
    docker_lines = get_docker_stats()
    if docker_lines:
        print(f"| 容器 | CPU | 内存 | 内存% | 网络 I/O | 块 I/O | PID |")
        print(f"|--------|------|------|--------|----------|--------|------|")
        for line in docker_lines:
            parts = line.split('|')
            print(f"| {parts[0]} | {parts[1]} | {parts[2]} | {parts[3]} | {parts[4]} | {parts[5]} | {parts[6]} |")

    # JVM
    print(f"\n## Spring Boot JVM")
    jvm = get_jvm_info()
    if jvm:
        print(f"| 指标 | 值 |")
        print(f"|------|------|")
        print(f"| PID | {jvm['pid']} |")
        print(f"| CPU 使用率 | {jvm['cpu_percent']}% |")
        print(f"| RSS 内存 | {jvm['rss_mb']} MB |")
        print(f"| VMS 内存 | {jvm['vms_mb']} MB |")
        print(f"| 线程数 | {jvm['threads']} |")
        print(f"| JVM 堆上限 | 512 MB (配置) |")
    else:
        print("Spring Boot 未运行")

    # RAG 进程
    print(f"\n## Python RAG 服务进程")
    result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
    for line in result.stdout.split('\n'):
        if 'app.py' in line and 'py' in line and 'grep' not in line:
            parts = line.split()
            pid = parts[1]
            try:
                proc = psutil.Process(int(pid))
                mem_info = proc.memory_info()
                print(f"| 指标 | 值 |")
                print(f"|------|------|")
                print(f"| PID | {pid} |")
                print(f"| RSS 内存 | {round(mem_info.rss/1024/1024, 1)} MB |")
                print(f"| 线程数 | {proc.num_threads()} |")
                print(f"| 服务版本 | 孕记 RAG 系统 v2.3.0 |")
            except:
                pass
            break

    # 网络
    print(f"\n## 网络延迟 (Ping 5次)")
    latencies = get_network_latency()
    print(f"| 目标 | 延迟 (min/avg/max/mdev) |")
    print(f"|------|-------------------------|")
    for name, lat in latencies.items():
        print(f"| {name} | {lat} |")

    # 系统负载
    print(f"\n## 系统负载 (1/5/15 min)")
    load = os.getloadavg()
    print(f"| {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f} |")

    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
