#!/usr/bin/env python3
"""
学术论文级黑白图表绘制 - 孕期宝参赛文档
纯黑白配色，布局清晰无重叠
"""

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS_DIR = os.path.join(BASE_DIR, "diagrams")
os.makedirs(DIAGRAMS_DIR, exist_ok=True)

FP = FontProperties(fname='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc')

def fp(size=9, bold=False):
    return FontProperties(fname=FP.get_file(), size=size, weight='bold' if bold else 'normal')

# 黑白学术配色
BLACK = '#000000'
DARK = '#222222'
GRAY = '#666666'
LGRAY = '#CCCCCC'
LLGRAY = '#F0F0F0'
WHITE = '#FFFFFF'

def box(ax, x, y, w, h, text, fc=WHITE, ec=BLACK, lw=1.0, fs=8, tcolor=DARK, bold=False, radius=0.04, ls='-'):
    r = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad={radius}",
                       facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=2)
    ax.add_patch(r)
    ax.text(x+w/2, y+h/2, text, fontproperties=fp(fs, bold), ha='center', va='center', color=tcolor, zorder=3)

def arrow(ax, x1, y1, x2, y2, color=BLACK, lw=1.0, style='->', ls='-'):
    ax.annotate('', xy=(x2,y2), xytext=(x1,y1),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, linestyle=ls), zorder=1)

def label(ax, x, y, text, fs=7, color=GRAY, ha='center', bold=False):
    ax.text(x, y, text, fontproperties=fp(fs, bold), ha=ha, va='center', color=color, zorder=4)

def setup_ax(ax, w, h):
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis('off')

def save_fig(fig, name):
    p = os.path.join(DIAGRAMS_DIR, name)
    fig.savefig(p, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"OK {p}")


# ============================================================
# 1. 系统六层架构图
# ============================================================
def draw_system_architecture():
    fig, ax = plt.subplots(figsize=(14, 12))
    setup_ax(ax, 14, 12)

    ax.text(7, 11.5, '图2-1 系统六层架构图', fontproperties=fp(14, True), ha='center', color=DARK)

    # 6层，从上到下
    layers_data = [
        (10.0, 1.2, '客户端层', ['浏览器 (Next.js 14 + React 18)', '移动端自适应']),
        (8.5, 1.2, '网关代理层', ['Nginx (:80)', 'SSE无缓冲 / WebSocket代理']),
        (7.0, 1.6, '前端BFF层', ['Next.js SSR/SSG (:3000)', 'API Routes (SSE流式代理)', 'undici headersTimeout=10min']),
        (5.0, 2.0, '后端服务层', ['Spring Boot 3.x (:9677)', '19 Controller / 30+ Service', '事件驱动 (Spring Event)', '5 Scheduler / Feature Flag']),
    ]

    for y, h, title, items in layers_data:
        box(ax, 1, y, 9, h, '', fc=LLGRAY, ec=BLACK, lw=1.2, radius=0.06)
        ax.text(1.5, y+h-0.25, title, fontproperties=fp(10, True), color=DARK)
        for i, item in enumerate(items):
            ax.text(2.0, y+h-0.6-i*0.3, f'- {item}', fontproperties=fp(8), color=GRAY)

    # 数据层 - 3个并排
    db_items = [('MySQL 8.0\n(39张表)', 1), ('Redis 7.x\n(容错降级)', 4), ('阿里云OSS\n(文件存储)', 7)]
    for text, x in db_items:
        box(ax, x, 2.8, 2.8, 0.9, text, fc=LLGRAY, ec=BLACK, lw=1.0, fs=8)
    ax.text(1, 3.9, '数据持久层', fontproperties=fp(10, True), color=DARK)

    # AI层 - 3个并排
    ai_items = [('RAG FastAPI\n(Python :8004)', 1), ('Milvus\n(1024维向量)', 4), ('Neo4j 5.x\n(知识图谱)', 7)]
    for text, x in ai_items:
        box(ax, x, 1.2, 2.8, 0.9, text, fc=LLGRAY, ec=BLACK, lw=1.0, fs=8)
    ax.text(1, 2.3, '智能检索层', fontproperties=fp(10, True), color=DARK)

    # 右侧AI模型
    box(ax, 10.5, 1.2, 3.2, 9.8, '', fc=WHITE, ec=BLACK, lw=1.2, ls='--', radius=0.06)
    ax.text(12.1, 10.7, 'AI模型服务', fontproperties=fp(10, True), color=DARK)
    models = ['Qwen-Plus (对话)', 'DALL-E (图生图)', 'text-embedding-v3', 'Whisper (语音)', 'Qwen-Omni (音视频)', 'DeepSeek (推理)']
    for i, m in enumerate(models):
        box(ax, 10.8, 9.0-i*1.3, 2.6, 0.9, m, fc=WHITE, ec=BLACK, lw=0.8, fs=7.5)

    # 层间箭头
    for y1, y2 in [(10.0, 9.7), (8.5, 8.6), (7.0, 7.0), (5.0, 3.9)]:
        arrow(ax, 5.5, y1, 5.5, y2, BLACK, 1.0)

    arrow(ax, 9.2, 6.0, 10.5, 6.0, BLACK, 0.8, ls='--')

    save_fig(fig, 'system_architecture.png')


