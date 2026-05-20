#!/usr/bin/env python3
"""
软著文档生成脚本 - 孕期宝——多模态情感记忆智能胎语时光系统
结构：
  封面
  前30页：前端页面代码(带行号) + 对应页面截图占位 交替排列
  后30页：后端核心源代码(带行号)
"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import os

BASE_DIR = "/root/apps/yunqibao"
OUTPUT_PATH = os.path.join(BASE_DIR, "docs/软著/孕期宝_软著文档.docx")

# ========== 工具函数 ==========

def set_cell_shading(cell, color):
    shading = cell._element.get_or_add_tcPr()
    shading_elem = shading.makeelement(qn('w:shd'), {
        qn('w:fill'): color,
        qn('w:val'): 'clear'
    })
    shading.append(shading_elem)

def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0, 0, 0)
    return h

def add_code_block(doc, file_path, display_name, max_lines=150):
    """添加代码块，每行带行号"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except Exception as e:
        p = doc.add_paragraph(f"// 无法读取文件: {display_name} ({e})")
        return 0

    total = len(lines)
    if total > max_lines:
        show_lines = lines[:max_lines]
    else:
        show_lines = lines

    # 给每行加行号
    numbered_lines = []
    line_num_width = len(str(total))
    for i, line in enumerate(show_lines, 1):
        # 去掉行尾换行，加行号前缀，再加回换行
        stripped = line.rstrip('\n')
        numbered_lines.append(f"{i:>{line_num_width}}  {stripped}\n")

    if total > max_lines:
        numbered_lines.append(f"{'':>{line_num_width}}  ... (共{total}行，此处展示前{max_lines}行)\n")

    # 文件标题
    title_p = doc.add_paragraph()
    title_run = title_p.add_run(display_name)
    title_run.bold = True
    title_run.font.size = Pt(9)
    title_run.font.color.rgb = RGBColor(0, 51, 102)
    title_p.paragraph_format.space_before = Pt(6)
    title_p.paragraph_format.space_after = Pt(2)

    # 代码内容
    code_text = "".join(numbered_lines)
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F5F5F5")
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(code_text)
    run.font.size = Pt(6.5)
    run.font.name = "Courier New"
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Courier New')

    for row in table.rows:
        for c in row.cells:
            c.width = Cm(16)

    doc.add_paragraph()
    return min(total, max_lines)

def add_screenshot_placeholder(doc, page_name, screenshot_desc, url_path="", source_file="", line_range=""):
    """添加截图占位区域"""
    p = doc.add_paragraph()
    run = p.add_run(f"【{page_name} - 页面截图】")
    run.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0, 51, 102)

    desc_p = doc.add_paragraph()
    desc_run = desc_p.add_run(screenshot_desc)
    desc_run.font.size = Pt(9)

    # 源文件路径和行号范围
    if source_file:
        src_p = doc.add_paragraph()
        src_run = src_p.add_run(f"源文件: {source_file}")
        src_run.font.size = Pt(8)
        src_run.font.color.rgb = RGBColor(0, 100, 0)
        src_run.bold = True
        if line_range:
            src_run2 = src_p.add_run(f"  (第{line_range}行)")
            src_run2.font.size = Pt(8)
            src_run2.font.color.rgb = RGBColor(0, 100, 0)

    if url_path:
        url_p = doc.add_paragraph()
        url_run = url_p.add_run(f"访问路径: {url_path}")
        url_run.font.size = Pt(8)
        url_run.font.color.rgb = RGBColor(128, 128, 128)
        url_run.italic = True

    # 截图占位框
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, "E8E8E8")
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"\n\n请在此处插入【{page_name}】页面截图\n\n")
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(128, 128, 128)
    run.italic = True

    for row in table.rows:
        for c in row.cells:
            c.width = Cm(10)
            c.height = Cm(14)

    doc.add_paragraph()

def add_page_break(doc):
    doc.add_page_break()


# ========== 前端页面：代码+截图 配对 ==========

