import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

# 你的本地模型路径
model_path = r"F:\Phi3\phi3_model"

print("正在加载模型 (强制使用本地 transformers 库实现，不加载远程代码)...")

# 1. 加载模型
# 【关键修改】
# 1. 移除 trust_remote_code=True -> 强制使用库内最新代码，避开缓存里的旧代码
# 2. 移除 _attn_implementation -> 让库自动选择 (会自动 fallback 到 eager)
# 3. 使用 dtype 替代 torch_dtype (消除警告)
model = AutoModelForCausalLM.from_pretrained(
    model_path,
    device_map="auto",
    dtype=torch.float16,  # 新版参数名
    local_files_only=True # 确保不联网下载任何东西
)

print("✅ 模型加载成功！")

# 2. 加载 Tokenizer
# 同样移除 trust_remote_code，除非必要
try:
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
except Exception:
    # 只有当内置 tokenizer 失败时，才尝试信任远程代码 (通常不需要)
    print("注意：尝试使用 trust_remote_code 加载 tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True, local_files_only=True)

# 3. 创建 Pipeline
pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
)

# 4. 构建对话
messages = [
    {"role": "system", "content": "你是一位专业、温暖且严谨的产科医生助手。请依据权威医学指南回答孕期问题。不要说'我是AI'，直接提供建议。"},
    {"role": "user", "content": "怀孕三个月了，最近总是腰酸，正常吗？有什么办法缓解？"}
]

print("\n正在生成回答...\n")

# 5. 生成配置
generation_args = {
    "max_new_tokens": 512,
    "return_full_text": False,
    "temperature": 0.1,        # 低温度，保证医学知识准确性
    "do_sample": True,
    "top_p": 0.95,
    "pad_token_id": tokenizer.eos_token_id
}

# 6. 执行
output = pipe(messages, **generation_args)
print("--- 模型回复 ---")
print(output[0]['generated_text'])