# ============================================================
# 2. RAG + 知识图谱融合架构
# ============================================================
def draw_rag_kg_fusion():
    fig, ax = plt.subplots(figsize=(13, 10))
    setup_ax(ax, 13, 10)

    ax.text(6.5, 9.6, '图3-1 RAG+知识图谱融合架构(Late Fusion)', fontproperties=fp(13, True), ha='center', color=DARK)

    # 用户查询
    box(ax, 4.5, 8.5, 4, 0.7, '用户自然语言查询', fc=LLGRAY, ec=BLACK, fs=10, bold=True)

    # 查询预处理
    box(ax, 3.5, 7.2, 6, 0.7, '查询预处理 + 意图识别 + 查询重写', fc=LLGRAY, ec=BLACK, fs=9)

    # 双路检索
    box(ax, 0.5, 5.0, 3.5, 1.5, '', fc=WHITE, ec=BLACK, lw=1.2, radius=0.06)
    ax.text(2.25, 6.3, 'RAG检索引擎', fontproperties=fp(9, True), color=DARK)
    rag_items = ['Milvus向量相似度', '1024维embedding', 'user_id权限过滤', 'Top-K结果']
    for i, item in enumerate(rag_items):
        ax.text(1.0, 5.9-i*0.3, f'- {item}', fontproperties=fp(7), color=GRAY)

    box(ax, 4.75, 5.0, 3.5, 1.5, '', fc=WHITE, ec=BLACK, lw=1.2, radius=0.06)
    ax.text(6.5, 6.3, '知识图谱引擎', fontproperties=fp(9, True), color=DARK)
    kg_items = ['Neo4j Cypher查询', 'PageRank重要度', 'Louvain社区发现', '27种关系推理']
    for i, item in enumerate(kg_items):
        ax.text(5.2, 5.9-i*0.3, f'- {item}', fontproperties=fp(7), color=GRAY)

    # 权限过滤
    box(ax, 9, 5.0, 3.5, 1.5, '', fc=WHITE, ec=BLACK, lw=1.2, radius=0.06)
    ax.text(10.75, 6.3, '权限过滤层', fontproperties=fp(9, True), color=DARK)
    perm_items = ['CAN_VIEW/CAN_EDIT', 'BELONGS_TO_FAMILY', 'user_id隔离', '全局知识共享']
    for i, item in enumerate(perm_items):
        ax.text(9.5, 5.9-i*0.3, f'- {item}', fontproperties=fp(7), color=GRAY)

    # 重排
    box(ax, 3, 3.5, 7, 0.7, '相关性重排 (向量0.6+PR 0.2+社区0.1+路径0.1)', fc=LLGRAY, ec=BLACK, fs=9, bold=True)

    # 上下文融合
    box(ax, 3, 2.3, 7, 0.7, '上下文融合 (RAG文本块+KG实体关系+图片描述)', fc=LLGRAY, ec=BLACK, fs=9, bold=True)

    # LLM
    box(ax, 3.5, 1.0, 6, 0.7, '大语言模型生成 (Qwen-Plus / DeepSeek)', fc=LLGRAY, ec=BLACK, fs=10, bold=True)

    # 箭头
    arrow(ax, 6.5, 8.5, 6.5, 7.9, BLACK, 1.2)
    arrow(ax, 5.0, 7.2, 2.25, 6.5, BLACK, 1.0)
    arrow(ax, 6.5, 7.2, 6.5, 6.5, BLACK, 1.0)
    arrow(ax, 8.0, 7.2, 10.75, 6.5, BLACK, 1.0)

    arrow(ax, 2.25, 5.0, 5.5, 4.2, BLACK, 0.8)
    arrow(ax, 6.5, 5.0, 6.5, 4.2, BLACK, 0.8)
    arrow(ax, 10.75, 5.0, 8.0, 4.2, BLACK, 0.8)

    arrow(ax, 6.5, 3.5, 6.5, 3.0, BLACK, 1.0)
    arrow(ax, 6.5, 2.3, 6.5, 1.7, BLACK, 1.0)

    save_fig(fig, 'rag_kg_fusion.png')