FRONTEND_PAGES = [
    (
        "app/(app)/page.tsx",
        "app/(app)/page.tsx — 首页（孕期仪表盘）",
        "首页-孕期仪表盘",
        "展示孕周进度圆环、宝宝大小可视化、每日贴士卡片、情绪记录入口、宫缩计时器、胎动计数器等核心功能模块",
        "http://localhost:3000/",
        266
    ),
    (
        "app/(app)/chat/page.tsx",
        "app/(app)/chat/page.tsx — AI智能对话页（胎语时光）",
        "AI智能对话",
        "展示AI对话界面，包含消息气泡、流式回复、意图识别、知识引用等交互元素",
        "http://localhost:3000/chat",
        150
    ),
    (
        "app/(app)/records/page.tsx",
        "app/(app)/records/page.tsx — 记录列表页",
        "记录列表",
        "展示记录时间线列表，包含封面图、标题、日期、点赞数等信息",
        "http://localhost:3000/records",
        150
    ),
    (
        "app/(app)/records/new/page.tsx",
        "app/(app)/records/new/page.tsx — 新建记录页",
        "新建记录",
        "展示记录创建表单，包含标题输入、照片上传、语音录制、AI润色等功能",
        "http://localhost:3000/records/new",
        150
    ),
    (
        "app/(app)/records/[id]/page.tsx",
        "app/(app)/records/[id]/page.tsx — 记录详情页",
        "记录详情",
        "展示记录详情，包含照片轮播、AI润色内容、评论列表、点赞按钮等",
        "http://localhost:3000/records/[id]",
        150
    ),
    (
        "app/(app)/community/page.tsx",
        "app/(app)/community/page.tsx — 社区推荐页",
        "社区推荐",
        "展示社区帖子瀑布流，包含帖子封面、作者信息、点赞数、评论数等",
        "http://localhost:3000/community",
        143
    ),
    (
        "app/(app)/community/[postId]/page.tsx",
        "app/(app)/community/[postId]/page.tsx — 帖子详情页",
        "帖子详情",
        "展示帖子详情内容，包含美文、图片、评论互动",
        "http://localhost:3000/community/[postId]",
        150
    ),
    (
        "app/(app)/health/page.tsx",
        "app/(app)/health/page.tsx — 健康管理首页",
        "健康管理首页",
        "展示健康功能入口卡片：体重管理、B超报告、宫缩计时、胎动计数",
        "http://localhost:3000/health",
        8
    ),
    (
        "app/(app)/health/weight/page.tsx",
        "app/(app)/health/weight/page.tsx — 体重管理页",
        "体重管理",
        "展示体重记录表单与趋势图表，包含标准参考线",
        "http://localhost:3000/health/weight",
        214
    ),
    (
        "app/(app)/health/fetal/page.tsx",
        "app/(app)/health/fetal/page.tsx — B超报告页",
        "B超报告",
        "展示B超报告上传与解析结果，包含关键指标展示",
        "http://localhost:3000/health/fetal",
        150
    ),
    (
        "app/(app)/family/page.tsx",
        "app/(app)/family/page.tsx — 家庭互动页",
        "家庭互动",
        "展示家庭信息、配偶情绪卡片、家庭任务列表等",
        "http://localhost:3000/family",
        150
    ),
    (
        "app/(app)/scenario/page.tsx",
        "app/(app)/scenario/page.tsx — 孕期场景模式页",
        "孕期场景模式",
        "展示场景选择卡片与场景报告入口",
        "http://localhost:3000/scenario",
        151
    ),
    (
        "app/(app)/relax/page.tsx",
        "app/(app)/relax/page.tsx — 冥想放松页",
        "冥想放松",
        "展示冥想音乐列表与播放控件",
        "http://localhost:3000/relax",
        150
    ),
    (
        "app/(app)/profile/page.tsx",
        "app/(app)/profile/page.tsx — 个人中心页",
        "个人中心",
        "展示用户信息、我的帖子、功能入口列表",
        "http://localhost:3000/profile",
        150
    ),
    (
        "app/(app)/profile/settings/page.tsx",
        "app/(app)/profile/settings/page.tsx — 设置页",
        "设置",
        "展示设置选项列表：修改密码、绑定邮箱、隐私设置、帮助等",
        "http://localhost:3000/profile/settings",
        150
    ),
    (
        "app/(app)/notifications/page.tsx",
        "app/(app)/notifications/page.tsx — 通知消息页",
        "通知消息",
        "展示消息通知列表",
        "http://localhost:3000/notifications",
        124
    ),
    (
        "app/(app)/tasks/page.tsx",
        "app/(app)/tasks/page.tsx — 家庭任务页",
        "家庭任务",
        "展示家庭任务列表与任务完成状态",
        "http://localhost:3000/tasks",
        150
    ),
    (
        "app/(app)/articles/page.tsx",
        "app/(app)/articles/page.tsx — 孕期知识文章页",
        "孕期知识文章",
        "展示文章列表与分类",
        "http://localhost:3000/articles",
        78
    ),
    (
        "app/(auth)/login/page.tsx",
        "app/(auth)/login/page.tsx — 登录页",
        "登录",
        "展示登录表单，含手机号/密码输入、验证码、注册链接",
        "http://localhost:3000/login",
        120
    ),
]

