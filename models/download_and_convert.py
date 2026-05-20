from datasets import load_dataset
import json
import os

# 1. 配置路径
output_dir = r"F:\Phi3\dataset"
output_file = os.path.join(output_dir, "pregnancy_bot_converted.jsonl")

# 确保目录存在
os.makedirs(output_dir, exist_ok=True)

print("正在从 Hugging Face 下载数据集... (这可能需要一点时间，取决于网络)")
try:
    # 加载数据集
    # 如果网络不通，这里会报错。如果报错，请看下方的"方案二"
    ds = load_dataset("infinite-dataset-hub/PregnancyBotConvo", split="train")

    print(f"✅ 下载成功！共 {len(ds)} 条数据。")
    print("正在转换格式为 LLaMA-Factory 可用的 JSONL...")

    # 2. 转换并保存
    with open(output_file, 'w', encoding='utf-8') as f:
        for item in ds:
            user_input = item['user_input']
            bot_response = item['bot_response']

            # 构造 ShareGPT 格式
            messages = [
                {"role": "system",
                 "content": "你是一位专业、温暖且严谨的产科医生助手。请依据权威医学常识回答孕期问题。如果不确定，请建议用户咨询医生。"},
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": bot_response}
            ]

            record = {"messages": messages}
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"🎉 完成！文件已保存至: {output_file}")
    print("下一步：请在 LLaMA-Factory 的 dataset_info.json 中注册此文件路径。")

except Exception as e:
    print(f"❌ 下载失败: {e}")
    print("\n提示：可能是网络连接问题。")
    print("解决方法：")
    print("1. 尝试开启/关闭你的 Clash 代理。")
    print("2. 或者在终端设置代理：set HF_ENDPOINT=https://hf-mirror.com (使用镜像站)")
    print("3. 如果还是不行，请使用'方案二：手动下载'。")