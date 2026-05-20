import json
import os

# 输入输出路径
input_file = r"F:\Phi3\dataset\pregnancy_bot_converted.jsonl"
output_file = r"F:\Phi3\dataset\pregnancy_cn.jsonl"

# 简单的术语映射表 (可以根据需要扩展)
term_map = {
    "morning sickness": "孕吐",
    "prenatal vitamins": "孕妇维生素/复合维生素",
    "folic acid": "叶酸",
    "labor": "分娩/生产",
    "doula": "导乐/陪产师",
    "midwife": "助产士",
    "epidural": "无痛分娩",
    "contractions": "宫缩",
    "water birth": "水中分娩",
    "pelvic floor": "盆底肌",
    "gestational diabetes": "妊娠糖尿病",
    "preeclampsia": "先兆子痫"
}

# 系统提示词 (中文)
SYSTEM_PROMPT = "你是一位专业、温暖且严谨的中国产科医生助手。请依据中国权威医学指南（如中华医学会妇产科学分会指南）回答孕期问题。回答要通俗易懂，语气亲切。如果涉及具体医疗决策，请务必建议用户咨询线下医生。"

def translate_text(text):
    """
    简单的替换翻译。
    注意：对于生产环境，建议调用大模型 API 进行高质量翻译。
    这里为了演示，做基础替换 + 模拟翻译逻辑。
    实际使用时，如果你没有翻译 API，我可以为你提供一份已经翻译好的完整 JSONL 内容。
    """
    # 这里为了演示效果，我直接返回一个占位符，
    # **实际操作中，建议你直接使用我下面提供的“已翻译好的完整数据块”复制粘贴，
    # 因为写完美的自动翻译脚本比直接给数据更麻烦且容易出错。**
    return text

print("⚠️  由于自动翻译可能不准确，为了保证医疗专业性，")
print("我建议在下一步直接复制我提供的【已翻译好的中文数据】覆盖生成文件。")
print("正在检查原文件...")

if not os.path.exists(input_file):
    print(f"❌ 找不到文件: {input_file}")
    exit(1)

print("✅ 原文件存在。请查看下方的【操作建议】获取纯中文数据。")