FRONTEND_COMPONENTS = [
    ("components/home/pregnancy-card.tsx", "components/home/pregnancy-card.tsx — 孕期卡片组件", 114),
    ("components/home/mood-chart.tsx", "components/home/mood-chart.tsx — 情绪图表组件", 91),
    ("components/home/hero-banner.tsx", "components/home/hero-banner.tsx — 首页横幅组件", 40),
    ("components/home/quick-actions.tsx", "components/home/quick-actions.tsx — 快捷操作组件", 89),
    ("components/home/voice-record-bubble.tsx", "components/home/voice-record-bubble.tsx — 语音录制组件", 33),
    ("components/bottom-nav.tsx", "components/bottom-nav.tsx — 底部导航栏组件", 114),
    ("components/photo-carousel.tsx", "components/photo-carousel.tsx — 照片轮播组件", 184),
    ("lib/use-back.ts", "lib/use-back.ts — 智能返回导航Hook", 17),
]

BACKEND_FILES = [
    ("controller/AiController.java", "com.anmory.yunji.controller.AiController — AI智能对话控制器", 200),
    ("graph/service/KnowledgeGraphServiceImpl.java", "com.anmory.yunji.graph.service.KnowledgeGraphServiceImpl — 知识图谱服务实现", 150),
    ("graph/config/GraphTemplate.java", "com.anmory.yunji.graph.config.GraphTemplate — Neo4j图数据库操作模板", 100),
    ("service/impl/ContentModerationServiceImpl.java", "com.anmory.yunji.service.impl.ContentModerationServiceImpl — 内容审核服务", 82),
    ("service/impl/ConversationSummaryServiceImpl.java", "com.anmory.yunji.service.impl.ConversationSummaryServiceImpl — 对话摘要服务", 101),
    ("event/listener/MemoEventListener.java", "com.anmory.yunji.event.listener.MemoEventListener — 记录事件监听器", 78),
    ("event/listener/ConversationEventListener.java", "com.anmory.yunji.event.listener.ConversationEventListener — 对话事件监听器", 31),
    ("controller/MemoController.java", "com.anmory.yunji.controller.MemoController — 记录管理控制器", 150),
    ("controller/ScenarioController.java", "com.anmory.yunji.controller.ScenarioController — 场景模式控制器", 75),
    ("controller/HealthController.java", "com.anmory.yunji.controller.HealthController — 健康管理控制器", 100),
    ("controller/FamilyController.java", "com.anmory.yunji.controller.FamilyController — 家庭管理控制器", 93),
    ("controller/UserController.java", "com.anmory.yunji.controller.UserController — 用户管理控制器", 100),
    ("controller/RecordInteractionController.java", "com.anmory.yunji.controller.RecordInteractionController — 记录互动控制器", 65),
    ("controller/EmotionPregnancyController.java", "com.anmory.yunji.controller.EmotionPregnancyController — 情绪孕期控制器", 66),
    ("service/impl/MemoServiceImpl.java", "com.anmory.yunji.service.impl.MemoServiceImpl — 记录服务实现", 150),
    ("common/RagService.java", "com.anmory.yunji.common.RagService — RAG检索服务", 100),
    ("config/SpringAiConfig.java", "com.anmory.yunji.config.SpringAiConfig — Spring AI配置", 22),
]


