import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline, BitsAndBytesConfig

print("正在加载模型...")

# 1. 设置随机种子
torch.random.manual_seed(0)

# 2. 配置 4-bit 量化 (强烈推荐 4060 使用，节省显存)
# 如果上面 bitsandbytes 安装失败了，请注释掉 quantization_config 相关行，并去掉 from_pretrained 里的该参数
try:
    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4"
    )
    use_quantization = True
except:
    print("警告：bitsandbytes 未安装或不可用，将尝试使用 FP16 模式加载（可能需要更多显存）。")
    quantization_config = None
    use_quantization = False

# 3. 加载模型
# 关键点：attn_implementation 设置为 "eager" (标准模式)，因为我们要跳过 flash-attn
model = AutoModelForCausalLM.from_pretrained(
    "microsoft/Phi-3-mini-4k-instruct",
    device_map="auto",              # 自动分配设备到 GPU
    torch_dtype=torch.float16,      # 使用半精度
    trust_remote_code=True,
    quantization_config=quantization_config,
    attn_implementation="eager"     # 【关键修改】强制使用标准注意力机制，避免报错
)

# 4. 加载分词器
tokenizer = AutoTokenizer.from_pretrained("microsoft/Phi-3-mini-4k-instruct")

# 5. 构建对话
messages = [
    {"role": "system", "content": "你是一个专业的健身教练。"},
    {"role": "user", "content": "我想减脂，应该怎么做？"},
    {"role": "assistant", "content": "减脂主要靠饮食控制和有氧运动..."}, # 你可以手动填入之前的回答，或者让模型自己生成
    {"role": "user", "content": "那我每周应该跑几次步？"}
]

# 6. 应用模板
prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

# 7. 创建管道
pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
)

# 8. 生成参数
generation_args = {
    "max_new_tokens": 512,
    "return_full_text": False,
    "temperature": 0.0,
    "do_sample": False,
}

print("模型加载完毕，开始生成...")
# 9. 执行
output = pipe(prompt, **generation_args)
print("\n--- 生成结果 ---")
print(output[0]['generated_text'])