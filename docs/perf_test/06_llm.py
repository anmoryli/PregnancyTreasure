#!/usr/bin/env python3
"""06 - 大模型推理速度测试 (GPT-5.2)"""
import time, statistics, os
from openai import OpenAI

API_KEY = os.getenv("OPENAI_API_KEY_PROXY", "")
BASE_URL = "https://api.xty.app"
MODEL = "gpt-5.2"

# 备选: 如果主 API 不可用, 使用 DeepSeek
FALLBACK_API_KEY = "sk-429c75e2a9b34e19aabf308c9196b090"
FALLBACK_BASE_URL = "https://api.deepseek.com"
FALLBACK_MODEL = "deepseek-chat"

def create_client():
    """尝试主 API, 不可用则回退"""
    if API_KEY:
        test = OpenAI(api_key=API_KEY, base_url=BASE_URL)
        try:
            resp = test.chat.completions.create(model=MODEL, messages=[{"role":"user","content":"hi"}], max_tokens=5, stream=False)
            if isinstance(resp, str) or not hasattr(resp, 'choices'):
                raise Exception("Invalid response")
            return test, MODEL, BASE_URL
        except:
            pass
    # fallback
    print(f"[WARN] 主 API ({BASE_URL}) 不可用, 切换到备选 ({FALLBACK_BASE_URL})")
    return OpenAI(api_key=FALLBACK_API_KEY, base_url=FALLBACK_BASE_URL), FALLBACK_MODEL, FALLBACK_BASE_URL

# 孕期相关测试 prompts
PROMPTS = {
    "短对话": "你好，今天感觉怎么样？",
    "中等对话": "我怀孕12周了，最近总是感到恶心和疲惫，特别是早上起床后更明显。有什么缓解孕吐的方法吗？",
    "长对话": "我现在怀孕16周了，最近几周的心情起伏比较大。有时候很开心，觉得宝宝在慢慢长大；但有时候又会担心各种各样的事情，比如产检结果、宝宝是否健康、未来怎么平衡工作和育儿等等。上周去做了唐筛，虽然结果还没有出来，但等待的过程让我很焦虑。另外，最近老公工作特别忙，经常加班到很晚，我一个人在家有时候会觉得挺孤独的。",
    "RAG风格": "帮我找一下我之前记录的关于第一次产检的心情和感受，当时我写了什么？",
}

def measure_streaming(prompt, max_tokens=500):
    """测量流式生成的 TTFT 和速度"""
    start = time.perf_counter()
    first_token_time = None
    token_count = 0
    content = ""

    stream = client.chat.completions.create(
        model=MODEL_DISPLAY_NAME,
        messages=[
            {"role": "system", "content": "你是孕期宝的AI助手，专注于为孕妇提供孕期知识、情感支持和实用建议。"},
            {"role": "user", "content": prompt}
        ],
        max_tokens=max_tokens,
        stream=True,
    )

    for chunk in stream:
        if first_token_time is None and chunk.choices[0].delta.content:
            first_token_time = time.perf_counter()
        if chunk.choices[0].delta.content:
            content += chunk.choices[0].delta.content
            token_count += 1

    end_time = time.perf_counter()

    ttft = (first_token_time - start) * 1000 if first_token_time else -1
    total_time = (end_time - start) * 1000
    gen_time = (end_time - first_token_time) * 1000 if first_token_time else -1
    tps = token_count / (gen_time / 1000) if gen_time > 0 else 0

    return {
        'ttft': ttft,
        'total_time': total_time,
        'gen_time': gen_time,
        'token_count': token_count,
        'tps': tps,
        'content_len': len(content),
    }

def streaming_test():
    """流式推理测试"""
    print(f"\n## 流式推理性能 (各3轮)")
    print(f"| 场景 | TTFT(ms) | 生成速度(tokens/s) | 总耗时(ms) | 输出token数 | 输出字符数 |")
    print(f"|------|----------|-------------------|------------|------------|-----------|")

    for name, prompt in PROMPTS.items():
        results = []
        for _ in range(3):
            try:
                r = measure_streaming(prompt)
                results.append(r)
            except Exception as e:
                print(f"| {name} | error: {str(e)[:60]} | | | | |")
                break

        if results:
            avg_ttft = statistics.mean([r['ttft'] for r in results])
            avg_tps = statistics.mean([r['tps'] for r in results])
            avg_total = statistics.mean([r['total_time'] for r in results])
            avg_tokens = statistics.mean([r['token_count'] for r in results])
            avg_chars = statistics.mean([r['content_len'] for r in results])
            print(f"| {name} | {avg_ttft:.0f} | {avg_tps:.1f} | {avg_total:.0f} | {avg_tokens:.0f} | {avg_chars:.0f} |")

    non_streaming_test()

def non_streaming_test():
    """非流式推理测试"""
    print(f"\n## 非流式推理性能 (3轮)")
    prompt = PROMPTS["中等对话"]
    latencies = []
    token_counts = []

    for _ in range(3):
        start = time.perf_counter()
        resp = client.chat.completions.create(
            model=MODEL_DISPLAY_NAME,
            messages=[
                {"role": "system", "content": "你是孕期宝的AI助手。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=300,
            stream=False,
        )
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)
        try:
            token_counts.append(resp.usage.completion_tokens if resp.usage else 0)
        except:
            # fallback: estimate tokens from content
            content = resp.choices[0].message.content if resp.choices else ""
            token_counts.append(len(content) // 2)  # rough estimate

    print(f"| 指标 | 值 |")
    print(f"|------|------|")
    print(f"| 平均延迟 | {statistics.mean(latencies):.0f} ms |")
    print(f"| P95 延迟 | {sorted(latencies)[int(len(latencies)*0.95)]:.0f} ms |" if len(latencies) > 1 else "")
    print(f"| 平均输出 token | {statistics.mean(token_counts):.0f} |")
    print(f"| 吞吐量 | {statistics.mean(token_counts)/(statistics.mean(latencies)/1000):.1f} tokens/s |")

def main():
    print("=" * 70)
    print("大模型推理速度测试")
    print("=" * 70)
    global client, MODEL_DISPLAY_NAME
    client, actual_model, actual_url = create_client()
    MODEL_DISPLAY_NAME = actual_model
    print(f"[OK] API 已连接, Base URL: {actual_url}")
    print(f"[OK] 模型: {actual_model}")
    streaming_test()
    non_streaming_test()
    print(f"\n--- 测试完成 ---")

if __name__ == '__main__':
    main()