def main():
    doc = Document()
    style = doc.styles['Normal']
    style.font.size = Pt(10)

    # ===== 封面 =====
    for _ in range(6):
        doc.add_paragraph()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_p.add_run("计算机软件著作权登记文档")
    run.bold = True
    run.font.size = Pt(22)

    doc.add_paragraph()

    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name_p.add_run("孕期宝——多模态情感记忆智能胎语时光系统")
    run.bold = True
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor(0, 51, 102)

    doc.add_paragraph()

    version_p = doc.add_paragraph()
    version_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = version_p.add_run("版本号：V1.0")
    run.font.size = Pt(14)

    add_page_break(doc)

    # ===== 第一部分：前端页面代码 + 对应截图 =====
    add_heading_styled(doc, "第一部分  前端页面代码与界面展示", level=1)

    doc.add_paragraph(
        "以下为系统各前端页面的源代码与对应的界面截图，每段代码对应一个功能页面。"
        "代码左侧数字为源文件行号，截图占位区域标注了对应的源文件路径和行号范围。"
    )

    for rel_path, display_name, page_name, screenshot_desc, url, max_lines in FRONTEND_PAGES:
        full_path = os.path.join(BASE_DIR, "frontend", rel_path)

        # 先放代码（带行号）
        shown_lines = add_code_block(doc, full_path, display_name, max_lines)

        # 再放截图占位，标注源文件和行号范围
        line_range = f"1-{shown_lines}" if shown_lines < 9999 else "1-末尾"
        add_screenshot_placeholder(doc, page_name, screenshot_desc, url,
                                   source_file=f"frontend/{rel_path}",
                                   line_range=line_range)

        add_page_break(doc)

    # 前端组件代码
    add_heading_styled(doc, "前端通用组件代码", level=2)

    for rel_path, display_name, max_lines in FRONTEND_COMPONENTS:
        full_path = os.path.join(BASE_DIR, "frontend", rel_path)
        add_code_block(doc, full_path, display_name, max_lines)

    add_page_break(doc)

    # ===== 第二部分：后端核心源代码 =====
    add_heading_styled(doc, "第二部分  后端核心源代码", level=1)

    doc.add_paragraph(
        "以下为系统后端核心源代码，基于Java 17 + Spring Boot 3.2.2框架，"
        "涵盖AI对话控制器、知识图谱服务、内容审核、长期记忆、事件驱动等关键模块。"
        "代码左侧数字为源文件行号。"
    )

    add_heading_styled(doc, "一、控制器层（Controller）", level=2)
    for rel_path, display_name, max_lines in BACKEND_FILES:
        if rel_path.startswith("controller/"):
            full_path = os.path.join(BASE_DIR, "backend/src/main/java/com/anmory/yunji", rel_path)
            add_code_block(doc, full_path, display_name, max_lines)

    add_heading_styled(doc, "二、服务层（Service）", level=2)
    for rel_path, display_name, max_lines in BACKEND_FILES:
        if rel_path.startswith("service/"):
            full_path = os.path.join(BASE_DIR, "backend/src/main/java/com/anmory/yunji", rel_path)
            add_code_block(doc, full_path, display_name, max_lines)

    add_heading_styled(doc, "三、知识图谱模块（Graph）", level=2)
    for rel_path, display_name, max_lines in BACKEND_FILES:
        if rel_path.startswith("graph/"):
            full_path = os.path.join(BASE_DIR, "backend/src/main/java/com/anmory/yunji", rel_path)
            add_code_block(doc, full_path, display_name, max_lines)

    add_heading_styled(doc, "四、事件监听层（Event Listener）", level=2)
    for rel_path, display_name, max_lines in BACKEND_FILES:
        if rel_path.startswith("event/"):
            full_path = os.path.join(BASE_DIR, "backend/src/main/java/com/anmory/yunji", rel_path)
            add_code_block(doc, full_path, display_name, max_lines)

    add_heading_styled(doc, "五、通用组件与配置", level=2)
    for rel_path, display_name, max_lines in BACKEND_FILES:
        if rel_path.startswith("common/") or rel_path.startswith("config/"):
            full_path = os.path.join(BASE_DIR, "backend/src/main/java/com/anmory/yunji", rel_path)
            add_code_block(doc, full_path, display_name, max_lines)

    # ===== 保存 =====
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    doc.save(OUTPUT_PATH)
    print(f"软著文档已生成: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
