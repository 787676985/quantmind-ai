#!/bin/bash
set -euo pipefail
# QuantMind AI 更新脚本

echo "🔄 更新 QuantMind AI..."

# 拉取最新代码（如果是 Git 仓库）
if [ -d .git ]; then
    echo "📥 拉取最新代码..."
    git pull
fi

# 重新构建镜像
echo "🔨 重新构建 Docker 镜像..."
docker compose build

# 重启服务
echo "🔄 重启服务..."
docker compose down
docker compose up -d

echo "✅ 更新完成"