# ============================================================
# 3. AI对话SSE时序图
# ============================================================
def draw_ai_chat_sequence():
    fig, ax = plt.subplots(figsize=(14, 9))
    setup_ax(ax, 14, 9)

    ax.text(7, 8.7, '图3-2 AI对话SSE流式传输时序图', fontproperties=fp(13, True), ha='center', color=DARK)

    names = ['用户', 'Nginx', 'Next.js\nBFF', 'Spring\nBoot', 'RAG\n服务', 'Milvus', 'LLM']
    px = [1.0, 3.0, 5.0, 7.0, 9.0, 11.0, 13.0]
    top = 7.8

    for x, n in zip(px, names):
        box(ax, x-0.7, top, 1.4, 0.6, n, fc=LLGRAY, ec=BLACK, fs=7, bold=True, radius=0.03)
        ax.plot([x, x], [top, 0.5], color=LGRAY, lw=0.6, ls=':', zorder=0)

    msgs = [
        (0, 1, 7.2, 'POST /api/ai/chat (SSE)'),
        (1, 2, 6.8, 'proxy_buffering off'),
        (2, 3, 6.4, 'undici重建FormData'),
        (3, 3, 6.0, '意图识别(5+8类)'),
        (3, 4, 5.5, 'RAG检索请求'),
        (4, 5, 5.1, '向量相似度搜索'),
        (5, 4, 4.7, 'Top-K结果'),
        (3, 3, 4.2, '组装Prompt(系统词+RAG+历史)'),
        (3, 6, 3.7, '流式请求(SSE)'),
    ]

    for fi, ti, y, text in msgs:
        ls = '-' if fi != ti else '--'
        arrow(ax, px[fi], y, px[ti], y, BLACK, 0.8, '->', ls)
        mx = (px[fi]+px[ti])/2
        ax.text(mx, y+0.15, text, fontproperties=fp(6), ha='center', color=DARK)

    # SSE loop
    ax.text(7, 2.5, 'SSE流式循环', fontproperties=fp(8, True), ha='center', color=DARK,
            bbox=dict(boxstyle='round,pad=0.1', facecolor=LLGRAY, edgecolor=BLACK, lw=0.8))
    loop = [(6, 3, 2.0, 'token'), (3, 2, 1.6, 'SSE: data'), (2, 1, 1.2, 'SSE: data'), (1, 0, 0.8, 'SSE: data')]
    for fi, ti, y, text in loop:
        arrow(ax, px[fi], y, px[ti], y, BLACK, 0.6, '->', '--')
        ax.text((px[fi]+px[ti])/2, y+0.12, text, fontproperties=fp(6), ha='center', color=GRAY)

    box(ax, 2, 0.2, 10, 0.4, '[DONE] 保存消息 -> 发布ConversationEndedEvent -> 异步摘要向量化',
        fc=LLGRAY, ec=BLACK, fs=6.5)

    save_fig(fig, 'ai_chat_sequence.png')


# ============================================================
# 4. 情绪-孕周联动 + 自适应调度
# ============================================================
def draw_emotion_scheduling():
    fig, ax = plt.subplots(figsize=(13, 9))
    setup_ax(ax, 13, 9)

    ax.text(6.5, 8.6, '图3-3 情绪-孕周智能联动与自适应调度算法', fontproperties=fp(13, True), ha='center', color=DARK)

    # 数据源
    for i, name in enumerate(['memo心情字段', 'daily_log mood', 'mood_record情绪值']):
        box(ax, 0.5+i*2.2, 7.2, 1.8, 0.8, name, fc=LLGRAY, ec=BLACK, fs=7.5)

    # 聚合
    box(ax, 2, 5.8, 4.5, 0.7, '按孕周聚合 -> 情绪值计算 -> 趋势判定', fc=LLGRAY, ec=BLACK, fs=9, bold=True)

    # 三级趋势
    for i, (text, x) in enumerate([('stable\n情绪稳定', 0.5), ('fluctuating\n情绪波动', 4.5), ('need_support\n需要支持', 8.5)]):
        box(ax, x, 4.2, 3.2, 0.9, text, fc=WHITE, ec=BLACK, lw=1.0 + i*0.5, fs=8, bold=True)

    # 自适应调度
    box(ax, 0.5, 1.5, 12, 2.0, '', fc=LLGRAY, ec=BLACK, lw=1.2, radius=0.06)
    ax.text(6.5, 3.2, '自适应调度算法 (5个定时任务协调)', fontproperties=fp(10, True), ha='center', color=DARK)
    scheds = [
        ('每日暖心语', '0 0 0 * * ?'),
        ('产检复查提醒', '0 0 9 * * ?'),
        ('配偶关怀推送', '0 0 20 ? * SUN'),
        ('主动破冰', '30%随机触发'),
        ('嵌入任务调度', '10s间隔'),
    ]
    for i, (name, cron) in enumerate(scheds):
        bx = 0.8 + i * 2.4
        box(ax, bx, 1.7, 2.1, 1.0, f'{name}\n{cron}', fc=WHITE, ec=BLACK, lw=0.8, fs=7)

    # 箭头
    for i in range(3):
        arrow(ax, 1.4+i*2.2, 7.2, 4.0, 6.5, BLACK, 0.8)
    arrow(ax, 3.0, 5.8, 2.1, 5.1, BLACK, 0.8)
    arrow(ax, 4.0, 5.8, 6.1, 5.1, BLACK, 0.8)
    arrow(ax, 5.5, 5.8, 10.1, 5.1, BLACK, 1.0)
    arrow(ax, 10.1, 4.2, 6.5, 3.5, BLACK, 0.8, ls='--')

    save_fig(fig, 'emotion_scheduling.png')


