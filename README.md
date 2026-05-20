# 孕期宝 - 智能孕期陪伴系统

> 多模态情感记忆智能孕期陪伴系统

## 项目简介

孕期宝是一款面向准家庭的AI驱动的孕期陪伴Web应用，提供全面的孕期管理功能，包括多模态记录、AI智能对话、家庭协作和健康追踪。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Next.js 14 + React 18 + TypeScript + TailwindCSS |
| 后端 | Spring Boot 3.2.2 + Java 17 + MyBatis |
| AI服务 | Python FastAPI + LangChain + 通义千问 + GPT-4o + DALL-E |
| 向量数据库 | Milvus 2.6.4 (1024维 text-embedding-v3) |
| 图数据库 | Neo4j 5.x (4种节点类型 + 27种关系类型) |
| 缓存 | Redis 7.x |
| 数据库 | MySQL 8.0 (39张表) |
| 对象存储 | 阿里云OSS |
| 部署 | Docker Compose + PM2 + Nginx |

## 系统架构

```
+-------------------------------------------------------------+
|                         客户端层                             |
|  +-------------+  +-------------+  +-------------+           |
|  |   Web应用   |  |  小程序     |  |  管理后台   |           |
|  | (Next.js)  |  |  (规划中)   |  |   (Flask)  |           |
|  +------+------+  +------+------+  +------+------+           |
+---------+----------------+----------------+-----------------+
          |                |                |
          +----------------+----------------+
                           | HTTP/SSE
         +----------------+----------------+
         |                |                |
   +-----+-----+    +-----+-----+    +-----+-----+
   |  前端    |    |  后端     |    |   管理后台  |
   |  :3000   |    |  :9677    |    |  :5000     |
   +-----------+    +-----------+    +-----------+
                          |
         +----------------+----------------+
         |                |                |
   +-----+-----+    +-----+-----+    +-----+-----+
   |   MySQL   |    |   Redis   |    |  Milvus   |
   +-----------+    +-----------+    +-----+-----+
                                  |          |
                            +-----+-----+    |
                            |   Neo4j  |    |
                            +---------+    |
```

## 项目结构

```
yunqibao/
+-- frontend/               # Next.js前端应用
|   +-- app/              # App Router页面
|   |   +-- (app)/       # 用户页面（首页、记录、AI聊天等）
|   |   +-- (auth)/      # 认证页面（登录、注册、欢迎）
|   |   +-- admin/       # 管理后台页面
|   +-- lib/             # 工具函数和API客户端
|
+-- backend/               # Spring Boot后端
|   +-- src/main/
|       +-- java/com/anmory/yunji/
|       |   +-- controller/   # REST控制器
|       |   +-- service/     # 业务逻辑
|       |   +-- mapper/      # MyBatis映射器
|       |   +-- entity/      # 实体类
|       |   +-- event/       # Spring事件
|       |   +-- graph/       # 图数据库服务
|       |   +-- scheduler/   # 定时任务
|       +-- resources/
|           +-- mapper/      # MyBatis XML映射器
|           +-- py/          # Python RAG服务(FastAPI)
|           +-- sql/         # 数据库迁移脚本
|
+-- admin-app/             # Flask管理后台
|   +-- app.py             # 主应用
|   +-- config.py          # 配置文件
|
+-- docker-compose.yml     # Docker Compose配置
+-- ecosystem.config.js    # PM2进程管理
+-- nginx/                 # Nginx反向代理配置
```

## 环境准备

- JDK 17+
- Maven 3.8+
- Node.js 18+
- Python 3.10+
- MySQL 8.0
- Redis 7.x
- Milvus 2.6.4
- Neo4j 5.x

## 环境配置

复制 `.env.example` 到 `.env` 并配置：

```bash
cp .env.example .env
```

主要配置项：

```env
# 数据库
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=yunfu

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# AI模型
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.xty.app
DASHSCOPE_API_KEY=your_dashscope_key

# 阿里云OSS
OSS_ENDPOINT=https://oss-cn-beijing.aliyuncs.com
OSS_ACCESS_KEY_ID=your_key_id
OSS_ACCESS_KEY_SECRET=your_key_secret
OSS_BUCKET_NAME=your_bucket

# 邮件
MAIL_USERNAME=your_email
MAIL_PASSWORD=your授权码
```

