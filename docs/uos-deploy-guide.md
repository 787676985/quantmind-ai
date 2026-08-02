# QuantMind AI - UOS 本地部署指南

本指南适用于统信操作系统（UOS V20/V25），基于 Debian 的国产 Linux 系统。

---

## 前置条件

| 项目 | 最低要求 | 推荐 |
|------|---------|------|
| CPU | 2 核 | 4 核+ |
| 内存 | 4 GB | 8 GB+ |
| 磁盘 | 10 GB | 20 GB+ |
| 系统 | UOS V20 (x86_64) | UOS V25 (x86_64/arm64) |

**需要root/sudo权限**安装 Docker。

---

## 一键部署（推荐）

### 步骤 1：进入项目目录

```bash
cd /path/to/stock
```

### 步骤 2：运行部署脚本

```bash
# 使用默认密码 admin123
chmod +x scripts/deploy-uos.sh
./scripts/deploy-uos.sh

# 或指定自定义密码
./scripts/deploy-uos.sh "YourCustomPass123"
```

脚本会自动完成以下操作：
1. 检测 UOS 系统版本
2. 安装 Docker 和 Docker Compose（如未安装）
3. 配置国内 Docker 镜像加速
4. 生成管理员密码哈希和 JWT 密钥
5. 构建并启动所有 Docker 容器
6. 等待服务就绪
7. 执行数据库迁移

### 步骤 3：访问系统

部署完成后，在浏览器中打开：

| 服务 | 地址 | 凭据 |
|------|------|------|
| 前端界面 | `http://<IP>:8088` | admin / admin123 |
| 后端 API | `http://<IP>:8000/api/v1/health` | - |
| Flower 监控 | `http://<IP>:5555` | admin / flower_admin_2026 |

> 如果在本机访问，IP 为 `localhost`。如果从其他设备访问，使用 `hostname -I` 查看 IP。

---

## 手动部署

如果一键脚本失败，可以按以下步骤手动操作。

### 1. 安装 Docker

```bash
# 更新系统
sudo apt-get update

# 安装依赖
sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release

# 添加 Docker GPG 密钥（阿里云镜像）
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://mirrors.aliyun.com/docker-ce/linux/debian/gpg | \
    sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# 添加 Docker 仓库
# UOS V20 用 buster, V25 用 bookworm
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
    https://mirrors.aliyun.com/docker-ce/linux/debian $(lsb_release -cs) stable" | \
    sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 启动并设置开机自启
sudo systemctl enable docker
sudo systemctl start docker

# 将当前用户加入 docker 组（免 sudo）
sudo usermod -aG docker $USER
# 重新登录后生效
```

### 2. 配置 Docker 镜像加速

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json > /dev/null <<'EOF'
{
    "registry-mirrors": [
        "https://docker.1ms.run",
        "https://docker.xuanyuan.me"
    ],
    "log-driver": "json-file",
    "log-opts": {
        "max-size": "10m",
        "max-file": "3"
    }
}
EOF

sudo systemctl daemon-reload
sudo systemctl restart docker
```

### 3. 生成密钥

```bash
# 生成管理员密码哈希（密码: admin123）
python3 -c "
import hashlib, secrets
salt = secrets.token_hex(16)
dk = hashlib.pbkdf2_hmac('sha256', 'admin123'.encode(), salt.encode(), 100000)
print(f'pbkdf2_sha256\$100000\${salt}\${dk.hex()}')
"

# 生成 JWT 密钥
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

将输出的两个值填入 `.env` 文件：
```
JWT_SECRET=<上面生成的JWT密钥>
ADMIN_PASSWORD_HASH=<上面生成的密码哈希>
```

### 4. 构建并启动

```bash
cd /path/to/stock

# 构建并启动所有服务
docker compose up -d --build

# 等待服务就绪（约30秒）
docker compose ps

# 执行数据库迁移
docker compose exec backend alembic upgrade head
```

---

## 配置说明

### 必须配置的项目

编辑 `.env` 文件：

```bash
# Tushare Token（获取行情数据必需）
# 注册地址: https://tushare.pro/register.html
TUSHARE_TOKEN=你的TushareToken

# AI 分析开关（无 AI Key 时设为 false）
AI_ANALYSIS_ENABLED=false
```

### 可选配置

