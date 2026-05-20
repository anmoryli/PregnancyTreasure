import json
import os


def fix_jsonl_ids(input_file, output_file):
    """
    读取 JSONL 文件，修复重复的 ID，并保存为新文件。
    """
    if not os.path.exists(input_file):
        print(f"❌ 错误：找不到文件 {input_file}")
        print("💡 请确保你的数据文件与脚本在同一目录下。")
        return

    print(f"📂 正在读取：{input_file} ...")

    # 用于记录每个 ID 出现的次数
    id_counter = {}
    fixed_lines = []
    duplicate_count = 0

    # 逐行读取 JSONL 文件
    with open(input_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue  # 跳过空行

            try:
                # 解析单行 JSON
                data = json.loads(line)
                original_id = data.get('id')

                if not original_id:
                    # 如果没有 ID 字段，保留原样
                    fixed_lines.append(line + '\n')
                    continue

                # --- 核心去重逻辑 ---
                if original_id in id_counter:
                    # ID 已存在，计数+1，并重命名
                    id_counter[original_id] += 1
                    new_id = f"{original_id}_v{id_counter[original_id]}"
                    data['id'] = new_id
                    duplicate_count += 1
                    print(f"   🔄 第 {line_num} 行：ID '{original_id}' 重复，已重命名为 '{new_id}'")
                else:
                    # 第一次出现，记录并保留原 ID
                    id_counter[original_id] = 1

                # 将修改后的字典转回 JSON 字符串
                fixed_lines.append(json.dumps(data, ensure_ascii=False) + '\n')

            except json.JSONDecodeError:
                print(f"   ⚠️ 第 {line_num} 行 JSON 格式错误，已跳过。")
                fixed_lines.append(line + '\n')  # 保留原始行以防万一

    # 写入新文件
    print(f"\n💾 正在写入修复后的文件：{output_file} ...")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.writelines(fixed_lines)

    print(f"\n✅ 修复完成！")
    print(f"   原始文件：{input_file}")
    print(f"   新文件：{output_file}")
    print(f"   共修复了 {duplicate_count} 个重复 ID。")
    print(f"   💡 请使用生成的新文件进行后续的向量库导入。")


if __name__ == "__main__":
    # ================= 配置区域 =================
    # 在这里修改你的实际文件名
    INPUT_FILE = "dataset/zhenghe_kb_for_vectordb.jsonl"  # <--- 把这里改成你的实际文件名
    OUTPUT_FILE = "dataset/pregnancy_all.jsonl"
    # ===========================================

    fix_jsonl_ids(INPUT_FILE, OUTPUT_FILE)