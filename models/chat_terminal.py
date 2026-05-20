import torch
import os
import gc
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline, BitsAndBytesConfig
from peft import PeftModel

# ================= 配置路径 =================
# 请确保这些路径存在且包含正确的文件
BASE_MODEL_PATH = r"F:\Phi3\phi3_model"
ADAPTER_PATH = r"F:\Phi3\saves\Phi-3-4B-4k-Instruct\lora\train_2026-02-28-15-59-04"
# ===========================================

print("🚀 正在启动聊天机器人...")

# 检查路径是否存在
if not os.path.exists(BASE_MODEL_PATH):
    print(f"❌ 错误：找不到基座模型路径 {BASE_MODEL_PATH}")
    exit(1)
if not os.path.exists(ADAPTER_PATH):
    print(f"❌ 错误：找不到适配器路径 {ADAPTER_PATH}")
    exit(1)

# 1. 配置 4-bit 量化参数
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16
)

# 2. 加载基座模型 (4-bit)
print("🔄 加载基座模型 (4-bit)...")
try:
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_PATH,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=False,
        _attn_implementation="eager",  # Phi-3 在旧显卡上 eager 模式更稳定
        torch_dtype=torch.float16
    )
except Exception as e:
    print(f"❌ 加载基座模型失败: {e}")
    exit(1)

# 3. 加载 LoRA 适配器
print("🔄 加载 LoRA 适配器...")
try:
    # 【关键修改】不再合并权重，直接使用 PeftModel 包装
    # 合并 4-bit 模型会导致精度严重损失，产生大量 0 或乱码
    model = PeftModel.from_pretrained(
        model,
        ADAPTER_PATH,
        device_map="auto",
        is_trainable=False  # 推理模式设为 False
    )
    print("✅ LoRA 适配器加载成功 (未合并模式，更稳定)")
except Exception as e:
    print(f"❌ 加载 LoRA 适配器失败: {e}")
    exit(1)

model.eval()

print("🔄 加载分词器...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=False)

# 确保 pad_token 设置正确，防止报错
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

# 4. 创建 Pipeline
print("🔄 初始化生成管道...")
pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    torch_dtype=torch.float16,
    device_map="auto",
    return_full_text=False,  # 只返回新生成的文本
    do_sample=True,
    temperature=0.75,  # 稍微降低温度，让医疗回答更严谨
    top_p=0.95,
    top_k=40,           # 【新增】限制候选词数量，增加多样性
    repetition_penalty=1.15, # 【关键新增】防止重复生成的核心参数 (1.1 - 1.2 之间)
    max_new_tokens=300,  # 限制单次最大长度，防止显存爆炸
    pad_token_id=tokenizer.pad_token_id,
    eos_token_id=tokenizer.eos_token_id
)

system_prompt = "你是一位专业、温暖且严谨的中国产科医生助手。请依据中国权威医学指南回答孕期问题。回答要通俗易懂，语气亲切。如果涉及具体医疗决策，请务必建议用户咨询线下医生。"

# 简单的对话历史存储 (保留最近 5 轮对话，避免上下文过长爆显存)
conversation_history = []
MAX_HISTORY_TURNS = 5

print("\n✅ 模型加载完成！我是你的专属产科医生助手。")
print("输入 'quit' 或 'exit' 退出聊天。")
print("=" * 50)

while True:
    try:
        user_input = input("\n👤 你: ")
    except (KeyboardInterrupt, EOFError):
        print("\n👋 再见！")
        break

    if user_input.lower().strip() in ['quit', 'exit', 'q']:
        print("👋 再见！祝好孕！")
        break

    if not user_input.strip():
        continue

    # 构建消息列表
    messages = [{"role": "system", "content": system_prompt}]

    # 添加历史对话
    messages.extend(conversation_history)

    # 添加当前问题
    messages.append({"role": "user", "content": user_input})

    print("\n🤖 医生正在思考...", end='\r')

    try:
        outputs = pipe(
            messages,
            # 这里不再重复覆盖 pipeline 初始化时的参数，除非需要临时调整
            # 如果需要临时调整长度，可以取消下面这行的注释
            # max_new_tokens=400
        )

        response = outputs[0]['generated_text']

        # 【额外保险】后处理检查：如果检测到明显的重复片段，进行截断
        # (简单 heuristic: 如果最后 20 个字和前 20 个字高度重合，可能是循环)
        if len(response) > 40:
            last_part = response[-20:]
            prev_part = response[-40:-20]
            if last_part == prev_part:
                response = response[:-20] + " (回答已结束)"

        # 清理屏幕上的"思考中"提示
        print(" " * 30, end='\r')
        print(f"👩‍⚕️ 医生: {response}")

        # 更新对话历史
        conversation_history.append({"role": "user", "content": user_input})
        conversation_history.append({"role": "assistant", "content": response})

        # 保持历史记录在限制范围内
        if len(conversation_history) > MAX_HISTORY_TURNS * 2:
            conversation_history = conversation_history[-MAX_HISTORY_TURNS * 2:]

        # 手动清理一点显存碎片 (可选，防止长时间运行OOM)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            gc.collect()

    except Exception as e:
        print(" " * 30, end='\r')
        error_msg = str(e)
        print(f"\n❌ 生成回答时出错: {error_msg}")

        if "CUDA out of memory" in error_msg or "out of memory" in error_msg:
            print("💡 提示：显存不足。尝试重启程序，或减少对话轮数。")
            # 尝试清空历史以释放显存
            conversation_history = []
            print("🗑️ 已清空对话历史以释放显存。")
        elif "00000" in response if 'response' in locals() else False:
            print("💡 提示：检测到模型输出异常（大量0），可能是量化合并导致的精度问题。请确保代码中未执行 merge_and_unload。")