# ============================================================
# 5. E-R图
# ============================================================
def draw_er_diagram():
    fig, ax = plt.subplots(figsize=(14, 11))
    setup_ax(ax, 14, 11)

    ax.text(7, 10.6, '图3-4 数据库E-R图', fontproperties=fp(14, True), ha='center', color=DARK)

    entities = [
        (2.5, 9.0, 'USER', ['user_id PK', 'username', 'user_type', 'last_menstrual_date']),
        (7, 9.0, 'MEMO', ['memo_id PK', 'user_id FK', 'type', 'category/mood']),
        (11.5, 9.0, 'CONVERSATION', ['conversation_id PK', 'user_id FK', 'title']),
        (2.5, 6.2, 'FAMILY', ['family_id PK', 'invite_code']),
        (7, 6.2, 'CHECK_REPORT', ['report_id PK', 'file_url', 'next_check_date']),
        (11.5, 6.2, 'MESSAGE', ['message_id PK', 'conversation_id FK', 'content']),
        (2.5, 3.6, 'FAMILY_TASK', ['id PK', 'family_id FK', 'task_type']),
        (7, 3.6, 'USER_DAILY_LOG', ['log_id PK', 'mood', 'weight_kg']),
        (11.5, 3.6, 'EMBED_TASK', ['id PK', 'source', 'status']),
        (4.75, 1.5, 'PROMPT_TEMPLATE', ['id PK', 'key', 'system_prompt']),
        (9.25, 1.5, 'MOOD_RECORD', ['id PK', 'user_id FK', 'mood_value']),
    ]

    for x, y, title, fields in entities:
        h = 0.4 + len(fields)*0.25
        box(ax, x-1.5, y-h/2, 3, h, '', fc=WHITE, ec=BLACK, lw=1.2, radius=0.04)
        ax.text(x, y+h/2-0.18, title, fontproperties=fp(7.5, True), ha='center', color=DARK)
        for i, f in enumerate(fields):
            ax.text(x, y+h/2-0.45-i*0.25, f, fontproperties=fp(6.5), ha='center', color=GRAY)

    # 关系线
    relations = [
        (2.5, 8.0, 7, 8.0, '1:N'),
        (7, 8.0, 11.5, 8.0, ''),
        (2.5, 5.5, 2.5, 7.0, ''),
        (7, 5.5, 7, 7.0, ''),
        (11.5, 5.5, 11.5, 7.0, '1:N'),
        (2.5, 3.0, 2.5, 4.5, ''),
        (7, 3.0, 7, 4.5, ''),
        (11.5, 3.0, 11.5, 4.5, ''),
    ]
    for x1, y1, x2, y2, lbl in relations:
        ax.plot([x1, x2], [y1, y2], color=BLACK, lw=0.8, zorder=0)
        if lbl:
            ax.text((x1+x2)/2, (y1+y2)/2+0.15, lbl, fontproperties=fp(7), ha='center', color=GRAY)

    save_fig(fig, 'er_diagram.png')