```bash
# 飞书通知（不需要可保持 false）
FEISHU_ENABLED=false
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook

# AI 渠道（通过前端"渠道管理"页面配置）
AI_DEFAULT_CHANNEL=AIHubmix
```

---

## 常用操作

### 服务管理

```bash
# 查看服务状态
docker compose ps

# 查看实时日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f backend
docker compose logs -f worker

# 停止所有服务
docker compose down

# 重启所有服务
docker compose restart

# 重新构建并启动
docker compose up -d --build
```

### 修改管理员密码

```bash
./scripts/change-password.sh "新密码"
```

### 数据库备份

```bash
./scripts/backup.sh
```

### 数据库恢复

```bash
./scripts/restore.sh ./backups/quantmind_backup_YYYYMMDD_HHMMSS.sql.gz
```

---

## 常见问题

### Q1: Docker 构建缓慢/拉取镜像失败

**解决方案：** 确认已配置镜像加速：

```bash
cat /etc/docker/daemon.json
# 应包含 registry-mirrors 配置
```

如果仍失败，手动拉取基础镜像：

```bash
docker pull python:3.11-slim
docker pull node:18-alpine
docker pull nginx:alpine
docker pull postgres:16-alpine
docker pull redis:7-alpine
```

### Q2: 端口被占用

```bash
# 检查端口占用
sudo lsof -i :8088
sudo lsof -i :8000
sudo lsof -i :5432

# 修改 .env 或 docker-compose.yml 中的端口映射
```

### Q3: 后端服务启动失败

```bash
# 查看后端日志
docker compose logs backend

# 常见原因：
# 1. 数据库未就绪 - 等待几秒后重启
# 2. .env 配置错误 - 检查 DATABASE_URL 和 REDIS_URL
# 3. 密码包含特殊字符 - 确保密码中的 @ 等字符已正确转义
```

### Q4: 前端页面空白/无法访问 API

```bash
# 检查前端容器日志
docker compose logs frontend

# 检查后端是否可达
curl http://localhost:8000/api/v1/health

# 如果从其他设备访问，确保防火墙放行端口
sudo ufw allow 8088/tcp
sudo ufw allow 8000/tcp
```

### Q5: npm install 失败（构建阶段）

前端 Dockerfile 已配置使用淘宝 npm 镜像。如果仍失败：

```bash
# 手动构建前端
cd frontend
npm install --registry https://registry.npmmirror.com
npm run build

# 然后重新运行 docker compose
```

### Q6: UOS V20 (arm64) 架构问题

如果是 ARM 架构的 UOS：

```bash
# 确认架构
uname -m
# aarch64 = ARM64
# x86_64 = Intel/AMD

# Docker 镜像会自动选择对应架构
# 如果某个镜像不支持 ARM，可能需要更换基础镜像
```

### Q7: Docker 权限问题

```bash
# 如果提示 permission denied
sudo usermod -aG docker $USER
# 然后重新登录或执行:
newgrp docker
```

---

## 服务架构

```
                    ┌─────────────────────────────────────────┐
                    │              UOS 主机                     │
                    │                                         │
  浏览器 ──────────►│  ┌─────────┐    ┌──────────┐           │
  :8088             │  │ Frontend │───►│ Backend  │           │
                    │  │ (Nginx)  │    │ (FastAPI)│           │
                    │  └─────────┘    └────┬─────┘           │
                    │                      │                  │
                    │  ┌─────────┐    ┌────▼─────┐           │
                    │  │  Worker  │    │PostgreSQL│           │
                    │  │ (Celery) │    │   :5432  │           │
                    │  └────┬─────┘    └──────────┘           │
                    │       │           ┌──────────┐           │
                    │  ┌────▼─────┐     │  Redis   │           │
                    │  │   Beat   │     │  :6379   │           │
                    │  └──────────┘     └──────────┘           │
                    │                                         │
                    │  ┌──────────┐                            │
                    │  │  Flower  │  (任务监控)                 │
                    │  │  :5555   │                            │
                    │  └──────────┘                            │
                    └─────────────────────────────────────────┘
```

---

## 卸载

```bash
# 停止并删除所有容器、网络
docker compose down

# 删除数据卷（⚠️ 会删除所有数据）
docker compose down -v

# 删除镜像
docker rmi $(docker images | grep quantmind | awk '{print $3}')
```
