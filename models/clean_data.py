import json
import os

# 配置路径 (根据你的截图调整)
INPUT_FILE = 'dataset/pregnancy_kb_clean.jsonl'
OUTPUT_FILE = 'dataset/cleaned_2.jsonl'

# 1. 定义黑名单关键词 (直接删除)
DELETE_KEYWORDS = [
    "痴呆", "阿尔茨海默", "dementia", "UK Biobank", "蛋白质风险评分",
    "血管性痴呆", "认知障碍", "老年"
]

# 2. 定义可疑关键词 (标记出来，需要人工检查)
SUSPICIOUS_KEYWORDS = [
    "胎儿细胞", "父亲年龄小于30", "临界值指母亲年龄介于25-35岁",
    "早孕期（13-16周）", "中孕期（20周）"
]


def clean_dataset():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 错误：找不到文件 {INPUT_FILE}")
        print("请确认文件路径是否正确。")
        return

    cleaned_count = 0
    deleted_count = 0
    suspicious_items = []

    print(f"📂 正在读取并清洗: {INPUT_FILE} ...")

    # 使用 'w' 模式直接写入，避免内存占用过大
    with open(INPUT_FILE, 'r', encoding='utf-8') as f_in, \
            open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:

        for line_num, line in enumerate(f_in, 1):
            line = line.strip()
            if not line:
                continue

            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                print(f"   ⚠️  [跳过] 第 {line_num} 行 JSON 格式错误")
                deleted_count += 1
                continue

            # 确保是字典且有 content 字段
            if not isinstance(item, dict) or 'content' not in item:
                deleted_count += 1
                continue

            content_text = item.get('content', '') + " " + str(item.get('metadata', {}))
            item_id = item.get('id', f'line_{line_num}')

            # 规则 1: 检查黑名单 (直接删除 - 不写入输出文件)
            if any(keyword in content_text for keyword in DELETE_KEYWORDS):
                print(f"   🗑️  [删除] ID: {item_id} - 原因：包含无关领域关键词")
                deleted_count += 1
                continue

            # 规则 2: 检查可疑内容 (标记并记录日志，但保留数据供人工复核)
            is_suspicious = False
            for keyword in SUSPICIOUS_KEYWORDS:
                if keyword in content_text:
                    is_suspicious = True
                    suspicious_items.append({
                        "id": item_id,
                        "reason": f"包含可疑描述：'{keyword}'",
                        "line": line_num
                    })

            if is_suspicious:
                print(f"   ⚠️  [标记] ID: {item_id} - 需人工复核")

            # 通过检查，写入输出文件 (保持 JSONL 格式：每行一个 JSON)
            f_out.write(json.dumps(item, ensure_ascii=False) + '\n')
            cleaned_count += 1

    print("\n" + "=" * 50)
    print(f"✅ 清洗完成！")
    print(f"   - 已删除：{deleted_count} 条 (无关/格式错误)")
    print(f"   - 剩余干净数据：{cleaned_count} 条")
    print(f"   - 需人工复核：{len(suspicious_items)} 条")

    if suspicious_items:
        print("\n⚠️  【人工复核清单】请在 cleaned_2.jsonl 中重点检查以下 ID:")
        for item in suspicious_items:
            print(f"   - ID: {item['id']} (第 {item['line']} 行) | 原因：{item['reason']}")

    print(f"\n💾 干净数据已保存至：{OUTPUT_FILE}")
    print("   (格式为标准 JSONL，可直接用于后续导入)")


if __name__ == "__main__":
    clean_dataset()