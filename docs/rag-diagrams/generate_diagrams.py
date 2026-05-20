# -*- coding: utf-8 -*-
"""
孕期宝 RAG 系统架构图生成脚本
生成 RAG 技术详解文档中的所有架构图
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.font_manager as fm
import numpy as np
import os

# 设置中文字体
FONT_PATH = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
fm.fontManager.addfont(FONT_PATH)
plt.rcParams['font.family'] = 'WenQuanYi Zen Hei'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = "/root/apps/yunqibao/docs/rag-diagrams"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============ 通用样式 ============
COLORS = {
    'title_bg': '#1a1a2e',
    'java': '#4361ee',
    'python': '#7209b7',
    'milvus': '#f72585',
    'mysql': '#4cc9f0',
    'user': '#06d6a0',
    'llm': '#ffd166',
    'rag': '#ef476f',
    'arrow': '#6c757d',
    'text_dark': '#212529',
    'text_light': '#ffffff',
    'bg': '#f8f9fa',
    'card_bg': '#ffffff',
    'success': '#06d6a0',
    'warning': '#ffd166',
    'danger': '#ef476f',
    'info': '#4cc9f0',
    'pending': '#adb5bd',
    'processing': '#4361ee',
    'light_blue': '#e3f2fd',
    'light_purple': '#f3e5f5',
    'light_pink': '#fce4ec',
    'light_green': '#e8f5e9',
}

def setup_fig(w, h, title=""):
    fig, ax = plt.subplots(1, 1, figsize=(w, h))
    fig.patch.set_facecolor(COLORS['bg'])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis('off')
    if title:
        fig.suptitle(title, fontsize=18, fontweight='bold', color=COLORS['text_dark'], y=0.96)
    return fig, ax


def draw_box(ax, x, y, w, h, text, color, text_color='white', fontsize=10, alpha=1.0, radius=0.3):
    """绘制圆角矩形盒子"""
    box = FancyBboxPatch((x, y), w, h,
                          boxstyle=f"round,pad=0.05,rounding_size={radius}",
                          facecolor=color, edgecolor='none', alpha=alpha, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, text, ha='center', va='center',
            fontsize=fontsize, color=text_color, fontweight='bold', zorder=3)
    return box


def draw_arrow(ax, x1, y1, x2, y2, color=None, style='->', lw=1.5):
    """绘制箭头"""
    if color is None:
        color = COLORS['arrow']
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw),
                zorder=1)


def draw_label_arrow(ax, x1, y1, x2, y2, label='', color=None, lw=1.5, label_offset=(0, 0)):
    """绘制带标签的箭头"""
    if color is None:
        color = COLORS['arrow']
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=lw),
                zorder=1)
    if label:
        mx, my = (x1+x2)/2 + label_offset[0], (y1+y2)/2 + label_offset[1]
        ax.text(mx, my, label, ha='center', va='center', fontsize=8,
                color=COLORS['text_dark'], style='italic', zorder=3)


# ============ 图1: RAG 两大检索源 ============
def draw_diagram_01():
    fig, ax = setup_fig(14, 7, "图1：RAG 两大检索源")

    # 用户提问
    draw_box(ax, 5.5, 6.2, 3, 0.7, '用户提问: "我最近心情怎么样？"', COLORS['user'], fontsize=11)

    # 箭头
    draw_arrow(ax, 5.5, 6.55, 3.5, 6.55, COLORS['user'], lw=2)
    draw_arrow(ax, 10.5, 6.55, 8.5, 6.55, COLORS['user'], lw=2)

    # 分叉线
    ax.plot([7, 5.5], [5.2, 5.2], color=COLORS['user'], lw=2, zorder=1)
    ax.plot([7, 8.5], [5.2, 5.2], color=COLORS['user'], lw=2, zorder=1)
    draw_arrow(ax, 7, 6.2, 7, 5.2, COLORS['user'], lw=2)

    # 左侧：用户私有数据
    draw_box(ax, 0.5, 4.0, 5, 1.2, '检索用户私有数据', COLORS['java'], fontsize=13)
    draw_box(ax, 0.5, 2.2, 5, 1.8, '你上周写的日记、心情记录、\n体重数据、语音转文字...\n(user_id = 当前用户)', '#e3f2fd', COLORS['text_dark'], fontsize=10, alpha=0.7)

    # 右侧：全局知识库
    draw_box(ax, 8.5, 4.0, 5, 1.2, '检索全局知识库', COLORS['milvus'], fontsize=13)
    draw_box(ax, 8.5, 2.2, 5, 1.8, '孕期营养指南、产检注意事项、\n宝宝发育标准、孕期心理知识...\n(user_id = -1)', '#fce4ec', COLORS['text_dark'], fontsize=10, alpha=0.7)

    # 底部：合并
    ax.plot([3, 3, 7], [2.2, 1.2, 1.2], color=COLORS['arrow'], lw=2, zorder=1)
    ax.plot([11, 11, 7], [2.2, 1.2, 1.2], color=COLORS['arrow'], lw=2, zorder=1)
    draw_arrow(ax, 7, 2.2, 7, 1.2, COLORS['arrow'], lw=2)
    draw_arrow(ax, 7, 1.2, 7, 0.4, COLORS['arrow'], lw=2)

    draw_box(ax, 5, 0.0, 4, 0.7, '合并排序 → Top K 结果 → AI 回答', COLORS['llm'], COLORS['text_dark'], fontsize=10)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "01-RAG检索源.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[1/8] 01-RAG检索源.png")


# ============ 图2: 三层架构图 ============
def draw_diagram_02():
    fig, ax = setup_fig(14, 9, "图2：RAG 三层架构")

    # 第一层：Java
    box1 = FancyBboxPatch((0.3, 6.0), 13.4, 2.5,
                           boxstyle="round,pad=0.1,rounding_size=0.3",
                           facecolor=COLORS['java'], edgecolor='#2b4acb', lw=2, alpha=0.15, zorder=1)
    ax.add_patch(box1)
    draw_box(ax, 0.3, 7.8, 13.4, 0.6, '第一层：Java 后端（Spring Boot，端口 9677）', COLORS['java'], fontsize=12)
    items_java = [
        "接收用户记录（文字/语音/照片/文件/产检报告）",
        "将待嵌入数据写入 MySQL embed_task 任务队列",
        "定时扫描队列，调用 Python 服务执行嵌入",
        "AI 对话时调用 Python 服务进行检索",
        "将检索结果拼接到 AI 提示词中",
    ]
    for i, item in enumerate(items_java):
        ax.text(0.8, 7.4 - i * 0.35, f"· {item}", fontsize=9, color=COLORS['text_dark'], zorder=3)

    # 第二层：Python
    box2 = FancyBboxPatch((0.3, 3.3), 13.4, 2.3,
                           boxstyle="round,pad=0.1,rounding_size=0.3",
                           facecolor=COLORS['python'], edgecolor='#5a08a0', lw=2, alpha=0.15, zorder=1)
    ax.add_patch(box2)
    draw_box(ax, 0.3, 5.0, 13.4, 0.6, '第二层：Python RAG 服务（FastAPI，端口 8004）', COLORS['python'], fontsize=12)
    items_py = [
        "调用通义千问 Embedding 模型生成 1024 维向量",
        "将向量写入 Milvus 向量数据库",
        "将用户问题转换为向量，在 Milvus 中检索",
        "加载和分块知识库文件（PDF/DOCX/MD）",
        "用 LLM 重写用户问题，提高检索准确性",
    ]
    for i, item in enumerate(items_py):
        ax.text(0.8, 4.6 - i * 0.35, f"· {item}", fontsize=9, color=COLORS['text_dark'], zorder=3)

    # 第三层：Milvus
    box3 = FancyBboxPatch((0.3, 0.8), 13.4, 2.1,
                           boxstyle="round,pad=0.1,rounding_size=0.3",
                           facecolor=COLORS['milvus'], edgecolor='#c41e6a', lw=2, alpha=0.15, zorder=1)
    ax.add_patch(box3)
    draw_box(ax, 0.3, 2.3, 13.4, 0.6, '第三层：Milvus 向量数据库（端口 19530）', COLORS['milvus'], fontsize=12)
    items_mv = [
        "存储所有文本的向量表示（1024 维浮点数数组）",
        "支持高效的相似度搜索（内积 IP）",
        "支持按 user_id 过滤（隔离用户私有数据与全局百科）",
    ]
    for i, item in enumerate(items_mv):
        ax.text(0.8, 1.9 - i * 0.35, f"· {item}", fontsize=9, color=COLORS['text_dark'], zorder=3)

    # 层间箭头
    for x in [7, 8, 9]:
        draw_arrow(ax, x, 6.0, x, 5.6, COLORS['arrow'], lw=2)
        draw_arrow(ax, x, 3.3, x, 2.9, COLORS['arrow'], lw=2)

    ax.text(9.5, 5.8, 'HTTP 调用', fontsize=9, color=COLORS['arrow'], style='italic')
    ax.text(9.5, 3.1, '读写向量', fontsize=9, color=COLORS['arrow'], style='italic')

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "02-三层架构.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[2/8] 02-三层架构.png")


# ============ 图3: 写入流程图 ============
def draw_diagram_03():
    fig, ax = setup_fig(14, 11, "图3：写入流程（用户数据 → 向量入库）")

    steps = [
        ("用户写了一条日记", COLORS['user'], 10.2),
        ("MemoController.addText()", COLORS['java'], 9.2),
        ("拼接: 标题 + 内容", COLORS['java'], 8.2),
        ("EmbedTaskService.submitUpsert()", COLORS['java'], 7.2),
        ("写入 MySQL embed_task 表\nstatus = pending", COLORS['mysql'], 6.0),
        ("等待最多 10 秒", COLORS['pending'], 5.0),
        ("EmbedTaskRunner.processPendingTasks()\n每 10 秒执行一次", COLORS['processing'], 3.8),
        ("查询 pending 任务\n更新 status = processing", COLORS['processing'], 2.8),
        ("RagService.embedSync()\nHTTP POST → Python 服务", COLORS['python'], 1.6),
        ("text-embedding-v3 生成向量\nMilvus insert → yunji_rag", COLORS['milvus'], 0.4),
    ]

    for i, (text, color, y) in enumerate(steps):
        box_w = 7.5
        box_h = 0.7 if '\n' not in text else (1.1 if text.count('\n') == 1 else 1.3)
        draw_box(ax, 3.0, y, box_w, box_h, text, color, fontsize=10, radius=0.2)
        if i < len(steps) - 1:
            next_y = steps[i+1][2]
            next_h = 0.7 if '\n' not in steps[i+1][0] else (1.1 if steps[i+1][0].count('\n') == 1 else 1.3)
            draw_arrow(ax, 6.75, y, 6.75, next_y + next_h, COLORS['arrow'], lw=1.5)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "03-写入流程.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[3/8] 03-写入流程.png")


# ============ 图4: 检索流程图 ============
def draw_diagram_04():
    fig, ax = setup_fig(14, 13, "图4：检索流程（用户提问 → AI 生成回答）")

    steps = [
        ('用户问："我最近心情怎么样？"', COLORS['user'], 12.0),
        ("AiController.chatStream()", COLORS['java'], 11.0),
        ("RagService.getRelevant(question, userId)", COLORS['java'], 10.0),
        ("HTTP GET → Python RAG 服务 /api/v1/query", COLORS['python'], 9.0),
        ("rewrite_query() → LLM 重写问题\n→ '用户近期心情记录和情绪变化'", COLORS['python'], 7.8),
        ("text-embedding-v3 转换为 1024 维向量", COLORS['python'], 6.6),
        ("Milvus search 双区检索:\n· user_id = 当前用户 (私有数据)\n· user_id = -1 (全局百科)", COLORS['milvus'], 5.0),
        ("合并排序, 按 top_k 返回结果", COLORS['milvus'], 3.8),
        ("返回: [相关片段1 (0.92), 片段2 (0.87), ...]", COLORS['info'], 2.7),
        ("AiController: 拼接到 system prompt\n+ 提取图片URL", COLORS['java'], 1.5),
        ("systemPrompt + 用户问题 → GPT-5.2\nSSE 流式推送给用户", COLORS['llm'], 0.3),
    ]

    for i, (text, color, y) in enumerate(steps):
        box_h = 0.7 if '\n' not in text else (1.0 if text.count('\n') == 1 else (1.3 if text.count('\n') == 2 else 1.5))
        draw_box(ax, 2.5, y, 9.0, box_h, text, color, fontsize=9.5, radius=0.2)
        if i < len(steps) - 1:
            next_y = steps[i+1][2]
            next_h = 0.7 if '\n' not in steps[i+1][0] else (1.0 if steps[i+1][0].count('\n') == 1 else (1.3 if steps[i+1][0].count('\n') == 2 else 1.5))
            draw_arrow(ax, 7.0, y, 7.0, next_y + next_h, COLORS['arrow'], lw=1.5)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "04-检索流程.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[4/8] 04-检索流程.png")


# ============ 图5: 文本清洗流程图 ============
def draw_diagram_05():
    fig, ax = setup_fig(14, 7.5, "图5：文本清洗流程（clean_text）")

    steps = [
        ("原始文本\n(含噪声)", COLORS['danger']),
        ("保护 URL\n替换为占位符", '#ff9800'),
        ("去除分页标记\n\"第3页\" \"—— 5 ——\"", '#ff9800'),
        ("合并空行\n多个换行→一个", '#ff9800'),
        ("去多余空格\n多个空格→一个", '#ff9800'),
        ("过滤空行和\n纯数字行", '#ff9800'),
        ("还原 URL\n占位符→原始链接", '#ff9800'),
        ("清洗后文本\n(干净可嵌入)", COLORS['success']),
    ]

    n = len(steps)
    box_w = 1.4
    box_h = 1.6
    gap = 0.25
    start_x = (14 - n * (box_w + gap) + gap) / 2

    for i, (text, color) in enumerate(steps):
        x = start_x + i * (box_w + gap)
        draw_box(ax, x, 3.5, box_w, box_h, text, color, fontsize=9, radius=0.15)
        if i < n - 1:
            draw_arrow(ax, x + box_w, 4.3, x + box_w + gap, 4.3, COLORS['arrow'], lw=1.5)

    # 底部示例
    ax.text(7, 2.8, "示例:", fontsize=11, fontweight='bold', ha='center', color=COLORS['text_dark'])
    draw_box(ax, 0.5, 0.8, 6, 1.6, '"第3页 共12页\n\nhttps://example.com\n\n2026\n今天感受到了胎动，好开心！"', '#ffe0b2', COLORS['text_dark'], fontsize=8, radius=0.15)
    draw_arrow(ax, 6.5, 1.6, 7.5, 1.6, COLORS['success'], lw=2)
    draw_box(ax, 7.5, 0.8, 6, 1.6, '"今天感受到了胎动，好开心！\nhttps://example.com"', '#c8e6c9', COLORS['text_dark'], fontsize=9, radius=0.15)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "05-文本清洗流程.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[5/8] 05-文本清洗流程.png")


# ============ 图6: 文本分块示意图 ============
def draw_diagram_06():
    fig, ax = setup_fig(14, 8, "图6：文本分块（Chunking）与重叠（Overlap）")

    # 顶部：分隔符优先级
    ax.text(7, 7.3, "分隔符优先级:", fontsize=11, fontweight='bold', ha='center', color=COLORS['text_dark'])

    separators = [
        ("\\n\\n\n(段落)", '#4caf50'),
        ("\\n\n(行)", '#66bb6a'),
        ("。\n(句号)", '#81c784'),
        ("！？；\n(标点)", '#a5d6a7'),
        ("空格", '#c8e6c9'),
        ("逐字符", '#e8f5e9'),
    ]

    start_x = 1.0
    for text, color in separators:
        w = 1.7
        draw_box(ax, start_x, 6.5, w, 0.6, text, color, COLORS['text_dark'], fontsize=9, radius=0.1)
        if start_x > 1.0:
            draw_arrow(ax, start_x - 0.2, 6.8, start_x, 6.8, COLORS['arrow'], lw=1.2)
        start_x += w + 0.15

    ax.text(12.5, 6.8, "优先", fontsize=9, color=COLORS['text_dark'], style='italic', ha='center')
    ax.annotate('', xy=(12.5, 6.5), xytext=(12.5, 6.0),
                arrowprops=dict(arrowstyle='->', color=COLORS['text_dark'], lw=1.2))

    # 中部：分块重叠示意
    ax.text(7, 5.5, "chunk_overlap 重叠示意 (chunk_size=1500, overlap=100):", fontsize=11, fontweight='bold', ha='center', color=COLORS['text_dark'])

    chunks = [
        ("第1块\n(0 ~ 1500)", COLORS['java'], 0.5),
        ("第2块\n(1400 ~ 2900)", COLORS['python'], 3.2),
        ("第3块\n(2800 ~ 4300)", COLORS['milvus'], 5.9),
        ("第4块\n(4200 ~ 5700)", COLORS['llm'], 8.6),
    ]

    for text, color, x in chunks:
        # 主块
        box = FancyBboxPatch((x, 3.8), 2.8, 1.2,
                              boxstyle="round,pad=0.05,rounding_size=0.15",
                              facecolor=color, edgecolor='none', alpha=0.85, zorder=2)
        ax.add_patch(box)
        ax.text(x + 1.4, 4.4, text, ha='center', va='center',
                fontsize=9, color='white', fontweight='bold', zorder=3)

    # 重叠标注
    ax.text(3.1, 3.55, "重叠100字", fontsize=8, color=COLORS['danger'], fontweight='bold', ha='center')
    ax.annotate('', xy=(3.2, 3.8), xytext=(3.2, 3.15),
                arrowprops=dict(arrowstyle='->', color=COLORS['danger'], lw=1.2))
    ax.text(5.8, 3.55, "重叠100字", fontsize=8, color=COLORS['danger'], fontweight='bold', ha='center')
    ax.annotate('', xy=(5.9, 3.8), xytext=(5.9, 3.15),
                arrowprops=dict(arrowstyle='->', color=COLORS['danger'], lw=1.2))

    # 底部：短文本 vs 长文本
    ax.text(7, 2.7, "数据类型与分块策略:", fontsize=11, fontweight='bold', ha='center', color=COLORS['text_dark'])

    draw_box(ax, 0.5, 1.2, 5.5, 1.2, "长文档 (知识库 PDF/DOCX/MD)\n→ RecursiveCharacterTextSplitter 分块\nchunk_size=1500, overlap=100", COLORS['light_blue'], COLORS['text_dark'], fontsize=9, radius=0.15)

    draw_box(ax, 7.5, 1.2, 6, 1.2, "短文本 (用户记录/消息/图片描述)\n→ 不分块, 整段嵌入\n上限 10000 字符", COLORS['light_green'], COLORS['text_dark'], fontsize=9, radius=0.15)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "06-文本分块.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[6/8] 06-文本分块.png")


# ============ 图7: 任务状态机 ============
def draw_diagram_07():
    fig, ax = setup_fig(14, 8, "图7：嵌入任务状态机")

    states = {
        'pending':      (1.0, 5.0, COLORS['warning'], 'pending\n(等待处理)'),
        'waiting':      (1.0, 1.5, COLORS['pending'], 'waiting_enrich\n(等待AI丰富化)'),
        'processing':   (5.5, 5.0, COLORS['processing'], 'processing\n(处理中)'),
        'success':      (10.0, 5.0, COLORS['success'], 'success\n(成功)'),
        'failed':       (10.0, 1.5, COLORS['danger'], 'failed\n(最终失败)'),
    }

    for key, (x, y, color, label) in states.items():
        draw_box(ax, x, y, 2.5, 1.2, label, color, fontsize=10, radius=0.2)

    # pending → processing
    draw_label_arrow(ax, 3.5, 5.6, 5.5, 5.6, '调度器拾取')

    # processing → success
    draw_label_arrow(ax, 8.0, 5.6, 10.0, 5.6, '成功')

    # processing → failed
    draw_label_arrow(ax, 6.75, 5.0, 6.75, 2.7, '失败\n(超过3次)', label_offset=(1.0, 0))

    # processing → pending (retry)
    draw_label_arrow(ax, 5.5, 4.5, 3.5, 4.5, '重试\n(未超3次)', label_offset=(0, 0.3))

    # submitUpsert
    ax.text(0.5, 6.8, 'submitUpsert()', fontsize=9, color=COLORS['text_dark'], style='italic')
    draw_arrow(ax, 1.2, 6.6, 1.8, 6.2, COLORS['text_dark'], lw=1.2)

    # waiting → pending
    ax.text(0.5, 3.5, 'activateTask()', fontsize=9, color=COLORS['text_dark'], style='italic')
    draw_label_arrow(ax, 2.3, 1.5, 2.3, 3.8, 'AI丰富化\n完成', label_offset=(1.0, -0.2))

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "07-任务状态机.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[7/8] 07-任务状态机.png")


# ============ 图8: 多源异构统一处理 ============
def draw_diagram_08():
    fig, ax = setup_fig(14, 10, "图8：多源异构数据统一处理")

    # 顶部：各数据源
    sources = [
        ("文字记录\nsource=memo", COLORS['java'], 0.5),
        ("照片记录\nsource=image_desc", COLORS['milvus'], 3.0),
        ("产检报告\nsource=pdf", COLORS['danger'], 5.5),
        ("对话消息\nsource=message", COLORS['warning'], 8.0),
        ("文件/PDF\nsource=memo", COLORS['info'], 10.5),
    ]

    for text, color, x in sources:
        draw_box(ax, x, 8.0, 2.2, 1.2, text, color, fontsize=9.5, radius=0.15)

    # 箭头汇聚
    for x in [1.6, 4.1, 6.6, 9.1, 11.6]:
        ax.plot([x, x, 7], [8.0, 7.3, 7.3], color=COLORS['arrow'], lw=1.5, zorder=1)
    draw_arrow(ax, 7, 7.3, 7, 6.8, COLORS['arrow'], lw=2)

    # embed_task 表
    draw_box(ax, 2.5, 5.8, 9, 1.0, 'embed_task 表（统一任务队列）', COLORS['mysql'], fontsize=12)
    draw_box(ax, 2.5, 4.4, 9, 1.4, '所有数据通过 submitUpsert() 写入\n所有删除通过 submitDelete() 写入\n状态: pending → processing → success / failed', COLORS['light_blue'], COLORS['text_dark'], fontsize=9.5, radius=0.15, alpha=0.8)

    draw_arrow(ax, 7, 5.8, 7, 5.4, COLORS['arrow'], lw=1.5)
    draw_arrow(ax, 7, 4.4, 7, 3.8, COLORS['arrow'], lw=2)

    # EmbedTaskRunner
    draw_box(ax, 3.5, 2.8, 7, 0.8, 'EmbedTaskRunner（统一调度，每 10 秒）', COLORS['processing'], fontsize=11)

    draw_arrow(ax, 7, 2.8, 7, 2.2, COLORS['arrow'], lw=2)

    # Python RAG 服务
    draw_box(ax, 2.0, 1.0, 5, 1.0, 'Python RAG 服务', COLORS['python'], fontsize=11)
    draw_box(ax, 8.0, 1.0, 5, 1.0, 'Milvus yunji_rag', COLORS['milvus'], fontsize=11)
    draw_label_arrow(ax, 7, 1.5, 8.0, 1.5, '', lw=2)

    # 底部标注
    ax.text(4.5, 0.5, '统一的 /api/v1/embed\n统一的 /api/v1/delete', fontsize=8, ha='center', color=COLORS['python'], style='italic')
    ax.text(10.5, 0.5, '统一向量存储\n统一 user_id 隔离', fontsize=8, ha='center', color=COLORS['milvus'], style='italic')

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(OUTPUT_DIR, "08-多源异构统一处理.png"), dpi=150, bbox_inches='tight', facecolor=COLORS['bg'])
    plt.close()
    print("[8/8] 08-多源异构统一处理.png")


# ============ 生成全部 ============
if __name__ == "__main__":
    print("开始生成 RAG 系统架构图...")
    draw_diagram_01()
    draw_diagram_02()
    draw_diagram_03()
    draw_diagram_04()
    draw_diagram_05()
    draw_diagram_06()
    draw_diagram_07()
    draw_diagram_08()
    print(f"\n全部 8 张图片已保存到: {OUTPUT_DIR}/")
