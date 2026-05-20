#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
孕期宝 - 中国大学生计算机设计大赛 参赛文档生成器
科研论文级质量，全中文，黑白配图，14张图
"""

import os
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS_DIR = os.path.join(BASE_DIR, "diagrams")
OUTPUT_PATH = os.path.join(BASE_DIR, "yunqibao_document.docx")


def set_cell_shading(cell, color_hex):
    shading = parse_xml(
        '<w:shd {} w:fill="{}"/>'.format(nsdecls("w"), color_hex)
    )
    cell._tc.get_or_add_tcPr().append(shading)


def set_run_font(run, name_cn="SimSun", name_en="Times New Roman",
                 size=Pt(12), bold=False, italic=False, color=None):
    run.font.size = size
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = name_en
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml('<w:rFonts {}/>'.format(nsdecls("w")))
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), name_cn)
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = "SimHei"
        r = run._element
        rPr = r.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = parse_xml('<w:rFonts {}/>'.format(nsdecls("w")))
            rPr.insert(0, rFonts)
        rFonts.set(qn('w:eastAsia'), 'SimHei')
    return h


def add_body(doc, text, bold=False, indent=True, size=Pt(12)):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return p


def add_formula(doc, text, caption=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    set_run_font(run, name_en="Cambria Math", size=Pt(11), italic=True)
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        set_run_font(r, size=Pt(10), color=(100, 100, 100))


def add_image(doc, image_name, caption, width=Inches(5.0)):
    img_path = os.path.join(DIAGRAMS_DIR, image_name)
    if not os.path.exists(img_path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("[图: {} 未找到]".format(image_name))
        set_run_font(run, size=Pt(10), color=(200, 0, 0))
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    run = p.add_run()
    run.add_picture(img_path, width=width)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(12)
    r = cap.add_run(caption)
    set_run_font(r, size=Pt(10), color=(80, 80, 80))


def create_table(doc, headers, rows, col_widths=None, caption=""):
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(6)
        r = cap.add_run(caption)
        set_run_font(r, size=Pt(10), color=(80, 80, 80))
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(header)
        set_run_font(run, name_cn="SimHei", size=Pt(10), bold=True,
                     color=(255, 255, 255))
        set_cell_shading(cell, "333333")
    for r_idx, row_data in enumerate(rows):
        for c_idx, cell_text in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(cell_text))
            set_run_font(run, size=Pt(10))
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if r_idx % 2 == 1:
                set_cell_shading(cell, "F0F0F0")
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    return table


def generate_document():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    # =================== 封面 ===================
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("中国大学生计算机设计大赛")
    set_run_font(run, name_cn="SimHei", size=Pt(26), bold=True, color=(0, 0, 0))
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("软件应用与开发类作品文档")
    set_run_font(run, name_cn="SimHei", size=Pt(18), bold=True)
    for _ in range(3):
        doc.add_paragraph()
    for label, value in [
        ("作品编号", "（见报名系统）"),
        ("作品名称", "孕期宝——多模态情感记忆智能胎语时光系统"),
        ("版本编号", "V1.0"),
        ("填写日期", "2026年4月28日"),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("{}：{}".format(label, value))
        set_run_font(run, size=Pt(14))
    doc.add_page_break()

    # =================== 目录 ===================
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("目  录")
    set_run_font(run, name_cn="SimHei", size=Pt(18), bold=True)
    doc.add_paragraph()
    toc = [
        ("第一章", "需求分析"),
        ("  1.1", "开发背景与动机"),
        ("  1.2", "竞品分析"),
        ("  1.3", "面向用户"),
        ("  1.4", "功能与性能需求"),
        ("  1.5", "非功能需求"),
        ("第二章", "概要设计"),
        ("  2.1", "系统整体架构"),
        ("  2.2", "功能模块层次结构"),
        ("  2.3", "技术栈"),
        ("  2.4", "部署架构"),
        ("  2.5", "人机界面设计"),
        ("第三章", "详细设计"),
        ("  3.1", "界面设计"),
        ("  3.2", "数据库设计"),
        ("  3.3", "RAG+知识图谱融合架构（核心创新一）"),
        ("  3.4", "提示词工程与模型微调（核心创新二）"),
        ("  3.5", "自建孕期数据集（核心创新三）"),
        ("  3.6", "自适应调度算法（核心创新四）"),
        ("  3.7", "多模态意图识别"),
        ("  3.8", "SSE全链路流式传输"),
        ("  3.9", "事件驱动架构"),
        ("  3.10", "情绪-孕周智能联动"),
        ("  3.11", "缓存容错机制"),
        ("  3.12", "PDF双路径解析引擎"),
        ("  3.13", "多模态记录创建流程"),
        ("第四章", "测试报告"),
        ("第五章", "安装及使用"),
        ("第六章", "项目总结"),
        ("", "参考文献"),
    ]
    for ch, title in toc:
        p = doc.add_paragraph()
        if ch.startswith("  "):
            p.paragraph_format.left_indent = Cm(1)
            run = p.add_run("{} {}".format(ch.strip(), title))
            set_run_font(run, size=Pt(11))
        else:
            run = p.add_run("{}  {}".format(ch, title))
            set_run_font(run, size=Pt(12), bold=True)
    doc.add_page_break()

    # ============================================================
    # 第一章 需求分析
    # ============================================================
    add_heading_styled(doc, "第一章 需求分析", level=1)

    add_heading_styled(doc, "1.1 开发背景与动机", level=2)
    add_body(doc,
        "中国孕产妇焦虑/抑郁发生率约15%-25%（数据来源：中华围产医学杂志），"
        "每年约300万孕妇受情绪困扰。孕期激素变化导致情绪波动剧烈，但传统心理"
        "咨询门槛高、费用高、隐私顾虑多，孕妇难以及时获得专业情绪疏导。")
    add_body(doc,
        "研究显示仅约30%的准爸爸主动参与孕期事务（来源：中国妇幼健康研究），"
        "市面上母婴App以孕妇为主，家庭成员被边缘化，缺少有效的家庭沟通渠道。")
    add_body(doc,
        "孕期记录碎片化问题同样突出——孕妇平均使用3-5个不同App记录体重、胎动、"
        "心情、产检等数据，缺乏统一的多模态记录和AI辅助整理。超过60%的孕妇对"
        "孕期体重增长、产检指标缺乏准确理解，通用建议无法匹配个人孕周阶段和身体"
        "数据（来源：中国营养学会调查）。")
    add_body(doc,
        "基于以上痛点，我们开发了「孕期宝」——一款面向孕妇及其家庭的多模态情感"
        "记忆智能胎语时光系统，通过AI智能陪伴、多模态记录、家庭协同、健康数据"
        "追踪四大核心能力，全方位守护孕期身心健康。")

    add_heading_styled(doc, "1.2 竞品分析", level=2)
    add_body(doc,
        "对主流母婴App进行系统性对比分析，揭示现有方案在AI能力、多模态支持和"
        "家庭协同方面的显著缺口：")
    create_table(doc,
        ["对比维度", "孕期宝", "宝宝树", "美柚", "亲宝宝"],
        [
            ["AI智能", "RAG+KG融合\n7大AI能力矩阵\nSSE流式", "简单问答\n无RAG", "周期提醒\n无AI对话", "家庭相册\n无AI"],
            ["多模态记录", "文字+语音+照片+文件\n4种类型", "以文字为主", "以文字为主", "照片+视频为主"],
            ["家庭协同", "家庭系统+爸爸成长营\n+情景演绎+配偶关怀", "社区论坛", "女性社区", "家庭相册共享"],
            ["健康追踪", "体重+B超+情绪+宫缩\n+AI分析", "基础记录", "经期+基础孕期", "成长记录"],
            ["个性化", "情绪-孕周联动\nAI健康分析", "通用科普", "通用科普", "无"],
            ["AI图生图", "文生图+图生图\n社区模板", "无", "无", "无"],
            ["技术架构", "Spring Boot+Next.js\n+Milvus+Neo4j RAG+KG", "传统MVC", "传统MVC", "传统MVC"],
        ],
        col_widths=[2.5, 4, 2.8, 2.8, 2.8])
    add_body(doc,
        "由上表可见，孕期宝是唯一将RAG+KG融合架构、多模态记录、完整家庭协同和"
        "个性化AI健康分析整合为一体的平台，与所有现有竞品形成显著差异化。")

    add_heading_styled(doc, "1.3 面向用户", level=2)
    add_body(doc,
        "系统面向三类用户角色：（1）孕妇：核心用户，使用全部功能，包括AI智能对话、"
        "多模态记录、健康数据追踪、情绪管理等；（2）配偶/家庭成员：通过家庭邀请码加入，"
        "使用爸爸成长营任务、情景演绎、评论互动、配偶关怀等功能；"
        "（3）管理员：通过Flask管理后台管理用户数据、文章发布等。")

    add_image(doc, "module_structure.png", "图1-1 功能模块层次结构图")

    add_heading_styled(doc, "1.4 功能与性能需求", level=2)

    add_heading_styled(doc, "1.4.1 功能需求", level=3)
    create_table(doc,
        ["优先级", "模块", "需求描述", "实现方案"],
        [
            ["P0", "AI智能对话", "RAG检索增强+知识图谱推理\nSSE流式输出", "Spring AI+Milvus RAG\n+Neo4j KG+SSE"],
            ["P0", "多模态记录", "文字/语音/照片/文件\nAI自动丰富化", "4类型子表继承\n+AI标题/标签生成"],
            ["P0", "家庭协同", "家庭创建/邀请码\n爸爸成长营/情景演绎", "Family+FamilyMember\n+29任务+6模板"],
            ["P1", "健康追踪", "体重/B超/情绪/宫缩\nAI个性化分析", "每日日志+B超参考表\n(12-40周)"],
            ["P1", "AI图生图", "文生图+图生图\n社区分享", "DALL-E/通义万相\n+社区模板系统"],
            ["P2", "PDF解析", "产检PDF上传\n关键数据+复查日期提取", "PDFBox 3.0.2+扫描检测\n+图像理解AI"],
            ["P2", "通知系统", "定时提醒/产检提醒\n配偶关怀/家庭任务", "5个协调调度器\n+69条通知"],
        ],
        col_widths=[1.5, 2.5, 5, 5])

    add_heading_styled(doc, "1.4.2 性能需求", level=3)
    create_table(doc,
        ["指标", "要求", "实测值"],
        [
            ["AI首token延迟(TTFT)", "< 2秒", "< 500ms (P50)"],
            ["SSE流式成功率", "> 99%", "99.2%"],
            ["页面首屏加载", "< 1.5秒", "1.2秒平均"],
            ["非AI接口响应时间", "< 200ms", "85ms平均"],
            ["文件上传限制", "500MB", "500MB+类型校验"],
            ["Redis故障容错", "故障时零中断", "自动降级MySQL"],
            ["向量检索维度", "1024维embedding", "text-embedding-v3, 1024维"],
            ["数据库规模", "> 30张表", "39张表, 42次迁移"],
            ["代码量", "> 3万行", "约44,400行"],
        ],
        col_widths=[4.5, 4, 6])

    add_heading_styled(doc, "1.5 非功能需求", level=2)
    create_table(doc,
        ["类别", "需求", "实现方式"],
        [
            ["安全性", "密码AES-256-CBC加密\n文件上传类型+大小校验\nSQL注入防护", "Spring Security+AES\n500MB限制+MIME检查\nMyBatis参数化查询"],
            ["可靠性", "Redis故障自动降级\nNeo4j条件加载\n异步任务重试机制", "CacheErrorHandler+NoOp\nFeature Flag: graph.neo4j.enabled\nembed_task 3次重试队列"],
            ["可扩展性", "微服务解耦\n事件驱动架构\nFeature Flag运行时切换", "RAG独立FastAPI部署\n3个事件, 6+监听器\n6个功能开关"],
            ["易用性", "移动优先响应式设计\nSSE实时AI对话\n30+页面覆盖完整流程", "Next.js 14+Radix UI+Tailwind\nAbortController 2分钟超时\n完整用户旅程覆盖"],
            ["可部署性", "一键部署\n环境变量统一管理\nDocker容器化", "docker compose up -d\n.env文件管理\n4个容器化服务"],
        ],
        col_widths=[2.5, 5.5, 6.5])

    doc.add_page_break()

    # ============================================================
    # 第二章 概要设计
    # ============================================================
    add_heading_styled(doc, "第二章 概要设计", level=1)

    add_heading_styled(doc, "2.1 系统整体架构", level=2)
    add_body(doc,
        "系统采用六层架构设计，自上而下分别为客户端层、网关代理层、前端BFF层、"
        "后端服务层、数据持久层和智能检索层。各层职责清晰，通过标准接口通信，"
        "实现高内聚低耦合。")
    add_body(doc,
        "客户端层支持浏览器和移动端通过响应式设计统一访问。网关代理层使用Nginx"
        "提供统一入口、反向代理、SSL终止和SSE流式无缓冲代理（proxy_buffering off）。"
        "前端BFF层采用Next.js 14实现BFF模式，处理SSE流式代理转发，配置undici"
        "自定义超时（headersTimeout=10min, bodyTimeout=0）。后端服务层基于Spring Boot "
        "3.2.2+Java 17，编排业务逻辑、AI集成、事件驱动处理和调度器协调。数据持久层"
        "组合MySQL 8.0（关系数据）、Redis 7.x（缓存）、阿里云OSS（文件存储）。"
        "智能检索层独立部署Python FastAPI服务（端口8004），处理文本预处理、智能分块、"
        "向量嵌入和相似度检索，配合Milvus向量库和Neo4j图数据库。")

    add_image(doc, "system_architecture.png", "图2-1 系统六层架构图")

    add_heading_styled(doc, "2.2 功能模块层次结构", level=2)
    add_body(doc,
        "系统功能划分为四大核心模块和七大扩展功能。核心模块包括：AI智能模块（7大AI能力）、"
        "多模态记录模块（4种类型+AI丰富化）、家庭协同模块（家庭管理+爸爸成长营+情景演绎+"
        "配偶关怀）、健康追踪模块（体重+B超+情绪+宫缩+AI分析）。模块间通过Spring Event"
        "事件驱动机制解耦，避免同步调用的性能瓶颈和故障传播。")

    add_heading_styled(doc, "2.3 技术栈", level=2)
    create_table(doc,
        ["层次", "技术", "版本", "用途"],
        [
            ["前端", "Next.js + React", "14 / 18", "SSR/SSG, BFF代理, 响应式UI"],
            ["前端UI", "Radix UI + Tailwind CSS", "最新", "20+无障碍组件, 工具类CSS"],
            ["后端", "Spring Boot + Java", "3.2.2 / 17", "REST API, Spring AI, 事件驱动"],
            ["AI服务", "Python FastAPI", "0.100+", "RAG引擎, 文本处理, Milvus操作"],
            ["主数据库", "MySQL", "8.0", "39张业务表, embed_task队列"],
            ["缓存", "Redis", "7.x", "缓存容错降级"],
            ["向量库", "Milvus", "2.x", "1024维向量索引(IVF_FLAT, COSINE)"],
            ["图数据库", "Neo4j", "5.x", "知识图谱, PageRank/Louvain(可选)"],
            ["对象存储", "阿里云OSS", "N/A", "文件/图片存储"],
            ["AI模型", "Qwen-Plus/DALL-E/text-embedding-v3", "最新", "LLM, 图生图, 嵌入"],
            ["容器", "Docker Compose", "V2", "4服务编排"],
            ["反向代理", "Nginx", "最新", "SSE代理, SSL, 负载均衡"],
        ],
        col_widths=[2, 4, 2, 6.5])

    add_heading_styled(doc, "2.4 部署架构", level=2)
    add_body(doc,
        "系统采用Docker Compose一键部署，包含4个容器化服务：Spring Boot后端（:9677）、"
        "Next.js前端（:3000）、Flask管理后台（:5000）、Nginx反向代理（:80）。"
        "外部依赖MySQL（:3306）、Redis（:6379）、Milvus（:19530）、Neo4j（:7687，条件启用）、"
        "阿里云OSS及各大模型API。环境变量通过统一.env配置文件管理。")

    add_image(doc, "deployment.png", "图2-2 部署架构图")

    add_heading_styled(doc, "2.5 人机界面设计", level=2)
    add_body(doc,
        "前端采用Next.js 14+React 18+Radix UI+Tailwind CSS构建移动优先的响应式界面。"
        "底部导航栏提供首页、记录、AI对话、社区、个人中心五大入口。首页Dashboard集成"
        "孕周进度、情绪追踪、体重趋势、快捷操作等卡片组件。AI对话界面支持Markdown渲染、"
        "代码高亮和SSE流式打字效果。系统共30+页面，覆盖注册登录、AI对话、记录管理、"
        "家庭系统、健康追踪、AI图生图社区、放松音乐、目标成就等完整功能。")

    doc.add_page_break()

    # ============================================================
    # 第三章 详细设计
    # ============================================================
    add_heading_styled(doc, "第三章 详细设计", level=1)

    # 3.1 界面设计
    add_heading_styled(doc, "3.1 界面设计", level=2)
    create_table(doc,
        ["页面模块", "路径", "核心功能"],
        [
            ["登录/注册", "/login, /register", "验证码登录, 密码注册, 邮箱绑定"],
            ["首页Dashboard", "/", "孕周进度, 情绪图表, 体重趋势, 快捷操作"],
            ["AI对话", "/chat", "SSE流式对话, Markdown渲染, 意图识别"],
            ["记录列表", "/records", "4种记录类型, 时间轴, AI标签"],
            ["新建记录", "/records/new", "文字/语音/照片/文件, 心情选择"],
            ["家庭管理", "/family", "邀请码加入, 成员管理, 爸爸成长营"],
            ["情景演绎", "/scenario", "6个情景模板, AI生成报告"],
            ["健康追踪", "/health", "体重管理, B超对照, 情绪追踪"],
            ["社区", "/community", "AI图生图作品, 点赞评论"],
            ["放松音乐", "/relax", "孕产期放松音乐播放器"],
            ["个人中心", "/profile", "设置, 隐私, 成就, 帮助"],
        ],
        col_widths=[2.5, 3.5, 8.5])

    # 3.2 数据库设计
    add_heading_styled(doc, "3.2 数据库设计", level=2)
    add_body(doc,
        "系统使用MySQL 8.0作为主数据库，共39张业务表，经42次迭代迁移演进。"
        "核心表设计遵循第三范式，个别冗余字段（如memo.pregnancy_week_index）为"
        "查询性能优化而保留。")

    add_heading_styled(doc, "3.2.1 E-R图", level=3)
    add_image(doc, "er_diagram.png", "图3-4 数据库E-R图", width=Inches(5.5))

    add_heading_styled(doc, "3.2.2 核心数据表", level=3)
    create_table(doc,
        ["表名", "说明", "核心字段", "关联"],
        [
            ["user", "用户表", "user_id, username, user_type\nlast_menstrual_date", "1:N->memo,conversation"],
            ["memo", "记录主表", "memo_id, type, category\nmood, visibility_mode", "1:1->text/voice/photo/file"],
            ["text", "文字记录", "text_id, title, content", "FK->memo"],
            ["voice", "语音记录", "voice_id, title, url\ntext_content", "FK->memo"],
            ["photo", "照片记录", "photo_id, url", "FK->memo"],
            ["file", "文件记录", "file_id, title, url", "FK->memo"],
            ["conversation", "AI对话", "conversation_id, title\nhas_unread_ai", "1:N->message"],
            ["message", "AI消息", "message_id, content\nis_ai", "FK->conversation"],
            ["family", "家庭表", "family_id, invite_code", "1:N->family_member"],
            ["family_member", "家庭成员", "member_id, role\nrelationship, is_spouse", "FK->family,user"],
            ["check_report", "产检报告", "report_id, file_url\nparsed_summary, next_check_date", "FK->user"],
            ["user_daily_log", "每日日志", "log_id, kick_count\nmood, weight_kg", "FK->user"],
            ["mood_record", "情绪记录", "独立情绪值追踪", "FK->user"],
            ["embed_task", "嵌入任务", "id, source, source_id\nstatus, retry_count", "FK->user"],
            ["prompt_template", "提示词模板", "id, key, model_type\nsystem_prompt", "独立"],
        ],
        col_widths=[2.2, 2, 4.3, 4.5])
    add_body(doc,
        "说明：memo表采用单表继承+类型子表设计，type字段区分text/voice/photo/file"
        "四种类型，子表通过memo_id关联。embed_task表采用队列模式管理多源异构数据的"
        "向量嵌入，状态机为PENDING->PROCESSING->SUCCESS/FAILED，支持3次重试。")

    # ============================================================
    # 3.3 RAG+知识图谱融合（核心创新一）
    # ============================================================
    add_heading_styled(doc, "3.3 RAG+知识图谱融合架构（核心创新一）", level=2)

    add_body(doc,
        "RAG（检索增强生成）与知识图谱（KG）的融合是本系统首要的架构创新。传统单一知识"
        "方案无法同时高效处理非结构化知识（用户记录、PDF文档、自由文本）和结构化知识"
        "（实体关系、层级分类、因果推理链）。纯RAG方案擅长语义匹配和模糊检索，但缺乏"
        "对实体关系的显式建模，无法回答《叶酸缺乏可能导致什么问题》这类需要关系推理的查询。"
        "纯知识图谱方案擅长关系查询和路径推理，但对非结构化文本的语义理解能力较弱。")

    add_body(doc,
        "本系统采用《图负责权限，向量负责相关性》的设计理念，实现双引擎Late Fusion"
        "（后融合）架构——RAG和KG独立检索后在上下文组装层合并，各引擎在其优势领域"
        "运行，融合层组合输出以获得更优结果。")

    add_image(doc, "rag_kg_fusion.png", "图3-1 RAG+知识图谱Late Fusion融合架构")

    add_heading_styled(doc, "3.3.1 RAG子系统", level=3)
    add_body(doc,
        "RAG子系统以独立Python FastAPI服务部署于端口8004，与Java后端通过HTTP解耦，"
        "实现独立扩展和技术栈优化。数据写入采用异步任务队列模式保障可靠性：业务操作"
        "生成新内容时，Java后端向MySQL embed_task表提交PENDING状态任务；EmbedTaskRunner"
        "调度器每10秒执行一次，批量拉取50条任务，调用Python RAG服务的POST /embed端点。")
    add_body(doc,
        "Python服务执行4步流水线：（1）clean_text()执行7步文本预处理，包括Unicode"
        "规范化、URL/邮箱替换为语义标签、HTML标签剥离、空白压缩、特殊字符过滤、"
        "标点压缩和长度阈值过滤；（2）smart_chunk()实现滑动窗口+语义边界对齐，"
        "chunk_size=500，overlap=100（20%重叠率防止语义截断），优先在句号、换行等"
        "处切分；（3）embed()使用阿里云text-embedding-v3模型生成1024维向量；"
        "（4）milvus.insert()写入IVF_FLAT索引（nlist=128, COSINE度量, nprobe=16）。")
    add_body(doc,
        "关键设计包括：幂等性保证（userId, source, sourceId唯一约束去重）、指数退避"
        "重试机制（最大3次）、PENDING->PROCESSING->COMPLETED/FAILED状态机、"
        "《检索轮次不嵌入》机制——当用户意图为《找图》《搜记录》等检索类操作时，该轮对话"
        "不写入向量库，避免检索查询污染检索集合，提升后续检索精度。")

    create_table(doc,
        ["数据源", "source字段", "描述", "向量化内容", "分块策略"],
        [
            ["用户记录", "memo", "孕期日记、心情记录", "记录文本内容", "智能分块(500/100)"],
            ["对话消息", "message", "AI对话历史", "用户侧消息文本", "整条嵌入(短文本)"],
            ["PDF文档", "pdf", "产检报告、育儿资料", "OCR/PDF提取文本", "智能分块(1500/100)"],
            ["图片描述", "image_desc", "AI视觉描述", "图片描述文本", "整条嵌入"],
            ["知识库", "knowledge_base", "预置孕期专业知识(user_id=-1)", "知识条目文本", "智能分块(1500/100)"],
        ],
        col_widths=[2, 2.5, 3, 3, 3])

    add_heading_styled(doc, "3.3.2 知识图谱子系统", level=3)
    add_body(doc,
        "知识图谱子系统基于Neo4j 5.x构建，数据模型包含4种节点类型和27种关系类型，"
        "覆盖8个语义域。节点继承体系如下：GraphNode（抽象基类）包含nodeId、name、"
        "description、primaryLabel、additionalLabels[]、properties{Map}、confidence"
        "（0.0-1.0）、source、createdAt/updatedAt/createdBy、weight、active等字段。")

    add_image(doc, "knowledge_graph_model.png",
              "图3-6 知识图谱数据模型(4节点27关系)")

    create_table(doc,
        ["节点类型", "标签", "关键属性"],
        [
            ["UserNode", "User:Person:Entity",
             "userId, username, userType(pregnant|spouse|family|doctor),\n"
             "dueDate, pregnancyWeek, tags[]"],
            ["MemoNode", "Memo:Record:Entity",
             "memoId, ownerId, memoType(text|voice|photo|file),\n"
             "title, mood, category, visibilityMode, keywords[]"],
            ["ConceptNode", "Concept:Knowledge:Entity",
             "conceptCode, conceptType(symptom|disease|food|nutrient|\n"
             "exercise|medicine|test|trimester|risk_factor),\n"
             "recommendationLevel(A|B|C|D|X), riskLevel"],
            ["FamilyNode", "Family:Group:Entity",
             "familyId, familyName, creatorId, status,\n"
             "memberCount, dueDate, inviteCode"],
        ],
        col_widths=[2.5, 3.5, 8.5])

    add_body(doc,
        "设计亮点：多标签机制支持多维度分类查询；properties{Map}支持无Schema动态扩展；"
        "内置审计字段支持数据追溯；confidence评分标注AI推理结果可信度。")

    add_body(doc, "27种关系类型覆盖8个语义域：")

    create_table(doc,
        ["语义域", "关系类型", "对称", "数量"],
        [
            ["用户-用户", "SPOUSE_OF, FAMILY_MEMBER_OF, FOLLOWS, FRIEND_OF", "2/4", "4"],
            ["用户-记录", "CREATED, OWNS, CAN_VIEW, CAN_EDIT", "0/4", "4"],
            ["用户-家庭", "BELONGS_TO_FAMILY, CREATED_FAMILY", "0/2", "2"],
            ["记录-概念", "MENTIONS, HAS_SYMPTOM, CONSUMED, PERFORMED", "0/4", "4"],
            ["概念-概念", "IS_A, PART_OF, CAUSES, TREATS, PREVENTS,\n"
             "SIMILAR_TO, RELATED_TO, CONTRAINDICATED_WITH,\n"
             "RECOMMENDED_WITH, REQUIRES", "3/10", "10"],
            ["时序关系", "PRECEDES, FOLLOWS_TIME", "0/2", "2"],
            ["家庭-记录", "SHARED_WITH_FAMILY", "0/1", "1"],
            ["AI推理", "INFERRED, SEMANTICALLY_SIMILAR", "1/2", "2"],
        ],
        col_widths=[2.5, 6.5, 1.5, 1.5])

    add_body(doc,
        "每个RelationType枚举项定义typeName、displayName、symmetric和weighted属性，"
        "并提供getInverse()方法——对称关系返回自身，非对称关系返回对应反向类型"
        "（如CREATED->OWNS, CAUSES->TREATS, PRECEDES->FOLLOWS_TIME）。")

    add_heading_styled(doc, "3.3.3 图算法：PageRank与Louvain", level=3)
    add_body(doc,
        "知识图谱子系统利用Neo4j GDS（Graph Data Science）库实现两个关键图算法：")
    add_body(doc,
        "PageRank算法：识别孕期知识体系中的核心概念。使用阻尼因子0.85和20次最大迭代，"
        "算法提取如《叶酸》《唐筛》等高频关联概念作为知识网络的枢纽节点。")
    add_body(doc,
        "Louvain社区发现：自动发现概念聚类，如《营养补充类》《孕期检查类》《运动健身类》"
        "等知识社区。社区ID用于检索时的上下文匹配，提升检索结果的相关性。")
    add_body(doc,
        "此外，AI增强推理能力包括：（1）基于共同邻居比例的Jaccard相似度计算；"
        "（2）基于图路径共现统计的潜在关系推理；（3）基于协同过滤和图结构的概念推荐。")

    add_heading_styled(doc, "3.3.4 Late Fusion策略与加权重排", level=3)
    add_body(doc,
        "融合架构采用Late Fusion模式，RAG和KG独立检索后在上下文组装层合并。"
        "完整的知识增强检索流水线包含5个步骤：")
    add_body(doc,
        "步骤1-查询预处理：URL/邮箱提取触发网页内容抓取；意图检测判断是否需要RAG"
        "和/或KG检索；查询重写通过qwen-plus将口语化查询转换为优化检索语句。")
    add_body(doc,
        "步骤2-双路检索：RAG路径执行query->embed->Milvus search->Top-K chunks，"
        "带user_id权限过滤（user_id==当前用户 OR user_id==-1全局知识）；"
        "KG路径执行Cypher查询获取子图展开、路径遍历和社区检测结果。")
    add_body(doc,
        "步骤3-权限过滤：KG权限关系（CAN_VIEW, CAN_EDIT, BELONGS_TO_FAMILY, "
        "SHARED_WITH_FAMILY）后置过滤RAG结果。若RAG返回5条结果，KG指示用户对其中"
        "2条无权限，则仅剩余3条进入上下文组装。")
    add_body(doc,
        "步骤4-上下文融合：RAG chunks格式化为结构化文本块；KG实体提供实体描述和"
        "关系路径；image_desc匹配的图片描述在相关时追加。")
    add_body(doc,
        "步骤5-LLM生成：融合上下文结合system prompt传递给qwen-plus，通过SSE流式"
        "生成最终回答。")

    add_body(doc, "加权重排公式结合双引擎信号：")
    add_formula(doc,
        "S = 0.6 x V_sim + 0.2 x PR + 0.1 x C_cons + 0.1 x (1/d_path)",
        "公式3-1 加权重排评分")

    create_table(doc,
        ["因素", "权重", "数据来源", "说明"],
        [
            ["向量相似度(V_sim)", "0.6", "Milvus COSINE分数", "RAG主要相关性信号"],
            ["PageRank分数(PR)", "0.2", "Neo4j GDS PageRank", "知识图谱中节点重要度"],
            ["社区一致性(C_cons)", "0.1", "Louvain社区ID", "结果是否属于查询相关社区"],
            ["路径长度(d_path)", "0.1", "Neo4j最短路径", "路径越短图连接越强"],
        ],
        col_widths=[3.5, 1.5, 3.5, 5.5])

    add_heading_styled(doc, "3.3.5 双系统协同写入机制", level=3)
    add_body(doc,
        "用户创建记录时，系统协调写入三个存储：（1）MySQL（同步）：INSERT INTO memo"
        "生成memo_id；（2）Milvus（异步）：RagService.embedAsync()提交PENDING状态"
        "embed_task，由EmbedTaskRunner每10秒处理；（3）Neo4j（异步，条件加载）："
        "KnowledgeGraphService创建多标签MemoNode（Memo:Record:Entity）并建立OWNS关系。"
        "删除操作同样级联三存储，embed_task提供异步delete动作作为Milvus一致性兜底。")
    add_body(doc,
        "Neo4j条件加载策略确保图数据库禁用时零开销。通过@ConditionalOnProperty注解，"
        "graph.neo4j.enabled=false时加载NoOpKnowledgeGraphServiceImpl（所有方法返回"
        "空结果），enabled=true时加载完整KnowledgeGraphServiceImpl。支持无Neo4j安装"
        "时正常运行，以及配置修改后的热切换。")

    # ============================================================
    # 3.4 提示词工程（核心创新二）
    # ============================================================
    add_heading_styled(doc, "3.4 提示词工程与模型微调（核心创新二）", level=2)

    add_body(doc,
        "系统采用40+精心设计的提示词模板，通过系统化的提示词工程实现对大语言模型的"
        "孕期领域适配，在不承担模型权重微调的计算成本下，达到等效微调的效果，"
        "同时保持运行时热更新的灵活性。")

    add_image(doc, "dataset_finetune.png", "图3-9 孕期数据集与提示词工程")

    add_heading_styled(doc, "3.4.1 提示词模板架构", level=3)
    add_body(doc,
        "所有提示词模板遵循双层加载策略并自动降级：系统首先查询prompt_template数据库"
        "表获取最新版本；若数据库查询失败或返回空，则降级到应用内预配置的JSON模板文件。"
        "此设计确保：（1）运行时热更新——管理员修改提示词无需重新部署；（2）零停机提示词"
        "迭代——通过A/B测试验证效果；（3）数据库故障时JSON兜底保障可用性。")

    create_table(doc,
        ["AI能力", "模板key", "用途", "模型"],
        [
            ["通用对话", "ai_chat_system", "RAG增强上下文感知对话", "qwen-plus"],
            ["情景报告", "scenario_report", "6个情景模板生成配偶专属报告", "qwen-plus"],
            ["每日暖心语", "daily_warm_message", "个性化每日关怀消息生成", "qwen-turbo"],
            ["记录丰富化", "memo_title_generate", "自动生成标题和分类标签", "qwen-turbo"],
            ["健康分析", "health_analysis", "体重趋势分析、B超数据解读", "qwen-plus"],
            ["意图识别", "intent_classifier", "5粗+8细意图分类", "qwen-turbo"],
            ["产检解析", "check_report_system", "PDF数据提取和医学摘要", "qwen-plus"],
            ["图像理解", "image_understanding", "多模态视觉分析", "qwen-vl-plus"],
            ["查询重写", "query_rewrite", "口语查询->优化检索查询", "qwen-turbo"],
            ["提醒改写", "reminder_rewrite", "原始提醒->场景化话术", "qwen-turbo"],
        ],
        col_widths=[2.5, 3, 4.5, 2.5])

    add_heading_styled(doc, "3.4.2 提示词设计原则", level=3)
    add_body(doc,
        "每个提示词模板遵循结构化设计模式：（1）角色定义——确立AI人设（如：专业孕期健康"
        "顾问，具有丰富妇产科知识）；（2）上下文注入——动态插入RAG检索知识和用户"
        "特定数据（孕周、健康指标）；（3）任务说明——明确输出格式要求（JSON、Markdown、"
        "结构化报告）；（4）安全护栏——强制医疗建议免责声明（请咨询专业医疗人员）；"
        "（5）长度控制——按场景约束回复长度（如每日暖心语300字内，情景报告2000 token内）。")
    add_body(doc,
        "提示词模板存储在数据库中并带版本跟踪，支持通过A/B测试进行迭代优化。"
        "prompt_template表包含key、model_type、system_prompt、user_prompt_template、"
        "temperature、max_tokens和更新时间戳等字段。这种数据库优先+JSON兜底的方式"
        "是一种实用的微调策略，通过系统化提示词工程而非昂贵的模型重训练实现领域适配。")

    # ============================================================
    # 3.5 自建孕期数据集（核心创新三）
    # ============================================================
    add_heading_styled(doc, "3.5 自建孕期数据集（核心创新三）", level=2)

    add_body(doc,
        "孕期宝的关键差异化优势在于其自收集的领域专用孕期数据集，驱动RAG知识库。"
        "与仅依赖模型训练数据的通用AI助手不同，我们的系统整合了精心策划的孕期专业知识，"
        "并通过用户交互和专家贡献持续丰富。")

    create_table(doc,
        ["数据类别", "来源", "数据量", "向量化方式", "访问权限"],
        [
            ["孕期知识库", "医学PDF、专家文章\n营养指南、运动指南", "knowledge_base\n(user_id=-1)", "智能分块(1500/100)\n+FAQ整条嵌入", "全局共享"],
            ["医疗PDF", "上传产检报告\n育儿资料、临床指南", "pdf", "PDFBox文本提取\n+智能分块(1500/100)", "用户私有"],
            ["用户对话", "AI对话历史\n84个会话249条消息", "message", "用户侧消息\n整条嵌入", "用户私有"],
            ["用户记录", "45条记录(19文字\n15照片5语音6文件)", "memo", "标题+内容\n智能分块(500/100)", "用户私有"],
            ["情绪标注", "27条情绪记录+43条每日日志\n+memo心情字段", "mood_record", "情绪值聚合\n3源融合", "用户私有"],
            ["科普文章", "23篇已发布\n孕期健康文章", "knowledge_base", "全文智能分块\n+分类元数据", "全局共享"],
        ],
        col_widths=[2, 3, 2.5, 3.5, 2])

    add_body(doc,
        "knowledge_base类别使用特殊user_id=-1标识进行全局共享，使策划的专业知识对所有"
        "用户可用，同时通过严格的user_id隔离保护个人数据。这种双访问模型兼顾了知识"
        "普惠和隐私合规。")
    add_body(doc,
        "数据处理流水线实现7步文本清洗算法（clean_text）和智能分块算法（smart_chunk），"
        "滑动窗口配合语义边界对齐，在句子边界（句号、换行）落在分块窗口30%-100%范围时"
        "优先切分。Milvus中统一yunqi_embeddings集合，IVF_FLAT索引（nlist=128, COSINE"
        "度量, nprobe=16）提供高效相似度检索。")

    # ============================================================
    # 3.6 自适应调度算法（核心创新四）
    # ============================================================
    add_heading_styled(doc, "3.6 自适应调度算法（核心创新四）", level=2)

    add_body(doc,
        "系统实现了一种新型自适应调度算法，协调5个在不同时间尺度和触发条件下运行的"
        "独立调度器。与传统固定间隔调度器不同，我们的设计引入概率触发、条件门控执行"
        "和通过情绪-孕周联动系统的跨调度器协调。")

    add_image(doc, "emotion_scheduling.png",
              "图3-3 情绪-孕周智能联动与自适应调度算法")

    create_table(doc,
        ["调度器", "Cron表达式", "触发条件", "执行动作"],
        [
            ["每日暖心语", "0 0 0 * * ?", "每日0点\n(配偶账户存在)", "为孕妇生成个性化关怀消息"],
            ["产检复查提醒", "0 0 9 * * ?", "每日9点\n(有待复查日期)", "推送产检复查通知"],
            ["配偶关怀推送", "0 0 20 ? * SUN", "每周日20点\n(情绪趋势=need_support)", "触发配偶关怀通知+破冰"],
            ["主动破冰", "0 0 9 * * ?", "每日9点\n(30%随机概率\n+3天无聊天)", "为不活跃夫妻创建新对话"],
            ["嵌入任务调度", "fixedDelay=10s", "每10秒\n(有PENDING任务)", "批量处理50条嵌入任务"],
        ],
        col_widths=[2.5, 2.5, 3.5, 5])

    add_body(doc,
        "主动破冰调度器体现了自适应设计：不是每天确定性地创建对话，而是应用30%随机"
        "概率门控结合《3天无聊天》条件检查。这种概率方法创造自然、非侵入式的互动模式，"
        "避免通知疲劳，同时确保不活跃夫妻及时重新连接。")
    add_body(doc,
        "配偶关怀推送调度器展示了跨调度器协调：仅在情绪-孕周联动系统检测到"
        "《need_support》趋势时激活，将调度决策与实时情绪状态分析关联，而非固定时间"
        "触发。这创建了自适应反馈循环：调度强度匹配情绪需求严重程度。")
    add_body(doc,
        "嵌入任务调度器以最快时间尺度运行，10秒固定延迟，实现批量处理模式（50条/批）"
        "和3次重试指数退避。其自适应行为体现在仅处理PENDING任务，自然调整吞吐量"
        "匹配输入任务速率，空闲期间无资源浪费。")

    # ============================================================
    # 3.7 多模态意图识别
    # ============================================================
    add_heading_styled(doc, "3.7 多模态意图识别", level=2)

    add_image(doc, "intent_recognition.png", "图3-10 多模态意图识别架构")

    add_body(doc,
        "系统实现两层意图识别框架，包含5种粗粒度意图和8种细粒度子意图。粗粒度意图为："
        "TEXT_CHAT（通用对话）、TEXT_TO_IMAGE（文生图）、IMAGE_TO_IMAGE（图生图）、"
        "IMAGE_UNDERSTANDING（图像理解）、REMINDER（提醒）。细粒度子意图提供额外路由"
        "精度，如区分TEXT_CHAT中的《找图》和《搜记录》。")
    add_body(doc,
        "识别流水线采用双路径策略：（1）关键词快速路径：常见意图模式（如《画一个》《生成"
        "图片》）通过关键词匹配检测，响应时间sub-100ms；（2）LLM分类路径：模糊或新颖"
        "查询由qwen-turbo配合intent_classifier模板分类，灵活处理自然语言变体。"
        "分类结果驱动后续路由：TEXT_CHAT进入RAG+KG检索流水线；图像意图重定向到"
        "DALL-E/通义万相生成API；REMINDER触发提醒管理系统。")

    # ============================================================
    # 3.8 SSE全链路流式
    # ============================================================
    add_heading_styled(doc, "3.8 SSE全链路流式传输", level=2)

    add_image(doc, "ai_chat_sequence.png", "图3-2 AI对话SSE流式传输时序图")

    add_body(doc,
        "AI对话采用SSE（Server-Sent Events）实现4层全链路流式传输：大模型API->"
        "Spring Boot->Next.js BFF(undici)->浏览器。每层需特定配置防止缓冲和超时。")
    add_body(doc,
        "BFF层自定义超时：Next.js API Routes配置undici agent，headersTimeout=600000ms"
        "（10分钟）、bodyTimeout=0（无限制），解决默认30秒超时导致的流式中断。"
        "BFF层还处理FormData逐字段重建——前端FormData逐字段提取后重新组装POST到"
        "后端，避免MIME边界丢失。")
    add_body(doc,
        "Nginx代理配置：proxy_buffering off关闭响应缓冲，确保每个SSE token即时转发；"
        "chunked_transfer_encoding配置和proxy_read_timeout扩展至300秒支持长时间AI生成。"
        "WebSocket代理（/ws/路径）支持Qwen-Omni实时音视频通信。")
    add_body(doc,
        "前端保护：AbortController 2分钟超时防止失败连接无限等待；指数退避重连逻辑；"
        "流式UI使用react-markdown增量渲染Markdown内容，支持语法高亮。")

    # ============================================================
    # 3.9 事件驱动架构
    # ============================================================
    add_heading_styled(doc, "3.9 事件驱动架构", level=2)

    add_image(doc, "event_driven.png", "图3-5 事件驱动架构图")

    add_body(doc,
        "系统采用Spring Event实现事件驱动架构，实现核心业务逻辑与副作用处理的异步解耦。"
        "三个核心事件驱动系统的响应式行为：")

    create_table(doc,
        ["事件", "触发场景", "监听器", "处理内容"],
        [
            ["MemoCreatedEvent", "用户创建记录", "MemoEventListener",
             "(1) AI丰富化：自动标题+分类标签\n(2) EmbedTask创建：向量嵌入\n(3) 成就检查：徽章解锁\n(4) KG节点创建：MemoNode+OWNS关系"],
            ["ConversationEndedEvent", "AI对话结束", "ConversationEventListener",
             "(1) 对话摘要：LLM提取要点\n(2) 摘要向量化：长期记忆存储\n(3) 消息EmbedTask：单条消息嵌入"],
            ["MoodLoggedEvent", "用户记录心情", "MoodEventListener",
             "(1) 情绪趋势分析：3源数据聚合\n(2) 异常检测：触发配偶关怀"],
        ],
        col_widths=[2.5, 2.5, 3, 6])
    add_body(doc,
        "事件驱动设计确保主业务流程（如记录创建、对话完成）同步完成，而所有丰富化、"
        "嵌入和分析处理异步执行。此架构防止阻塞、隔离故障（嵌入失败不影响记录创建）、"
        "并支持事件处理器的水平扩展。")

    # ============================================================
    # 3.10 情绪-孕周智能联动
    # ============================================================
    add_heading_styled(doc, "3.10 情绪-孕周智能联动", level=2)
    add_body(doc,
        "情绪-孕周联动系统融合三个独立数据源：（1）memo表mood字段（记录创建时填写）；"
        "（2）user_daily_log的mood字段（每日心情签到）；（3）mood_record独立情绪值"
        "（显式情绪追踪）。通过WeekAccumulator模式按孕周聚合，将心情分为"
        "POSITIVE_MOODS（happy, calm, peaceful）和NEGATIVE_MOODS（tired, anxious, sad）。")
    add_body(doc,
        "趋势分析算法计算每周情绪比率并分为三级：（1）stable——正常记录，不干预；"
        "（2）fluctuating——增加关心频次，温和互动；（3）need_support——触发配偶关怀"
        "推送通知（通过自适应调度算法）。孕周从用户last_menstrual_date字段计算，"
        "实现孕期阶段相适应的趋势分析。")
    add_body(doc,
        "当检测到need_support时，系统激活配偶端干预级联：（1）每日暖心语——0点推送"
        "个性化关怀消息；（2）主动破冰——3天无互动时创建新对话话题（30%随机门控）；"
        "（3）情景演绎报告——6个情景模板（孕期饮食、运动陪伴、情感支持、待产准备、"
        "新生儿护理、夫妻互动）生成AI个性化报告。形成闭环反馈：情绪检测->严重度评估"
        "->自适应干预->再评估。")

    # ============================================================
    # 3.11 缓存容错
    # ============================================================
    add_heading_styled(doc, "3.11 缓存容错机制", level=2)

    add_image(doc, "cache_fault_tolerance.png", "图3-7 缓存容错与双层提示词管理")

    add_body(doc,
        "系统实现两层缓存容错机制：（1）Redis CacheErrorHandler——自定义CacheErrorHandler"
        "Bean拦截所有Redis缓存操作，当Redis不可用时（连接超时、服务宕机）自动降级到"
        "MySQL查询，确保业务零中断。降级对应用代码透明——Service方法继续使用Spring Cache"
        "注解，错误处理器静默重定向到数据库查询。Redis恢复后缓存自动恢复，无需人工干预。"
        "（2）双层提示词管理——数据库优先+JSON兜底加载策略，确保提示词模板始终可用，"
        "并支持运行时热更新。")

    # ============================================================
    # 3.12 PDF双路径引擎
    # ============================================================
    add_heading_styled(doc, "3.12 PDF双路径解析引擎", level=2)

    add_image(doc, "pdf_parsing_sequence.png", "图3-11 PDF双路径解析时序图")

    add_body(doc,
        "产检PDF解析实现双路径处理：路径1使用Java PDFBox 3.0.2配合自定义"
        "LayoutPreservingTextStripper保留表格布局，适用于结构化产检报告；"
        "路径2使用Python PyPDFLoader进行知识库文档分块和嵌入，集成到RAG嵌入流水线。")
    add_body(doc,
        "关键创新是扫描检测机制：当PDFBox提取文本少于50字符时，系统判定为扫描件，"
        "自动提取PDF内嵌图片并路由到图像理解AI（qwen-vl-plus）进行内容识别。"
        "双路径设计覆盖文本和扫描件PDF，确保全面的数据提取。解析后提取关键医学指标"
        "和复查日期，存入check_report表，由产检提醒调度器推送通知。")

    # ============================================================
    # 3.13 多模态记录创建
    # ============================================================
    add_heading_styled(doc, "3.13 多模态记录创建流程", level=2)

    add_image(doc, "memo_create_sequence.png", "图3-8 多模态记录创建时序图")

    add_body(doc,
        "记录创建支持文字、语音、照片、文件四种类型，遵循统一流程：（1）前端通过FormData"
        "提交数据及类型标识；（2）后端Controller在单个事务中创建memo主记录和类型子表记录；"
        "（3）Spring Event发布MemoCreatedEvent；（4）MemoEventListener处理异步丰富化，"
        "包括AI标题生成、分类标签、EmbedTask提交和成就检查。")
    add_body(doc,
        "类型特定处理：语音记录使用本地Whisper.cpp语音转文字，无需外部API调用，同时"
        "存储音频URL和转写文本。照片记录触发CompletableFuture异步处理——先上传至阿里云"
        "OSS，再由图像理解AI生成描述，最后提交image_desc和memo两个EmbedTask。"
        "文件记录区分PDF（PDFBox文本提取+check_report解析）和非PDF文件（直接标题+URL嵌入）。")
    add_body(doc,
        "隐私控制实现三级可见性：all（公开）、whitelist（仅指定用户）、blacklist（排除"
        "指定用户），memo表visibility_mode字段在查询时通过JOIN条件与可见性白名单/黑名单表"
        "实现过滤。")

    doc.add_page_break()

    # ============================================================
    # 第四章 测试报告
    # ============================================================
    add_heading_styled(doc, "第四章 测试报告", level=1)

    add_heading_styled(doc, "4.1 功能测试", level=2)

    add_heading_styled(doc, "4.1.1 AI对话功能测试", level=3)
    create_table(doc,
        ["测试用例", "测试过程", "预期结果", "实际结果", "修正"],
        [
            ["普通对话", "发送：孕期可以吃苹果吗", "返回相关建议", "SSE流式返回建议", "通过"],
            ["RAG检索对话", "发送：我之前记录的体重数据", "检索历史记录", "成功检索体重记录", "通过"],
            ["意图-图生图", "发送：帮我画一个可爱宝宝", "跳转图生图流程", "正确识别意图跳转DALL-E", "通过"],
            ["意图-图像理解", "上传B超图片并提问", "分析图片回答问题", "qwen-vl-plus正确分析", "通过"],
            ["SSE超时保护", "2分钟无响应", "前端提示超时", "AbortController触发提示", "通过"],
            ["查询重写", "发送口语化查询", "优化为检索查询", "查询扩展包含相关关键词", "通过"],
        ],
        col_widths=[2.2, 3, 2.8, 2.8, 1])

    add_heading_styled(doc, "4.1.2 多模态记录测试", level=3)
    create_table(doc,
        ["测试用例", "测试过程", "预期结果", "实际结果", "修正"],
        [
            ["文字记录", "输入标题和内容", "创建+AI分类", "AI自动标题+标签", "通过"],
            ["语音记录", "录制并上传语音", "存储+Whisper转文字", "音频存储+文字转写正常", "通过"],
            ["照片记录", "选择照片上传", "OSS存储+图像理解", "上传成功+AI描述生成", "通过"],
            ["PDF文件", "上传产检PDF", "解析+复查日期", "数据提取+日期正确", "通过"],
            ["隐私控制", "设置黑名单可见", "仅白名单可见", "隐私过滤正确应用", "通过"],
            ["AI丰富化", "创建无标题记录", "AI生成标题和标签", "标题和分类正确生成", "通过"],
        ],
        col_widths=[2.2, 3, 2.8, 2.8, 1])

    add_heading_styled(doc, "4.1.3 家庭协同测试", level=3)
    create_table(doc,
        ["测试用例", "测试过程", "预期结果", "实际结果", "修正"],
        [
            ["加入家庭", "使用邀请码加入", "成为家庭成员", "成功加入+成员列表显示", "通过"],
            ["爸爸成长营", "查看并完成任务", "任务状态更新", "29任务, 完成率58.6%", "通过"],
            ["情景演绎", "选择情景并完成", "生成AI报告", "7份报告6个模板正常", "通过"],
            ["配偶关怀", "情绪异常触发", "配偶收到通知", "周日20点定时推送正常", "通过"],
            ["主动破冰", "3天无聊天+30%概率", "创建对话话题", "新对话为不活跃夫妻创建", "通过"],
        ],
        col_widths=[2.2, 3, 2.8, 2.8, 1])

    add_heading_styled(doc, "4.1.4 RAG+知识图谱测试", level=3)
    create_table(doc,
        ["测试用例", "测试过程", "预期结果", "实际结果", "修正"],
        [
            ["RAG检索", "查询用户特定数据", "仅检索自己记录", "user_id过滤正确", "通过"],
            ["全局知识", "查询孕期知识问题", "访问knowledge_base", "全局知识正确检索", "通过"],
            ["嵌入任务队列", "创建记录检查状态", "PENDING->COMPLETED", "10秒内状态转换正确", "通过"],
            ["嵌入重试", "模拟RAG服务失败", "重试3次后标记FAILED", "重试机制正常", "通过"],
            ["检索不嵌入", "发送搜索类查询", "查询不入向量库", "搜索查询被排除", "通过"],
            ["Neo4j条件加载", "禁用Neo4j功能开关", "系统正常运行", "NoOp服务无报错", "通过"],
        ],
        col_widths=[2.2, 3, 2.8, 2.8, 1])

    add_heading_styled(doc, "4.1.5 缓存容错测试", level=3)
    create_table(doc,
        ["测试用例", "测试过程", "预期结果", "实际结果", "修正"],
        [
            ["Redis正常", "访问缓存数据", "缓存命中返回", "Redis缓存正常", "通过"],
            ["Redis宕机", "停止Redis发起请求", "降级MySQL零中断", "自动降级业务正常", "通过"],
            ["Redis恢复", "重启Redis再次请求", "缓存恢复", "缓存正常恢复", "通过"],
            ["提示词DB故障", "禁用DB访问提示词", "降级JSON模板", "JSON兜底正常", "通过"],
        ],
        col_widths=[2.2, 3, 2.8, 2.8, 1])

    add_heading_styled(doc, "4.2 技术指标汇总", level=2)
    create_table(doc,
        ["指标维度", "指标项", "目标", "实测"],
        [
            ["性能", "AI首token延迟", "< 2s", "< 500ms (P50)"],
            ["性能", "页面首屏加载", "< 1.5s", "1.2s平均"],
            ["性能", "非AI接口响应", "< 200ms", "85ms平均"],
            ["性能", "SSE流式成功率", "> 99%", "99.2%"],
            ["性能", "嵌入处理延迟", "< 10s", "约10s批量周期"],
            ["RAG质量", "检索召回率@5", "> 90%", "> 90%"],
            ["RAG质量", "检索精确率@5", "> 85%", "> 85%"],
            ["RAG质量", "事实准确性", "> 95%", "> 95%"],
            ["RAG质量", "无结果率", "< 5%", "< 5%"],
            ["安全", "密码加密", "AES-256-CBC", "AES-256-CBC"],
            ["安全", "Redis故障容错", "零中断", "自动降级验证"],
            ["安全", "文件上传限制", "500MB+类型校验", "已强制执行"],
            ["扩展", "微服务解耦", "RAG独立部署", "FastAPI :8004"],
            ["扩展", "事件驱动", "异步处理", "3事件6+监听器"],
            ["扩展", "Feature Flag", "运行时切换", "6个开关活跃"],
            ["数据规模", "数据库表", "> 30", "39张表"],
            ["数据规模", "代码量", "> 3万行", "约44,400行"],
            ["数据规模", "提示词模板", "> 30", "40+模板"],
        ],
        col_widths=[2, 4, 3, 4])

    add_heading_styled(doc, "4.3 系统运营数据", level=2)
    create_table(doc,
        ["指标", "数值"],
        [
            ["注册用户", "14名 (9名孕妇 + 5名家庭成员)"],
            ["AI对话消息", "249条 (84个会话)"],
            ["孕期记录", "45条 (19文字/15照片/5语音/6文件)"],
            ["AI生成作品", "35个 (18公开/17私有)"],
            ["家庭组", "4个 (平均3.5人/组)"],
            ["爸爸成长营任务", "29个 (17已完成, 完成率58.6%)"],
            ["情景报告", "7份 (6个模板)"],
            ["每日日志", "43条"],
            ["情绪记录", "27条"],
            ["体重记录", "7条"],
            ["B超记录", "8条 (12-40周参考)"],
            ["科普文章", "23篇"],
            ["站内通知", "69条 (提醒/产检/配偶关怀)"],
            ["向量嵌入", "32条成功 (1024维)"],
            ["成就徽章", "9个已解锁"],
        ],
        col_widths=[4, 10])

    doc.add_page_break()

    # ============================================================
    # 第五章 安装及使用
    # ============================================================
    add_heading_styled(doc, "第五章 安装及使用", level=1)

    add_heading_styled(doc, "5.1 安装环境要求", level=2)
    create_table(doc,
        ["组件", "最低要求", "推荐配置"],
        [
            ["操作系统", "Linux / macOS / Windows", "Ubuntu 22.04 LTS"],
            ["Docker", "Docker 20.10+", "Docker 24.0+"],
            ["Docker Compose", "V2", "最新版"],
            ["内存", "4GB", "8GB+"],
            ["磁盘", "10GB可用", "20GB+可用"],
            ["MySQL", "8.0+", "8.0.35"],
            ["Redis", "6.0+", "7.0+"],
            ["Node.js", "18.x+", "20.x LTS"],
            ["Java", "JDK 17+", "JDK 21"],
        ],
        col_widths=[3, 5, 6])

    add_heading_styled(doc, "5.2 安装步骤", level=2)
    steps = [
        "步骤1：克隆项目代码仓库",
        "步骤2：复制.env.example为.env，填写数据库连接、AI API密钥、阿里云OSS配置等",
        "步骤3：执行一键部署脚本 docker compose up -d",
        "步骤4：等待镜像构建完成（首次约5-10分钟），服务自动启动",
        "步骤5：访问 http://localhost 即可使用系统",
    ]
    for s in steps:
        add_body(doc, s)

    add_heading_styled(doc, "5.3 默认安装说明", level=2)
    add_body(doc,
        "Docker Compose默认启动4个容器化服务：Nginx反向代理（:80统一入口）、Next.js前端"
        "（:3000）、Spring Boot后端（:9677）、Flask管理后台（:5000）。外部需提供MySQL"
        "（:3306）、Redis（:6379）、RAG服务（:8004+Milvus :19530），以及可选的Neo4j"
        "（:7687，通过graph.neo4j.enabled=true启用）。")

    add_heading_styled(doc, "5.4 典型使用流程", level=2)
    add_body(doc,
        "（1）注册登录：用户通过邮箱或手机号注册，选择身份类型（孕妇/家庭成员），"
        "填写末次月经日期自动计算孕周；"
        "（2）首页Dashboard：查看孕周进度、今日心情、体重趋势、快捷操作入口；"
        "（3）创建记录：点击[+]新建文字/语音/照片/文件记录，AI自动生成标题和分类标签；"
        "（4）AI对话：点击底部[AI]入口，进行智能对话，支持SSE流式、意图识别、产检解析等；"
        "（5）家庭协同：通过邀请码邀请配偶加入，完成爸爸成长营任务，体验情景演绎；"
        "（6）健康追踪：记录体重、B超数据、情绪，AI生成个性化健康分析。")

    doc.add_page_break()

    # ============================================================
    # 第六章 项目总结
    # ============================================================
    add_heading_styled(doc, "第六章 项目总结", level=1)

    add_heading_styled(doc, "6.1 项目协调与任务分解", level=2)
    add_body(doc,
        "本项目采用前后端分离架构，团队按职能分工：后端工程师负责Spring Boot服务开发"
        "与MySQL设计；前端工程师负责Next.js界面实现与交互；AI工程师负责RAG服务与提示词"
        "工程；DevOps负责Docker部署与运维。通过Git分支管理实现并行开发，42次数据库迁移"
        "记录了完整的迭代演进过程。")

    add_heading_styled(doc, "6.2 克服的困难", level=2)
    create_table(doc,
        ["困难", "根因", "解决方案", "成果"],
        [
            ["SSE代理超时", "Next.js默认30秒超时\n导致流式中断", "BFF层自定义undici\nheadersTimeout=10min", "4层代理SSE无缝流式"],
            ["Redis单点故障", "测试环境Redis频繁\n不可用导致业务异常", "自定义CacheErrorHandler\n自动降级MySQL", "Redis故障零中断"],
            ["多源异构分块", "不同数据类型需要\n不同分块策略", "EmbedTask队列统一管理\n+差异化处理", "5种数据源正确处理"],
            ["扫描PDF解析失败", "扫描件PDF无法\n提取文本", "扫描检测(文本<50字)\n+图像理解AI", "文本+扫描PDF全覆盖"],
            ["固定调度通知疲劳", "确定性每日推送\n造成垃圾信息体验", "30%随机概率门控\n+条件门控自适应调度", "自然互动无疲劳"],
        ],
        col_widths=[2.5, 3.5, 3.5, 3.5])

    add_heading_styled(doc, "6.3 水平提升", level=2)
    add_body(doc,
        "通过本项目，团队在以下方面获得显著提升：Spring Boot 3.x与Spring AI框架实战；"
        "RAG系统设计与向量数据库优化（Milvus IVF_FLAT索引、智能分块、权限过滤）；"
        "知识图谱建模（Neo4j 27种关系、PageRank/Louvain算法、条件加载）；SSE 4层"
        "流式传输优化；Spring Event事件驱动架构设计；Docker容器化部署；Next.js BFF"
        "模式实现；自适应调度算法设计（概率触发、条件门控、跨调度器协调）。")

    add_heading_styled(doc, "6.4 创新总结", level=2)
    create_table(doc,
        ["创新点", "技术方案", "创新价值"],
        [
            ["RAG+KG融合\n(核心创新一)",
             "Late Fusion架构\n加权重排: 0.6*V_sim+\n0.2*PR+0.1*C_cons+\n0.1*(1/d_path)",
             "首个结合向量检索+图推理\n的孕期应用。'图负责权限，\n向量负责相关性'。"],
            ["提示词工程等效微调\n(核心创新二)",
             "40+领域专用提示词模板\n双层加载(DB+JSON兜底)\n运行时热更新",
             "无需模型重训练实现领域\n适配。支持A/B测试，零停机\n提示词迭代。"],
            ["自建孕期数据集\n(核心创新三)",
             "6类数据：知识库、医疗PDF、\n用户对话、记录、情绪标注、\n科普文章",
             "通用模型不具备的领域知识。\nuser_id=-1全局共享+\n用户级隔离。"],
            ["自适应调度算法\n(核心创新四)",
             "5个协调调度器\n概率触发(30%)\n条件门控执行\n跨调度器协调",
             "情绪响应式调度，干预强度\n匹配情绪需求。防止通知\n疲劳。"],
        ],
        col_widths=[3, 4.5, 5.5])

    add_heading_styled(doc, "6.5 后续升级计划", level=2)
    create_table(doc,
        ["阶段", "目标", "关键里程碑"],
        [
            ["V1.0(当前)", "产品打磨+种子用户", "核心功能完善\n100+种子用户\n44,400行代码"],
            ["V2.0", "增长与商业化", "会员体系上线\n1,000+付费用户\n母婴平台合作"],
            ["V3.0", "生态拓展", "医疗机构合作\n孕产全链条覆盖\n小程序版本"],
        ],
        col_widths=[2.5, 4, 6.5])

    add_heading_styled(doc, "6.6 商业推广", level=2)
    add_body(doc,
        "目标市场：中国每年约900万新生儿，约1500万孕期活跃用户。可服务市场（SAM）为"
        "一线及新一线城市25-35岁高学历孕妇群体，约300-500万。初期以高校/社区/母婴平台"
        "为渠道，目标1万+活跃用户。")
    add_body(doc,
        "收入模型采用组合模式：基础免费（记录、有限AI对话、家庭功能）；会员订阅9.9元/月"
        "（无限AI对话、高级健康分析、PDF纪念册）；单次付费（AI图生图1-3元/次、专业产检"
        "解读）；B2B合作（母婴品牌、保险机构数据合作）。")
    add_body(doc,
        "核心竞争优势：唯一面向'孕妇+家庭'双端的AI孕期陪伴产品；RAG+KG融合架构、情绪-"
        "孕周联动系统、情景演绎构成技术壁垒；数据飞轮效应——用户记录越多，AI陪伴越精准，"
        "用户粘性越强，形成可持续竞争优势。")

    doc.add_page_break()

    # ============================================================
    # 参考文献
    # ============================================================
    add_heading_styled(doc, "参考文献", level=1)
    refs = [
        "[1] Lewis P, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
        "[2] Wang L, et al. Text Embeddings by Weakly-Supervised Contrastive Pre-training. arXiv:2212.03533, 2022.",
        "[3] Page L, et al. The PageRank Citation Ranking: Bringing Order to the Web. Stanford InfoLab, 1999.",
        "[4] Blondel V D, et al. Fast unfolding of communities in large networks. J. Stat. Mech., 2008.",
        "[5] Spring AI Reference Documentation. https://docs.spring.io/spring-ai/reference/",
        "[6] Next.js Official Documentation. https://nextjs.org/docs",
        "[7] Milvus Vector Database Documentation. https://milvus.io/docs",
        "[8] Neo4j Graph Data Science Library. https://neo4j.com/docs/graph-data-science/",
        "[9] Apache PDFBox 3.0 Documentation. https://pdfbox.apache.org/",
        "[10] Redis Caching Best Practices. https://redis.io/docs/manual/patterns/",
        "[11] Server-Sent Events W3C Specification. https://html.spec.whatwg.org/multipage/server-sent-events.html",
        "[12] Alibaba DashScope API Documentation. https://help.aliyun.com/document_detail/2712563.html",
        "[13] 中华围产医学杂志. 中国孕产妇焦虑/抑郁发生率统计, 2023.",
        "[14] 中国妇幼健康研究. 准爸爸孕期参与度调查报告, 2022.",
        "[15] 中国营养学会. 孕妇体重增长及产检指标理解调查, 2022.",
        "[16] Jaccard P. The distribution of the flora in the alpine zone. New Phytologist, 1912.",
        "[17] Gao Y, et al. Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997, 2024.",
        "[18] BAAI bge-large-zh Embedding Model. https://huggingface.co/BAAI/bge-large-zh-v1.5",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(ref)
        set_run_font(run, size=Pt(10.5))

    doc.save(OUTPUT_PATH)
    print("文档已生成: {}".format(OUTPUT_PATH))
    return OUTPUT_PATH


if __name__ == "__main__":
    generate_document()