## 快速启动

### 方式一：Docker Compose（推荐）

```bash
# 1. 配置环境
cp .env.example .env
# 编辑.env填入实际配置

# 2. 启动所有服务
docker compose up -d --build

# 3. 访问服务
# 前端：http://localhost:3000
# 后端API：http://localhost:9677
# 管理后台：http://localhost:5000
# Nginx入口：http://localhost:80
```

### 方式二：本地开发

**后端：**

```bash
cd backend

# 构建
mvn clean package -DskipTests

# 启动
java -jar target/yunqibao.jar --server.port=9677
```

**前端：**

```bash
cd frontend

# 安装依赖
npm install

# 开发模式
npm run dev
# 或生产模式
npm run build && npm start
```

**RAG服务：**

```bash
cd backend/src/main/resources/py

# 安装依赖
pip install -r requirements.txt

# 启动
python app.py
```

**PM2进程管理：**

```bash
# 安装PM2
npm install -g pm2

# 启动所有服务
pm2 start ecosystem.config.js

# 查看状态
pm2 status

# 保存进程列表（开机自启）
pm2 save
pm2 startup
```

## 数据库配置

### 创建数据库

```sql
CREATE DATABASE yunfu DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 执行迁移

数据库迁移脚本位于 `backend/src/main/resources/sql/`。按顺序执行：

```bash
mysql -u root -p yunfu < backend/src/main/resources/sql/db-all.sql
```

## 核心功能

### 1. RAG + 知识图谱融合

向量数据库与图数据库的Late Fusion检索：

- **向量检索**（Milvus）：1024维 text-embedding-v3 做语义相似度
- **图检索**（Neo4j）：PageRank节点排序 + Louvain社区检测
- **融合公式**：0.6 x 向量 + 0.2 x PageRank + 0.1 x 社区 + 0.1 x 路径长度

### 2. SSE流式输出

AI聊天使用SSE（Server-Sent Events）实现实时流式返回：

```
大模型 -> Spring Boot -> Next.js BFF -> 浏览器
```

- TTFT（首字延迟）< 500ms
- 连接成功率 > 99%

### 3. 事件驱动架构

Spring Event实现解耦，核心事件包括：

- **情绪记录事件**：自动检测异常情绪
- **产检提醒事件**：定时提醒
- **破冰事件**：主动发起温暖对话

### 4. 多模型智能路由

根据意图自动选择最优AI模型：

- 文字聊天 -> GPT-4o / 通义千问
- 图片生成 -> DALL-E / 万相
- 意图分类 -> 专用分类模型

## 测试账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | yunqi2026 | 管理员 |
| xiaomei | xiaomei123 | 孕期用户 |

## API文档

后端API基础URL：`http://localhost:9677`

主要接口：

| 接口 | 方法 | 描述 |
|------|------|------|
| `/api/user/register` | POST | 用户注册 |
| `/api/user/login` | POST | 用户登录 |
| `/api/ai/chat-stream` | POST | AI流式聊天（SSE） |
| `/api/memo/*` | * | 孕期记录增删改查 |
| `/api/family/*` | * | 家庭管理 |

## 常见问题

### Q1：启动时数据库连接失败？

检查 `.env` 中MySQL配置是否正确，确认数据库已创建且凭证有效。

### Q2：AI聊天返回500错误？

检查 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL` 配置，确认API代理服务可访问。

### Q3：前端页面空白？

清除浏览器缓存，检查控制台是否有静态资源加载错误。

### Q4：如何查看服务日志？

```bash
# PM2日志
pm2 logs

# Docker日志
docker compose logs -f
```

## 贡献指南

欢迎提交Issue和Pull Request。

## 许可证

本项目仅供学习交流使用。

---

**项目地址**：https://gitee.com/anmoryli/pregnancy-treasure
**在线演示**：https://yunqibao.weavecan.com/