import json
import os

INPUT_FILE = 'dataset/zhenghe.jsonl'


def diagnose_data_loss():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到文件 {INPUT_FILE}")
        return

    total_lines = 0
    empty_content_count = 0
    json_error_count = 0
    missing_field_count = 0

    empty_samples = []
    error_samples = []

    print("🔍 开始诊断数据流失原因...\n")

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            total_lines += 1

            try:
                data = json.loads(line)
                content = data.get('content', '')

                # 检查 content 是否为空
                if not content or len(content.strip()) == 0:
                    empty_content_count += 1
                    # 记录前5个样本供查看
                    if len(empty_samples) < 5:
                        empty_samples.append({
                            "line": line_num,
                            "topic": data.get('topic', '无主题'),
                            "id": data.get('id', '无ID')
                        })

            except json.JSONDecodeError:
                json_error_count += 1
                if len(error_samples) < 5:
                    error_samples.append(f"第 {line_num} 行: {line[:50]}...")

            except Exception:
                missing_field_count += 1

    print("=" * 60)
    print(f"📊 诊断报告")
    print("=" * 60)
    print(f"原始总行数: {total_lines}")
    print(f"✅ 有效数据 (预计): {total_lines - empty_content_count - json_error_count}")
    print("-" * 40)
    print(f"🗑️ 因内容为空被剔除: {empty_content_count} 条")
    if empty_samples:
        print("   (示例被剔除的数据):")
        for item in empty_samples:
            print(f"     - 行 {item['line']}: ID={item['id']}, 主题={item['topic']}")

    print(f"🗑️ 因JSON格式错误被剔除: {json_error_count} 条")
    if error_samples:
        print("   (示例错误行):")
        for err in error_samples:
            print(f"     - {err}")

    print("=" * 60)
    if empty_content_count > 0:
        print("💡 结论：大部分数据丢失是因为 'content' 字段为空。")
        print("   这是正常的清洗过程，避免训练出只会说空话的模型。")
        print("   如果你想保留这些数据，需要检查原始数据源是否缺失了正文内容。")
    else:
        print("💡 结论：数据流失原因不明，建议检查其他字段。")


if __name__ == '__main__':
    diagnose_data_loss()