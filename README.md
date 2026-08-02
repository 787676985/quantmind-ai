
# QuantMind AI

个人A股量化交易辅助系统

## 项目概述

QuantMind AI 是一个运行在 Docker 环境中的 AI 量化交易辅助系统，专为极空间 NAS Z4 Pro 等低功耗设备设计。

### 硬件环境

- CPU: Intel N97 (x86_64)
- 内存: 32GB (Docker 可使用 8GB)

### 核心功能

1. 全球市场分析
2. A股行情分析
3. 热点题材分析
4. 自选股分析
5. AI股票评分
6. 做T辅助建议
7. 每日盘前策略
8. 盘中异动提醒
9. 收盘复盘
10. 飞书Webhook通知

**注意：本系统仅提供辅助分析，禁止自动交易。**

## 技术栈

### 后端

- Python 3.11
- FastAPI
- PostgreSQL
- Redis
- Celery

### 前端

- Vue 3
- Vite
- Element Plus

### 部署

- Docker Compose
- Nginx

## 项目结构

```
QuantMind/
├── frontend/          # 前端项目
├── backend/           # 后端项目
│   └── app/
│       ├── api/       # 接口层
│       ├── core/      # 核心配置
│       ├── database/  # 数据库
│       ├── models/    # ORM模型
│       ├── schemas/   # 数据结构
│       ├── market/    # 行情数据
│       ├── strategy/  # 策略系统
│       ├── ai/        # AI系统
│       ├── notification/  # 通知系统
│       ├── scheduler/ # 任务调度
│       ├── utils/     # 工具
│       └── tests/     # 测试
├── worker/            # Celery worker
├── nginx/             # Nginx配置
├── docs/              # 文档目录
├── scripts/           # 脚本目录
├── docker/            # Docker相关
├── .env.example       # 环境变量示例
├── docker-compose.yml
└── README.md
```

## 开发阶段

- [x] Phase 0: 项目初始化
- [x] Phase 1: 后端基础框架
- [x] Phase 2: 数据系统
- [x] Phase 3A: 策略引擎
- [x] Phase 3B: AI 分析模块
- [x] Phase 4A: 飞书通知模块
- [x] Phase 4B: 前端页面
- [x] Phase 5: Docker 部署 + NAS 上线
- [ ] Phase 6: 实盘交易接入（禁止自动交易）

## 快速开始

### 开发环境

1. 复制并配置环境变量：

```bash
cp .env.example .env
# 编辑 .env 文件，填写必要的配置项
```

2. 启动服务：

```bash
./scripts/start.sh
```

3. 访问服务：

- 前端 & API 入口: http://localhost:8088
- 后端 API 直接访问: http://localhost:8000/api/v1/health
- Flower 任务监控: http://localhost:5555

## 🚀 快速部署（Docker）

### 前置要求

- Docker 24+
- Docker Compose 2.20+
- 至少 4GB 可用内存（推荐 8GB）

### 一键部署

```bash
# 1. 克隆项目
git clone <your-repo-url> QuantMind
cd QuantMind

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的配置（Tushare Token、AI API Key、飞书 Webhook 等）

# 3. 一键启动
./scripts/start.sh
```

### 服务说明

| 服务 | 容器名 | 端口 | 内存限制 | 说明 |
|------|--------|------|----------|------|
| PostgreSQL | quantmind-postgres | 5432 | 1G | 主数据库 |
| Redis | quantmind-redis | 6379 | 512M | 缓存/消息队列 |
| Backend | quantmind-backend | 8000 | 1G / 2核 | FastAPI 后端 |
| Worker | quantmind-worker | - | 2G / 2核 | Celery 任务执行 |
| Beat | quantmind-beat | - | 256M | Celery 定时任务调度 |
| Flower | quantmind-flower | 5555 | 256M | Celery 监控界面 |
| Frontend | quantmind-frontend | 8088 | 128M | Nginx + Vue SPA |

### 常用脚本

```bash
# 启动
./scripts/start.sh

# 停止
./scripts/stop.sh

# 重启
./scripts/restart.sh

# 更新并重启
./scripts/update.sh

# 备份数据库
./scripts/backup.sh

# 恢复数据库
./scripts/restore.sh ./backups/quantmind_backup_YYYYMMDD_HHMMSS.sql.gz
```

## NAS 部署建议

### 极空间 Z4 Pro（N97 + 32G）

- 总内存 32GB，建议为 Docker 分配 8-12GB
- 使用 SSD 存储 PostgreSQL 数据卷以提升性能
- 开启容器自动重启策略（已配置 `restart: unless-stopped`）
- 定期执行 `./scripts/backup.sh` 备份数据库到外部存储

## 配置

所有配置通过环境变量设置，请勿硬编码。

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
# 编辑 .env 文件
```

## Docker Hub 镜像（可选）

项目已配置一键构建并推送镜像到 Docker Hub：

```bash
# 1. 登录 Docker Hub（建议使用 Access Token）
docker login -u <你的DockerHub用户名>

# 2. 修改 scripts/push-to-dockerhub.sh 中的 DOCKERHUB_USERNAME

# 3. 执行推送
bash scripts/push-to-dockerhub.sh
```

推送的镜像：
- `<用户名>/quantmind-backend:latest`
- `<用户名>/quantmind-frontend:latest`
- `<用户名>/quantmind-nginx:latest`

## 本地开发

### 后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

### 运行测试

```bash
cd backend
python -m pytest app/tests -v --tb=short
```

## 许可

MIT License