# ============================================================
# 6. 事件驱动架构
# ============================================================
def draw_event_driven():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图3-5 事件驱动架构图', fontproperties=fp(13, True), ha='center', color=DARK)

    # 事件
    events = [
        (1.5, 6.0, 'MemoCreatedEvent\n记录创建'),
        (5.5, 6.0, 'ConversationEndedEvent\n对话结束'),
        (9.5, 6.0, 'MoodLoggedEvent\n心情记录'),
    ]
    for x, y, text in events:
        box(ax, x, y, 2.8, 0.9, text, fc=LLGRAY, ec=BLACK, fs=8, bold=True)

    # MemoEventListener
    box(ax, 0.3, 3.5, 3.8, 2.0, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(2.2, 5.3, 'MemoEventListener', fontproperties=fp(8, True), color=DARK)
    for i, t in enumerate(['AI丰富化(标题+分类)', 'EmbedTask创建', '成就检查']):
        ax.text(0.6, 4.9-i*0.4, f'- {t}', fontproperties=fp(7), color=GRAY)

    # ConversationEventListener
    box(ax, 4.5, 3.5, 3.8, 2.0, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(6.4, 5.3, 'ConversationEventListener', fontproperties=fp(8, True), color=DARK)
    for i, t in enumerate(['对话摘要生成', '摘要向量化', '消息EmbedTask']):
        ax.text(4.8, 4.9-i*0.4, f'- {t}', fontproperties=fp(7), color=GRAY)

    # MoodEventListener
    box(ax, 8.7, 3.5, 3.8, 2.0, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(10.6, 5.3, 'MoodEventListener', fontproperties=fp(8, True), color=DARK)
    for i, t in enumerate(['情绪趋势分析', '异常->配偶关怀']):
        ax.text(9.0, 4.9-i*0.4, f'- {t}', fontproperties=fp(7), color=GRAY)

    # 异步标签
    box(ax, 4, 1.5, 5, 0.6, '异步解耦 - 主流程不阻塞', fc=LLGRAY, ec=BLACK, fs=9)

    # 箭头
    arrow(ax, 2.9, 6.0, 2.2, 5.5, BLACK, 1.0)
    arrow(ax, 6.9, 6.0, 6.4, 5.5, BLACK, 1.0)
    arrow(ax, 10.9, 6.0, 10.6, 5.5, BLACK, 1.0)

    for x in [2.2, 6.4, 10.6]:
        arrow(ax, x, 3.5, 6.5, 2.1, BLACK, 0.6, ls='--')

    save_fig(fig, 'event_driven.png')


# ============================================================
# 7. 知识图谱数据模型
# ============================================================
def draw_knowledge_graph_model():
    fig, ax = plt.subplots(figsize=(14, 10))
    setup_ax(ax, 14, 10)

    ax.text(7, 9.6, '图3-6 知识图谱数据模型(4节点27关系)', fontproperties=fp(13, True), ha='center', color=DARK)

    # 4个节点类型
    nodes = [
        (2, 7.5, 'UserNode', ['userId', 'username', 'userType', 'pregnancyWeek', 'dueDate']),
        (5.5, 7.5, 'MemoNode', ['memoId', 'memoType', 'title', 'mood', 'category']),
        (9, 7.5, 'ConceptNode', ['conceptCode', 'conceptType', 'recommendLevel', 'riskLevel']),
        (12.5, 7.5, 'FamilyNode', ['familyId', 'familyName', 'memberCount', 'inviteCode']),
    ]
    for x, y, title, fields in nodes:
        h = 0.4 + len(fields)*0.25
        box(ax, x-1.5, y-h/2, 3, h, '', fc=LLGRAY, ec=BLACK, lw=1.2, radius=0.04)
        ax.text(x, y+h/2-0.15, title, fontproperties=fp(8, True), ha='center', color=DARK)
        for i, f in enumerate(fields):
            ax.text(x, y+h/2-0.4-i*0.22, f, fontproperties=fp(6.5), ha='center', color=GRAY)

    # 8个关系域
    domains = [
        (1.5, 4.8, '用户-用户', ['SPOUSE_OF', 'FAMILY_MEMBER_OF', 'FOLLOWS', 'FRIEND_OF']),
        (5, 4.8, '用户-记录', ['CREATED', 'OWNS', 'CAN_VIEW', 'CAN_EDIT']),
        (8.5, 4.8, '用户-家庭', ['BELONGS_TO_FAMILY', 'CREATED_FAMILY']),
        (12, 4.8, '记录-概念', ['MENTIONS', 'HAS_SYMPTOM', 'CONSUMED', 'PERFORMED']),
    ]
    for x, y, title, rels in domains:
        h = 0.3 + len(rels)*0.22
        box(ax, x-1.5, y-h/2, 3, h, '', fc=WHITE, ec=BLACK, lw=0.8, radius=0.04)
        ax.text(x, y+h/2-0.12, title, fontproperties=fp(7, True), ha='center', color=DARK)
        for i, r in enumerate(rels):
            ax.text(x, y+h/2-0.35-i*0.22, r, fontproperties=fp(6), ha='center', color=GRAY)

    # 概念-概念 (最大域)
    box(ax, 1, 2.0, 12, 1.8, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(7, 3.6, '概念-概念关系域(10种) + 时序(2种) + 家庭-记录(1种) + AI推理(2种)', fontproperties=fp(8, True), ha='center', color=DARK)
    concept_rels = ['IS_A', 'PART_OF', 'CAUSES', 'TREATS', 'PREVENTS', 'SIMILAR_TO', 'RELATED_TO', 'CONTRAINDICATED_WITH', 'RECOMMENDED_WITH', 'REQUIRES']
    for i, r in enumerate(concept_rels):
        col = i % 5
        row = i // 5
        ax.text(2.0 + col*2.4, 3.0 - row*0.35, r, fontproperties=fp(6.5), ha='center', color=GRAY)

    extra_rels = ['PRECEDES', 'FOLLOWS_TIME', 'SHARED_WITH_FAMILY', 'INFERRED', 'SEMANTICALLY_SIMILAR']
    for i, r in enumerate(extra_rels):
        ax.text(2.0 + i*2.4, 2.2, r, fontproperties=fp(6.5), ha='center', color=GRAY)

    # 箭头从节点到关系域
    for x in [2, 5.5, 9, 12.5]:
        arrow(ax, x, 6.5, x, 5.8, BLACK, 0.6)

    save_fig(fig, 'knowledge_graph_model.png')


# ============================================================
# 8. 缓存容错
# ============================================================
def draw_cache_fault_tolerance():
    fig, ax = plt.subplots(figsize=(12, 8))
    setup_ax(ax, 12, 8)

    ax.text(6, 7.6, '图3-7 缓存容错与双层提示词管理', fontproperties=fp(13, True), ha='center', color=DARK)

    # Redis路径
    box(ax, 4.5, 6.3, 3, 0.6, '业务请求', fc=LLGRAY, ec=BLACK, fs=9, bold=True)
    box(ax, 4.5, 5.2, 1.3, 0.5, 'Redis可用?', fc=WHITE, ec=BLACK, fs=7, bold=True)
    box(ax, 1.5, 4.2, 2.5, 0.5, '缓存命中 -> 返回', fc=WHITE, ec=BLACK, fs=7)
    box(ax, 5, 4.2, 2.5, 0.5, '未命中 -> 查MySQL', fc=WHITE, ec=BLACK, fs=7)
    box(ax, 1.5, 3.2, 2.5, 0.5, '写入Redis缓存', fc=WHITE, ec=BLACK, fs=7)
    box(ax, 8, 5.2, 3.5, 0.5, 'CacheErrorHandler', fc=LLGRAY, ec=BLACK, fs=7, bold=True)
    box(ax, 8, 4.2, 3.5, 0.5, '降级到MySQL查询', fc=WHITE, ec=BLACK, fs=7)

    # 提示词路径
    box(ax, 1, 1.8, 4.5, 1.5, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(3.25, 3.1, '双层提示词管理', fontproperties=fp(9, True), color=DARK)
    ax.text(1.5, 2.7, '1. 数据库优先查询prompt_template表', fontproperties=fp(7), color=GRAY)
    ax.text(1.5, 2.3, '2. 数据库失败 -> JSON文件兜底', fontproperties=fp(7), color=GRAY)
    ax.text(1.5, 1.9, '3. 支持运行时热更新', fontproperties=fp(7), color=GRAY)

    # 箭头
    arrow(ax, 6, 6.3, 5.5, 5.7, BLACK, 0.8)
    arrow(ax, 5.2, 5.2, 2.75, 4.7, BLACK, 0.6)
    arrow(ax, 5.8, 5.2, 6.25, 4.7, BLACK, 0.6)
    arrow(ax, 2.75, 4.2, 2.75, 3.7, BLACK, 0.6)
    arrow(ax, 6.25, 4.2, 2.75, 3.7, BLACK, 0.6, ls='--')
    arrow(ax, 7.5, 5.2, 8, 5.45, BLACK, 0.6)
    arrow(ax, 9.75, 5.2, 9.75, 4.7, BLACK, 0.6)

    save_fig(fig, 'cache_fault_tolerance.png')


# ============================================================
# 9. 部署架构
# ============================================================
def draw_deployment():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图2-2 部署架构图', fontproperties=fp(13, True), ha='center', color=DARK)

    # Docker Compose
    box(ax, 0.5, 0.5, 12, 7, '', fc=WHITE, ec=BLACK, lw=1.5, ls='--', radius=0.06)
    ax.text(1, 7.2, 'Docker Compose', fontproperties=fp(10, True), color=DARK)

    # Nginx
    box(ax, 4.5, 5.8, 4, 0.8, 'Nginx (:80)', fc=LLGRAY, ec=BLACK, fs=9, bold=True)

    # 内部服务
    services = [
        (1, 3.5, 'Next.js前端\n(:3000)'),
        (5, 3.5, 'Spring Boot后端\n(:9677)'),
        (9, 3.5, 'Flask管理后台\n(:5000)'),
    ]
    for x, y, text in services:
        box(ax, x, y, 3, 0.9, text, fc=LLGRAY, ec=BLACK, fs=8)

    # 外部依赖
    deps = [
        (0.5, 1.2, 'MySQL 8.0\n(:3306)'),
        (3.2, 1.2, 'Redis 7.x\n(:6379)'),
        (5.9, 1.2, 'Milvus\n(:19530)'),
        (8.6, 1.2, 'Neo4j 5.x\n(:7687)'),
        (11, 1.2, '阿里云OSS'),
    ]
    for x, y, text in deps:
        box(ax, x, y, 2.2, 0.8, text, fc=WHITE, ec=BLACK, lw=0.8, fs=7)

    # 箭头
    arrow(ax, 6.5, 5.8, 2.5, 4.4, BLACK, 0.8)
    arrow(ax, 6.5, 5.8, 6.5, 4.4, BLACK, 0.8)
    arrow(ax, 6.5, 5.8, 10.5, 4.4, BLACK, 0.8)

    for x in [1.6, 4.3, 7, 9.7]:
        arrow(ax, 6.5, 3.5, x, 2.0, BLACK, 0.5, ls='--')

    save_fig(fig, 'deployment.png')


# ============================================================
# 10. 多模态记录创建时序图
# ============================================================
def draw_memo_create_sequence():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图3-8 多模态记录创建时序图', fontproperties=fp(13, True), ha='center', color=DARK)

    names = ['用户', '前端', 'Controller', 'Service', 'Event', 'AI/Embed']
    px = [1.0, 3.0, 5.5, 8.0, 10.0, 12.0]
    top = 6.8

    for x, n in zip(px, names):
        box(ax, x-0.7, top, 1.4, 0.5, n, fc=LLGRAY, ec=BLACK, fs=7, bold=True, radius=0.03)
        ax.plot([x, x], [top, 0.5], color=LGRAY, lw=0.6, ls=':', zorder=0)

    steps = [
        (0, 1, 6.2, '选择类型(文字/语音/照片/文件)'),
        (1, 2, 5.8, 'POST /api/memo/addText'),
        (2, 3, 5.4, '创建memo+子表记录'),
        (3, 3, 5.0, '写入MySQL'),
        (3, 4, 4.5, '发布MemoCreatedEvent'),
        (4, 5, 4.0, '异步: AI标题+分类'),
        (4, 5, 3.5, '异步: EmbedTask提交'),
        (4, 5, 3.0, '异步: 成就检查'),
        (4, 5, 2.5, '异步: KG节点创建(可选)'),
        (3, 1, 2.0, '返回创建结果'),
        (1, 0, 1.6, '显示记录+AI标签'),
    ]

    for fi, ti, y, text in steps:
        ls = '-' if fi <= ti else '--'
        arrow(ax, px[fi], y, px[ti], y, BLACK, 0.7, '->', ls)
        mx = (px[fi]+px[ti])/2
        ax.text(mx, y+0.13, text, fontproperties=fp(6), ha='center', color=DARK)

    save_fig(fig, 'memo_create_sequence.png')


# ============================================================
# 11. 数据集与微调
# ============================================================
def draw_dataset_finetune():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图3-9 孕期数据集与提示词工程', fontproperties=fp(13, True), ha='center', color=DARK)

    # 数据集
    box(ax, 0.5, 5.2, 5.5, 2.0, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(3.25, 6.9, '自收集孕期数据集', fontproperties=fp(9, True), color=DARK)
    datasets = ['knowledge_base (user_id=-1)', '医疗PDF + 产检报告', '用户对话记录 (249条)', '用户记录内容 (45条)', '情绪标注 (27条+43条)', '科普文章 (23篇)']
    for i, d in enumerate(datasets):
        ax.text(1.0, 6.5-i*0.25, f'- {d}', fontproperties=fp(6.5), color=GRAY)

    # 处理流程
    box(ax, 7, 5.8, 5.5, 0.6, '7步文本清洗 (Unicode+URL+HTML+...)', fc=LLGRAY, ec=BLACK, fs=7.5)
    box(ax, 7, 4.9, 5.5, 0.6, '智能分块 (滑动窗口+语义边界)', fc=LLGRAY, ec=BLACK, fs=7.5)
    box(ax, 7, 4.0, 5.5, 0.6, 'text-embedding-v3 (1024维)', fc=LLGRAY, ec=BLACK, fs=7.5)
    box(ax, 7, 3.1, 5.5, 0.6, 'Milvus IVF_FLAT索引存储', fc=LLGRAY, ec=BLACK, fs=7.5)

    # 提示词
    box(ax, 0.5, 1.5, 12, 2.5, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(6.5, 3.7, '提示词工程 (40+模板, 等效微调)', fontproperties=fp(9, True), ha='center', color=DARK)
    prompts = [
        ('ai_chat_system', 'RAG对话'),
        ('scenario_report', '情景报告'),
        ('daily_warm_message', '每日暖心语'),
        ('memo_title_generate', '记录丰富化'),
        ('health_analysis', '健康分析'),
        ('intent_classifier', '意图识别'),
    ]
    for i, (key, desc) in enumerate(prompts):
        col = i % 3
        row = i // 3
        bx = 1.0 + col * 4.0
        by = 2.5 - row * 0.7
        box(ax, bx, by, 3.5, 0.5, f'{key} ({desc})', fc=LLGRAY, ec=BLACK, fs=6.5)

    # 箭头
    arrow(ax, 5.5, 6.0, 7, 6.1, BLACK, 0.8)
    arrow(ax, 9.75, 5.8, 9.75, 5.4, BLACK, 0.6)
    arrow(ax, 9.75, 4.9, 9.75, 4.6, BLACK, 0.6)
    arrow(ax, 9.75, 4.0, 9.75, 3.7, BLACK, 0.6)

    save_fig(fig, 'dataset_finetune.png')


# ============================================================
# 12. 多模态意图识别
# ============================================================
def draw_intent_recognition():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图3-10 多模态意图识别架构', fontproperties=fp(13, True), ha='center', color=DARK)

    # 用户输入
    box(ax, 4.5, 6.3, 4, 0.6, '用户输入 (文字/图片/文件)', fc=LLGRAY, ec=BLACK, fs=9, bold=True)

    # 双路径
    box(ax, 1, 4.8, 4, 0.8, '关键词快速路径\n(sub-100ms)', fc=WHITE, ec=BLACK, fs=8)
    box(ax, 5.5, 4.8, 4, 0.8, 'LLM分类路径\n(qwen-turbo)', fc=WHITE, ec=BLACK, fs=8)

    # 5种意图
    intents = [
        (0.5, 3.0, 'TEXT_CHAT\n(对话)', 'RAG+KG'),
        (3.2, 3.0, 'TEXT_TO_IMAGE\n(文生图)', 'DALL-E'),
        (5.9, 3.0, 'IMAGE_TO_IMAGE\n(图生图)', 'Image API'),
        (8.6, 3.0, 'IMAGE_UNDERSTANDING\n(图像理解)', 'qwen-vl'),
        (11, 3.0, 'REMINDER\n(提醒)', '提醒系统'),
    ]
    for x, y, name, target in intents:
        box(ax, x, y, 2.2, 1.0, name, fc=LLGRAY, ec=BLACK, fs=7, bold=True)
        box(ax, x, 1.5, 2.2, 0.5, f'-> {target}', fc=WHITE, ec=BLACK, fs=6.5)
        arrow(ax, x+1.1, 3.0, x+1.1, 2.0, BLACK, 0.6)

    # 箭头
    arrow(ax, 5.5, 6.3, 3, 5.6, BLACK, 0.8)
    arrow(ax, 6.5, 6.3, 7.5, 5.6, BLACK, 0.8)
    arrow(ax, 3, 4.8, 3.5, 4.0, BLACK, 0.6)
    arrow(ax, 7.5, 4.8, 7, 4.0, BLACK, 0.6)

    save_fig(fig, 'intent_recognition.png')


# ============================================================
# 13. 功能模块层次结构
# ============================================================
def draw_module_structure():
    fig, ax = plt.subplots(figsize=(14, 10))
    setup_ax(ax, 14, 10)

    ax.text(7, 9.6, '图1-1 功能模块层次结构图', fontproperties=fp(13, True), ha='center', color=DARK)

    # 根节点
    box(ax, 5, 8.6, 4, 0.7, 'YunQiBao', fc=LLGRAY, ec=BLACK, fs=11, bold=True)

    # 4大核心
    cores = [
        (0.5, 6.8, 'AI智能模块', ['RAG对话', '意图识别', 'PDF解析', '图像理解', '健康分析', '记录丰富化']),
        (4, 6.8, '多模态记录', ['文字记录', '语音记录', '照片记录', '文件记录', 'AI标签']),
        (7.5, 6.8, '家庭协同', ['家庭管理', '爸爸成长营', '情景演绎', '配偶关怀']),
        (11, 6.8, '健康追踪', ['体重管理', 'B超对照', '情绪追踪', '宫缩记录']),
    ]
    for x, y, title, subs in cores:
        box(ax, x, y, 2.8, 0.7, title, fc=LLGRAY, ec=BLACK, fs=8, bold=True)
        for i, s in enumerate(subs):
            ax.text(x+0.3, y-0.3-i*0.22, f'- {s}', fontproperties=fp(6.5), color=GRAY)

    # 扩展功能
    box(ax, 0.5, 3.0, 13, 2.5, '', fc=WHITE, ec=BLACK, lw=1.0, radius=0.06)
    ax.text(7, 5.2, '扩展功能', fontproperties=fp(9, True), ha='center', color=DARK)
    exts = [
        ('AI图生图+社区', 1.0), ('PDF双路径引擎', 4.5), ('实时音视频通话', 8.0), ('放松音乐', 11.0),
    ]
    for name, x in exts:
        box(ax, x, 3.5, 2.5, 0.6, name, fc=LLGRAY, ec=BLACK, fs=7)
    exts2 = [
        ('目标与成就', 1.0), ('科普文章', 4.5), ('站内通知', 8.0), ('纪念册导出', 11.0),
    ]
    for name, x in exts2:
        box(ax, x, 4.3, 2.5, 0.6, name, fc=LLGRAY, ec=BLACK, fs=7)

    # 箭头
    for x in [1.9, 5.4, 8.9, 12.4]:
        arrow(ax, 7, 8.6, x, 7.5, BLACK, 0.6)

    save_fig(fig, 'module_structure.png')


# ============================================================
# 14. PDF双路径解析时序图
# ============================================================
def draw_pdf_parsing_sequence():
    fig, ax = plt.subplots(figsize=(13, 8))
    setup_ax(ax, 13, 8)

    ax.text(6.5, 7.6, '图3-11 PDF双路径解析时序图', fontproperties=fp(13, True), ha='center', color=DARK)

    names = ['用户', 'Controller', 'PDFBox', 'PyPDF', '图像AI', 'RAG']
    px = [1.0, 3.2, 5.4, 7.6, 9.8, 12.0]
    top = 6.8

    for x, n in zip(px, names):
        box(ax, x-0.7, top, 1.4, 0.5, n, fc=LLGRAY, ec=BLACK, fs=7, bold=True, radius=0.03)
        ax.plot([x, x], [top, 0.5], color=LGRAY, lw=0.6, ls=':', zorder=0)

    steps = [
        (0, 1, 6.2, '上传PDF'),
        (1, 2, 5.7, 'PDFBox 3.0.2解析'),
        (2, 2, 5.2, '文本量检测'),
        (2, 2, 4.6, '文本>=50字: 正常提取'),
        (2, 4, 4.0, '文本<50字: 提取内嵌图片'),
        (4, 4, 3.4, '图像理解AI识别'),
        (4, 1, 2.8, '返回识别内容'),
        (1, 3, 2.3, 'PyPDFLoader分块(知识库)'),
        (3, 5, 1.8, '向量化嵌入Milvus'),
        (1, 1, 1.2, '提取关键指标+复查日期'),
    ]

    for fi, ti, y, text in steps:
        ls = '-' if fi <= ti else '--'
        arrow(ax, px[fi], y, px[ti], y, BLACK, 0.7, '->', ls)
        mx = (px[fi]+px[ti])/2
        ax.text(mx, y+0.13, text, fontproperties=fp(6), ha='center', color=DARK)

    save_fig(fig, 'pdf_parsing_sequence.png')


# ============================================================
# Main
# ============================================================
if __name__ == '__main__':
    print('开始绘制黑白学术图表...')
    draw_system_architecture()
    draw_rag_kg_fusion()
    draw_ai_chat_sequence()
    draw_emotion_scheduling()
    draw_er_diagram()
    draw_event_driven()
    draw_knowledge_graph_model()
    draw_cache_fault_tolerance()
    draw_deployment()
    draw_memo_create_sequence()
    draw_dataset_finetune()
    draw_intent_recognition()
    draw_module_structure()
    draw_pdf_parsing_sequence()
    print(f'全部14张图表已保存到: {DIAGRAMS_DIR}')
