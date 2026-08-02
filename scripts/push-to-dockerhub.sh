#!/bin/bash
# QuantMind AI Docker Hub 打包上传脚本
# 使用前请先：docker login -u <你的用户名>

set -e

# 配置你的 Docker Hub 用户名和仓库名
DOCKERHUB_USERNAME="your-dockerhub-username"
IMAGE_PREFIX="${DOCKERHUB_USERNAME}/quantmind"
VERSION="latest"

echo "================================"
echo "  QuantMind Docker 镜像打包上传"
echo "================================"
echo ""

# 检查是否已登录 Docker Hub
if ! docker info | grep -q "Username"; then
    echo "⚠️  尚未登录 Docker Hub，请先执行："
    echo "    docker login -u ${DOCKERHUB_USERNAME}"
    exit 1
fi

echo "📦 构建后端镜像..."
docker build -t ${IMAGE_PREFIX}-backend:${VERSION} ./backend

echo "📦 构建前端镜像..."
docker build -t ${IMAGE_PREFIX}-frontend:${VERSION} ./frontend

echo "📦 构建 Nginx 镜像..."
docker build -t ${IMAGE_PREFIX}-nginx:${VERSION} ./nginx

echo ""
echo "🚀 推送到 Docker Hub..."
docker push ${IMAGE_PREFIX}-backend:${VERSION}
docker push ${IMAGE_PREFIX}-frontend:${VERSION}
docker push ${IMAGE_PREFIX}-nginx:${VERSION}

echo ""
echo "================================"
echo "  ✅ 镜像上传完成"
echo "================================"
echo ""
echo "  ${IMAGE_PREFIX}-backend:${VERSION}"
echo "  ${IMAGE_PREFIX}-frontend:${VERSION}"
echo "  ${IMAGE_PREFIX}-nginx:${VERSION}"
echo ""
echo "  拉取命令示例："
echo "  docker pull ${IMAGE_PREFIX}-backend:${VERSION}"
echo "================================"
