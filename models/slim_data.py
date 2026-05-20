import json

# 输入文件：刚才生成的那个包含长人设的文件
INPUT_FILE = 'dataset/weitiaoshuju.jsonl'
# 输出文件：瘦身后的文件，用于最终微调
OUTPUT_FILE = 'dataset/weitiaoshuju_clean.jsonl'

# 定义那个超长的人设（这是我们要替换掉的“肥胖”部分）
# 注意：这里的字符串必须和你生成代码里的 system content 完全一致
LONG_SYSTEM_PROMPT = "你是一位拥有10年经验的产科主任医师，性格温暖、专业、严谨。你擅长用通俗易懂的语言解释医学指南，并能敏锐察觉孕妇的焦虑情绪给予安抚。你的回答必须基于事实，严禁编造医疗建议。"

# 简短版人设（这是我们要替换成的“苗条”部分）
# 这样既保留了角色设定，又极大减少了Token数量
SHORT_SYSTEM_PROMPT = "你是产科医生助手，请温暖专业地回答。"

def slim_dataset():
    success_count = 0

    print(f"🚀 正在给数据瘦身：{INPUT_FILE} ...")

    with open(INPUT_FILE, 'r', encoding='utf-8') as f_in, open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            if not line.strip():
                continue

            try:
                data = json.loads(line)

                # 遍历 messages，寻找 system 角色
                for msg in data['messages']:
                    if msg['role'] == 'system':
                        # 如果发现是那个长人设，就替换成短的
                        if msg['content'] == LONG_SYSTEM_PROMPT:
                            msg['content'] = SHORT_SYSTEM_PROMPT
                            # 如果你想彻底删除 system 字段，可以使用: data['messages'].remove(msg)
                            # 但保留一个简短的通常效果更好

                # 写入新文件
                f_out.write(json.dumps(data, ensure_ascii=False) + '\n')
                success_count += 1

            except json.JSONDecodeError:
                print(f"⚠️ 跳过一行无效 JSON")
                continue

    print(f"✅ 瘦身完成！")
    print(f"📉 原文件可能很大，现在生成的干净文件是：{OUTPUT_FILE}")
    print(f"💡 下一步：把这个 {OUTPUT_FILE} 上传到 LLaMA-Factory 进行微调。")

if __name__ == '__main__':
    slim_dataset()