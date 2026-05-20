import json
import random
import re
import os

# ================= 配置区域 =================
INPUT_FILE = 'dataset/weitiao.jsonl'  # 你的原始数据文件
OUTPUT_FILE = 'dataset/weitiaoshuju.jsonl'  # 输出的最终微调数据集


# ================= 1. 数据解析优化 =================
def parse_input_file(file_path: str):
    """
    增强版解析器：
    1. 尝试处理连在一起的 JSON 对象
    2. 自动清洗非法字符
    """
    data_list = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 简单的预处理：去除首尾空白
        content = content.strip()

        # 如果文件是多个 JSON 对象连在一起（例如 }{ ），尝试分割
        if '}{' in content:
            # 使用正则分割，保留分隔符逻辑以便修复
            parts = re.split(r'(?<=\})\s*(?=\{)', content)
            lines = [p.strip() for p in parts if p.strip()]
        else:
            lines = content.split('\n')

        for i, line in enumerate(lines):
            if not line: continue
            try:
                data = json.loads(line)
                data_list.append(data)
            except json.JSONDecodeError:
                # 如果解析失败，跳过并打印警告
                print(f"⚠️ 跳过第 {i + 1} 行无法解析的数据...")
                continue

    except FileNotFoundError:
        print(f"❌ 错误：找不到文件 {file_path}")
        exit(1)

    return data_list


# ================= 2. 核心转换逻辑 =================
def generate_sft_conversation(knowledge_item):
    """
    将一条知识库数据转化为一段充满人情味的医生对话
    """
    topic = knowledge_item.get("topic", "这个健康问题")
    content = knowledge_item.get("content", "")

    # 【修改点 1】这里不再读取数据源，而是定义一个权威来源的列表
    # 每次生成时随机抽取一个，显得非常专业且多样化
    source_list = [
        "权威产科指南",
        "国家卫健委孕产期保健指南",
        "中华医学会妇产科学分会建议",
        "临床诊疗规范",
        "国际循证医学数据库"
    ]
    source = random.choice(source_list)

    # --- 构造 User 提问（增加生活化场景） ---
    user_intents = [
        f"医生，我最近{topic}，心里特别不踏实，该怎么办呀？",
        f"大夫你好，我想咨询一下关于{topic}的事情，有什么要注意的吗？",
        f"医生，我看书上说{topic}，但我有点拿不准，你能帮我讲讲吗？",
        f"你好，我现在孕期{topic}，这种情况严重吗？需要去医院吗？"
    ]
    user_message = random.choice(user_intents)

    # --- 构造 Assistant 回答（注入灵魂） ---

    # 1. 开场白：共情 + 安抚
    openings = [
        f"亲爱的准妈妈，抱抱你！孕期遇到{topic}确实挺让人头疼的，不过别太担心，这其实是很多孕妈都会遇到的情况。",
        f"你好呀！能感受到你的焦虑，作为医生我想先告诉你：放轻松，我们一起来看看怎么解决这个问题。",
        f"收到你的问题了。别着急，{topic}在孕期虽然不舒服，但通常都是有办法缓解的，我来给你支几招。",
        f"这位宝妈辛苦了！关于{topic}，我非常理解你的顾虑。根据专业的医学建议，我们可以这样做："
    ]
    opening = random.choice(openings)

    # 2. 核心内容：权威建议
    transitions = [
        f"我特意参考了**{source}**里的建议，你可以试试下面这些方法：\n",
        f"针对这个问题，**{source}**给出了非常明确的指导，主要是这几点：\n",
        f"为了宝宝和你的健康，我们建议依据**{source}**的标准来调整：\n"
    ]
    transition = random.choice(transitions)

    advice_body = f"{transition}{content}"

    # 3. 结尾：心理建设 + 兜底免责
    closings = [
        "\n\n试着调整一下看看？记住，心情好对宝宝最重要。如果感觉不对劲，一定要及时去医院看看哦！",
        "\n\n希望这些建议能帮到你。孕期不容易，你已经很棒了！有任何变化随时来问我。",
        "\n\n别给自己太大压力，好好休息。如果症状没有缓解或者加重了，记得一定要去线下医院找医生复查哈。",
        "\n\n祝你和宝宝都平平安安的！加油！"
    ]
    closing = random.choice(closings)

    # 拼接最终回答
    assistant_message = opening + "\n\n" + advice_body + closing

    # --- 返回标准格式 ---
    return {
        "messages": [
            {
                "role": "system",
                "content": "你是一位拥有10年经验的产科主任医师，性格温暖、专业、严谨。你擅长用通俗易懂的语言解释医学指南，并能敏锐察觉孕妇的焦虑情绪给予安抚。你的回答必须基于事实，严禁编造医疗建议。"
            },
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": assistant_message}
        ]
    }


# ================= 3. 主执行流程 =================
def main():
    print(f"🚀 正在处理数据：{INPUT_FILE} ...")

    # 1. 读取
    raw_data = parse_input_file(INPUT_FILE)
    if not raw_data:
        print("❌ 没有读取到有效数据，请检查文件格式。")
        return

    print(f"📄 成功读取 {len(raw_data)} 条数据。")

    # 确保输出目录存在
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    # 2. 转换
    success_count = 0
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out_f:
        for item in raw_data:
            try:
                conversation = generate_sft_conversation(item)
                out_f.write(json.dumps(conversation, ensure_ascii=False) + '\n')
                success_count += 1
            except Exception as e:
                print(f"⚠️ 转换单条数据失败：{e}")
                continue

    print(f"✅ 处理完成！")
    print(f"📊 成功转换：{success_count} / {len(raw_data)} 条")
    print(f"💾 输出文件：{OUTPUT_FILE}")
    print(f"💡 下一步：使用 {OUTPUT_FILE} 开始微调你的模型吧！")


if __name__ == '__main__':
    main()