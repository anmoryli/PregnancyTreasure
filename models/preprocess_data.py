import json
import os

# ================= 配置区域 =================
# 请确保这里填写的文件名和你截图中的文件名一致
INPUT_FILE = r'dataset/pregnancy_kb_clean.jsonl'  # <--- 注意后缀是 .jsonl
OUTPUT_FILE = r'dataset/pregnancy_kb_processed.json'  # 输出为标准 JSON 列表，方便后续导入


# ================= 辅助函数：智能推断元数据 =================
def infer_metadata(item):
    """
    根据现有字段推断并增强元数据
    """
    content = item.get('content', '')
    doc_type = item.get('type', '')
    topic = item.get('topic', '')

    # --- 1. 地域级别标记 (Region Level) ---
    region_level = "national"
    region_tag = "【国家级】"

    # 检测关键词：金寨、安徽（如果不是金寨）、地方标准等
    if "金寨" in content or "金寨" in topic:
        region_level = "local_jinzhai"
        region_tag = "【地方级 - 金寨县】"
    elif "安徽" in content and "金寨" not in content:
        region_level = "provincial"
        region_tag = "【省级】"
    elif "地方" in doc_type or "local" in doc_type:
        region_level = "local_general"
        region_tag = "【地方级】"

    # 将标记加到 content 开头 (如果还没有)
    if not content.startswith("【"):
        item['content'] = f"{region_tag} {content}"

    # --- 2. 适用人群推断 (Target Audience) ---
    audience = "general"
    # 根据 type 判断
    if doc_type in ['legal_requirement', 'legal_regulation', 'management_requirement']:
        audience = "manager"  # 管理者/医生
    elif doc_type in ['technical_standard', 'reference_standard', 'validation_method']:
        audience = "doctor"  # 医生/检验师
    elif doc_type in ['risk_classification', 'risk_mgmt', 'informed_consent']:
        audience = "doctor"  # 主要是医生操作，但也涉及患者知情
    elif "孕妇" in topic or "产妇" in topic:
        audience = "pregnant_woman"

    item['target_audience'] = audience

    # --- 3. 孕周阶段推断 (Pregnancy Stage) ---
    stage = "all_stages"
    text_to_check = (topic + " " + content).lower()

    if any(k in text_to_check for k in ['孕前', '备孕', '婚前', '产前诊断']):
        # 产前诊断通常贯穿，但很多在早中期，这里暂定为全周期或根据具体词细化
        if "产前诊断" in topic:
            stage = "pre_and_mid_pregnancy"
        else:
            stage = "pre_pregnancy"
    elif any(k in text_to_check for k in ['早孕', '孕早期', '11-13 周', 'nt']):
        stage = "first_trimester"
    elif any(k in text_to_check for k in ['中孕', '孕中期', '15-20 周', '唐筛', '无创', '羊穿', '20-24 周', '大排畸']):
        stage = "second_trimester"
    elif any(k in text_to_check for k in ['晚孕', '孕晚期', '28 周', '37 周', '胎心监护', '分娩']):
        stage = "third_trimester"
    elif any(k in text_to_check for k in ['产后', '新生儿', '随访']):
        stage = "postpartum"

    item['pregnancy_stage'] = stage
    item['region_level'] = region_level

    return item


# ================= 主处理流程 =================
def process_jsonl():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 错误：找不到文件 {INPUT_FILE}")
        print("💡 提示：请检查文件名是否正确，当前目录下文件有：")
        print(os.listdir('.'))
        return

    print(f"🚀 开始处理 JSONL 文件：{INPUT_FILE} ...")

    cleaned_items = []
    error_count = 0
    line_count = 0

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            line_count += 1
            try:
                # 解析单行 JSON
                item = json.loads(line)

                # 基础校验
                if 'id' not in item or 'content' not in item:
                    print(f"⚠️ 第 {line_num} 行缺少 id 或 content，已跳过")
                    continue

                # 执行增强
                enhanced_item = infer_metadata(item)
                cleaned_items.append(enhanced_item)

            except json.JSONDecodeError as e:
                error_count += 1
                print(f"⚠️ 第 {line_num} 行 JSON 格式错误：{e}")
                # 可以选择打印出错的那一行内容以便调试
                # print(f"Content: {line[:100]}...")

    if not cleaned_items:
        print("❌ 错误：未能提取任何有效数据。")
        return

    print(f"📊 处理完成：成功解析 {len(cleaned_items)} 条，报错 {error_count} 条，总行数 {line_count}")

    # ================= 输出去重后的结果 =================
    # 再次检查 ID 重复
    seen_ids = set()
    final_data = []
    duplicates = 0
    for item in cleaned_items:
        if item['id'] in seen_ids:
            duplicates += 1
        else:
            seen_ids.add(item['id'])
            final_data.append(item)

    if duplicates > 0:
        print(f"⚠️ 发现并移除了 {duplicates} 条重复 ID 的数据")

    # 保存为标准 JSON 列表
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 成功！清洗后的数据已保存至：{OUTPUT_FILE}")

    # 预览第一条数据
    if final_data:
        print("\n📝 数据预览 (第一条):")
        print(json.dumps(final_data[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    process_jsonl()