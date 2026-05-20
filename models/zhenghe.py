import json
import random
import os

# ================= 配置区域 =================
INPUT_FILE = 'dataset/wanchengzhenghe.jsonl'  # 你的原始数据文件名
OUTPUT_FILE = 'dataset/bailian_final.jsonl'  # 输出的百炼训练数据文件名

# 定义基础系统提示语
BASE_SYSTEM_PROMPT = "你是一名资深的围产期医疗专家助手，依托权威指南和最新科研文献为用户提供专业服务。"

# 针对不同数据类型的 System Prompt 增强后缀
TYPE_SPECIFIC_INSTRUCTIONS = {
    "clinical_guideline": "回答时必须严格依据指南标准，数值和流程不可偏差，语气严谨权威。",
    "regulation": "回答时需引用相关法规条款，强调合规性和安全性，特别是涉及敏感人群（如孕妇）的规定。",
    "longitudinal_study": "回答时应基于纵向研究数据，解释趋势和稳定性，适当提及统计学术语但需通俗化解释。",
    "surveillance_data": "回答时需准确引用监测数据，区分不同地区和时间段，避免过度推断。",
    "sample_questions": "请模拟医生与患者的真实对话场景，使用温暖、共情的语气提出这些问题。",
    "treatment_strategy": "回答需提供清晰的治疗路径（首选、二线），强调个体化治疗和知情同意。",
    "default": "请提供专业、准确且易于理解的医疗建议。"
}


# 定义用户提问模板库
def generate_user_questions(topic, data_type):
    if not topic:
        return ["请介绍相关的专业知识。"]

    # 基础问题模板
    questions = [
        f"关于{topic}，最新的指南或研究是怎么说的？",
        f"医生，我想了解{topic}，需要注意什么？",
        f"请详细解释{topic}的标准和执行流程。",
        f"在围产期管理中，{topic}是如何界定的？",
        f"有没有关于{topic}的权威数据或共识？"
    ]

    # 针对特定类型的额外问题模板
    if data_type == "clinical_guideline":
        questions.extend([
            f"{topic}的诊断标准具体数值是多少？",
            f"遇到{topic}的情况，临床处理路径是什么？"
        ])
    elif data_type == "longitudinal_study":
        questions.extend([
            f"最新研究关于{topic}有什么发现？",
            f"{topic}在孕期到产后是如何变化的？"
        ])
    elif data_type == "sample_questions":
        questions.extend([
            f"产前检查时，医生通常会问哪些关于{topic}的问题？",
            f"如何与医生沟通关于{topic}的担忧？"
        ])

    return questions


# ================= 主处理逻辑 =================
def convert_data():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 错误：找不到文件 '{INPUT_FILE}'")
        return

    converted_count = 0
    error_count = 0

    print(f"🚀 开始处理文件：{INPUT_FILE} ...")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out_f:
        with open(INPUT_FILE, 'r', encoding='utf-8') as in_f:
            for line_num, line in enumerate(in_f, 1):
                line = line.strip()
                if not line:
                    continue

                try:
                    # 解析 JSON
                    data = json.loads(line)

                    # 提取字段
                    topic = data.get('topic', '围产期专业知识')
                    content = data.get('content', '')
                    data_type = data.get('type', 'default')

                    if not content:
                        continue

                    # 构建 System Message
                    base_prompt = BASE_SYSTEM_PROMPT
                    specific_instruction = TYPE_SPECIFIC_INSTRUCTIONS.get(data_type,
                                                                          TYPE_SPECIFIC_INSTRUCTIONS['default'])
                    system_msg = f"{base_prompt} {specific_instruction}"

                    # 生成 User Message
                    user_questions = generate_user_questions(topic, data_type)
                    user_msg = random.choice(user_questions)

                    # 构建百炼标准格式
                    train_sample = {
                        "messages": [
                            {"role": "system", "content": system_msg},
                            {"role": "user", "content": user_msg},
                            {"role": "assistant", "content": content}
                        ]
                    }

                    # 写入
                    out_f.write(json.dumps(train_sample, ensure_ascii=False) + '\n')
                    converted_count += 1

                except json.JSONDecodeError:
                    print(f"⚠️ 第 {line_num} 行 JSON 格式错误，已跳过。")
                    error_count += 1
                except Exception as e:
                    print(f"❌ 第 {line_num} 行发生错误：{e}")
                    error_count += 1

    print("=" * 50)
    print(f"✅ 转换完成！")
    print(f"📁 输出文件：{OUTPUT_FILE}")
    print(f"📊 成功转换：{converted_count} 条数据")
    if error_count > 0:
        print(f"⚠️ 跳过/错误：{error_count} 条")
    print("=" * 50)
    print("👉 下一步：上传至阿里云百炼 -> 数据中心 -> 微调训练数据")


if __name__ == '__main__':
    convert_data()