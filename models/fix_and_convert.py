import json
import os
import uuid
from datetime import datetime

# ================= 配置区域 =================
INPUT_FILE = 'dataset/zhenghe.jsonl'
OUTPUT_FILE = 'dataset/wanchengzhenghe.jsonl'
REPAIR_REPORT_FILE = '修复报告.txt'

# 用于生成唯一 ID 的计数器
id_counter = 10000


def generate_unique_id():
    global id_counter
    id_counter += 1
    return f"fixed_{id_counter}_{int(datetime.now().timestamp())}"


def get_fallback_content(topic):
    """当 content 为空时，根据 topic 生成一个安全的兜底回答"""
    if not topic or topic == "无主题":
        return "您好，关于您咨询的问题，由于具体信息暂时缺失，建议您携带相关检查报告咨询线下专业医生，以获得最准确的指导。"
    return f"关于{topic}的相关详细数据和指南内容正在整理中。基于一般医疗原则，建议您关注官方发布的最新指南，并在产检时详细咨询您的主治医生。"


def repair_and_convert():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 错误：找不到文件 '{INPUT_FILE}'")
        return

    total_lines = 0
    repaired_count = 0
    valid_count = 0

    repair_log = []

    print(f"🚀 开始修复并转换文件：{INPUT_FILE} ...")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out_f:
        with open(INPUT_FILE, 'r', encoding='utf-8') as in_f:
            for line_num, line in enumerate(in_f, 1):
                line = line.strip()
                if not line:
                    continue

                total_lines += 1
                is_repaired = False
                repair_reasons = []

                try:
                    data = json.loads(line)

                    # --- 检查并修复 ID ---
                    if not data.get('id'):
                        data['id'] = generate_unique_id()
                        repair_reasons.append("ID 缺失 -> 已自动生成")
                        is_repaired = True

                    # --- 检查并修复 Topic ---
                    if not data.get('topic') or data.get('topic') == "无主题":
                        # 尝试从 content 中提取关键词作为 topic (简单策略)
                        content_preview = data.get('content', '')[:20]
                        if content_preview:
                            data['topic'] = f"未分类知识 ({content_preview}...)"
                        else:
                            data['topic'] = "围产期通用咨询"
                        repair_reasons.append("主题缺失 -> 已自动归类")
                        is_repaired = True

                    # --- 检查并修复 Content (核心修复) ---
                    if not data.get('content') or len(data.get('content', '').strip()) == 0:
                        original_topic = data.get('topic')
                        data['content'] = get_fallback_content(original_topic)
                        repair_reasons.append(f"内容为空 -> 已生成兜底回答 (原主题:{original_topic})")
                        is_repaired = True

                    # 如果发生了任何修复，记录日志
                    if is_repaired:
                        repaired_count += 1
                        repair_log.append({
                            "line": line_num,
                            "original_id": data.get('id', 'N/A'),  # 注意：此时 ID 可能已被修复
                            "reasons": repair_reasons,
                            "new_content_preview": data['content'][:50] + "..."
                        })
                    else:
                        valid_count += 1

                    # 构建最终的训练样本 (标准格式)
                    # 这里我们直接使用修复后的 data 中的 content
                    train_sample = {
                        "messages": [
                            {"role": "system",
                             "content": "你是一名资深的孕产期医疗专家助手，依托权威指南和最新科研文献为用户提供专业服务。"},
                            {"role": "user", "content": f"请介绍关于{data['topic']}的知识。"},
                            {"role": "assistant", "content": data['content']}
                        ]
                    }

                    out_f.write(json.dumps(train_sample, ensure_ascii=False) + '\n')

                except json.JSONDecodeError:
                    print(f"⚠️ 第 {line_num} 行 JSON 格式严重错误，无法修复，已跳过。")
                    repair_log.append({
                        "line": line_num,
                        "error": "JSON 格式错误，无法解析",
                        "raw_preview": line[:50]
                    })
                except Exception as e:
                    print(f"❌ 第 {line_num} 行发生未知错误：{e}")
                    repair_log.append({
                        "line": line_num,
                        "error": str(e)
                    })

    # 写入修复报告
    with open(REPAIR_REPORT_FILE, 'w', encoding='utf-8') as report_f:
        report_f.write("=" * 60 + "\n")
        report_f.write("🛠️ 数据修复报告\n")
        report_f.write("=" * 60 + "\n")
        report_f.write(f"原始总行数: {total_lines}\n")
        report_f.write(f"✅ 原本有效数据: {valid_count} 条\n")
        report_f.write(f"🔧 已修复数据: {repaired_count} 条\n")
        report_f.write(f"📁 输出文件: {OUTPUT_FILE}\n")
        report_f.write("-" * 60 + "\n")
        report_f.write("📋 详细修复记录:\n")

        if repair_log:
            for item in repair_log:
                report_f.write(f"\n[行 {item['line']}]\n")
                if 'reasons' in item:
                    for reason in item['reasons']:
                        report_f.write(f"  - {reason}\n")
                    report_f.write(f"  新内容预览: {item['new_content_preview']}\n")
                elif 'error' in item:
                    report_f.write(f"  错误: {item['error']}\n")
                    if 'raw_preview' in item:
                        report_f.write(f"  原始片段: {item['raw_preview']}\n")
        else:
            report_f.write("无需修复，所有数据均完好。\n")

        report_f.write("\n" + "=" * 60 + "\n")
        report_f.write("💡 建议：检查修复后的数据，特别是兜底回答是否符合预期。\n")

    print("=" * 60)
    print(f"✅ 修复与转换完成！")
    print(f"📁 完整数据文件：{OUTPUT_FILE} (共 {valid_count + repaired_count} 条)")
    print(f"📄 修复报告文件：{REPAIR_REPORT_FILE}")
    print(f"📊 统计:")
    print(f"   - 原本有效: {valid_count}")
    print(f"   - 成功修复: {repaired_count}")
    print(f"   - 无法修复: {total_lines - valid_count - repaired_count}")
    print("=" * 60)
    print("👉 下一步：使用 {OUTPUT_FILE} 进行微调训练")


if __name__ == '__main__':
    repair_and_convert()