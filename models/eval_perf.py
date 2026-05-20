import time
import torch
import threading
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoConfig, TextIteratorStreamer
from peft import PeftModel
import warnings

# 忽略一些不重要的警告，让输出更干净
warnings.filterwarnings("ignore")

# ==========================================
# 1. 配置区域
# ==========================================

# 基础模型路径
base_model_path = r"F:/Phi3/phi3_model"

# 微调权重路径
lora_adapter_path = r"F:/Phi3/saves/Phi-3-4B-4k-Instruct/lora/train_2026-04-11-19-57-36"

# 提示词配置
system_prompt = "你是产科医生助手，请温暖专业地回答。"
user_prompt = "医生，我看书上说亚洲孕妇分娩恐惧患病率，但我有点拿不准，你能帮我讲讲吗？"

# 拼接 Phi-3 专用格式
prompt_text = f"<|system|>\n{system_prompt}<|end|>\n<|user|>\n{user_prompt}<|end|>\n<|assistant|>\n"

num_tokens_to_generate = 512


# ==========================================
# 2. 定义评估函数
# ==========================================
def run_eval(model, tokenizer, model_name):
    print(f"\n\n🚀 正在评估模型: [{model_name}] ...")

    inputs = tokenizer(prompt_text, return_tensors="pt").to(model.device)

    # 预热
    if model_name == "原始模型 (Base)":
        print("   (正在进行 CUDA 预热，请稍候...)")
        with torch.no_grad():
            _ = model.generate(**inputs, max_new_tokens=10)

    start_time = time.time()
    first_token_time = None
    generated_tokens = 0
    ttft = 0

    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    generation_kwargs = dict(inputs, max_new_tokens=num_tokens_to_generate, streamer=streamer, do_sample=True,
                             temperature=0.7)
    thread = threading.Thread(target=model.generate, kwargs=generation_kwargs)
    thread.start()

    print(f"--- [{model_name}] 生成内容预览 ---")
    for text in streamer:
        current_time = time.time()

        if first_token_time is None:
            first_token_time = current_time
            ttft = first_token_time - start_time
            print(f"\n[性能指标] TTFT (首字延迟): {ttft:.4f} 秒")

        print(text, end="", flush=True)
        generated_tokens += 1

    thread.join()
    end_time = time.time()

    total_duration = end_time - start_time
    tps = generated_tokens / total_duration if total_duration > 0 else 0
    generation_duration = total_duration - ttft
    tpt = generation_duration / generated_tokens if generated_tokens > 0 else 0

    print(f"\n\n✅ [{model_name}] 评估完成:")
    print(f"   生成 Token 数: {generated_tokens}")
    print(f"   总耗时: {total_duration:.4f} 秒")
    print(f"   TPS (吞吐量): {tps:.2f} tokens/s")
    print(f"   TPT (单字耗时): {tpt * 1000:.2f} ms/token")

    return {"name": model_name, "ttft": ttft, "tps": tps, "tpt": tpt, "tokens": generated_tokens}


# ==========================================
# 3. 执行对比流程
# ==========================================
results = []

try:
    # --- A. 评估原始模型 ---
    print(f"加载基础模型: {base_model_path}")

    tokenizer_base = AutoTokenizer.from_pretrained(base_model_path, trust_remote_code=True)

    # 【核心修复逻辑开始】
    print("正在加载并修复配置文件...")
    config_base = AutoConfig.from_pretrained(base_model_path, trust_remote_code=True)

    # 1. 修复 KeyError: 'type' (rope_scaling 问题)
    if hasattr(config_base, "rope_scaling"):
        print("⚠️ 检测到 rope_scaling 配置，正在强制重置以修复 KeyError...")
        config_base.rope_scaling = None

    # 2. 修复数据类型
    config_base.torch_dtype = torch.float16
    # 【核心修复逻辑结束】

    model_base = AutoModelForCausalLM.from_pretrained(
        base_model_path,
        config=config_base,  # 使用我们在内存中修补好的配置
        trust_remote_code=True,  # 允许运行模型自带的代码
        torch_dtype=torch.float16,
        attn_implementation="eager",  # 强制使用标准注意力机制，避开 flash-attention 报错
        device_map="auto",
        low_cpu_mem_usage=True
    )

    results.append(run_eval(model_base, tokenizer_base, "原始模型 (Base)"))

    # 清理显存
    del model_base, tokenizer_base
    torch.cuda.empty_cache()
    time.sleep(2)

    # --- B. 评估微调模型 ---
    print("\n\n" + "=" * 40)
    print("正在加载微调权重 (LoRA)...")
    print("=" * 40)

    tokenizer_lora = AutoTokenizer.from_pretrained(base_model_path, trust_remote_code=True)

    # 同样应用修复逻辑
    config_lora = AutoConfig.from_pretrained(base_model_path, trust_remote_code=True)
    if hasattr(config_lora, "rope_scaling"):
        config_lora.rope_scaling = None
    config_lora.torch_dtype = torch.float16

    # 【关键修改】
    # 1. 强制 device_map="cpu"：防止模型被分散卸载到磁盘，导致路径错误
    # 2. 加载完后再手动移动到显卡
    print("   (正在加载基础模型到 CPU...)")
    model_lora = AutoModelForCausalLM.from_pretrained(
        base_model_path,
        config=config_lora,
        trust_remote_code=True,
        torch_dtype=torch.float16,
        attn_implementation="eager",
        device_map="cpu",  # 强制先在 CPU 上加载，确保路径标准
        low_cpu_mem_usage=True
    )

    print("   (正在加载 LoRA 适配器...)")
    # 此时模型在 CPU 上，路径是标准的，Peft 能正确找到 embed_tokens
    model_lora = PeftModel.from_pretrained(model_lora, lora_adapter_path)

    print("   (正在合并模型并移动到 GPU...)")
    model_lora = model_lora.merge_and_unload()
    model_lora = model_lora.to("cuda" if torch.cuda.is_available() else "cpu")  # 手动移动到显卡

    results.append(run_eval(model_lora, tokenizer_lora, "微调模型 (LoRA)"))

    # --- 4. 最终对比表格 ---
    print("\n\n" + "=" * 60)
    print("📊 最终性能对比总结")
    print("=" * 60)
    print(f"{'模型名称':<15} | {'TTFT (秒)':<10} | {'TPS (吞吐)':<10} | {'TPT (毫秒)':<10}")
    print("-" * 60)
    for r in results:
        print(f"{r['name']:<15} | {r['ttft']:<10.4f} | {r['tps']:<10.2f} | {r['tpt'] * 1000:<10.2f}")
    print("=" * 60)

except Exception as e:
    print(f"\n❌ 发生错误: {e}")
    import traceback

    traceback.print_exc()