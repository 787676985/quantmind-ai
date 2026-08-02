#!/bin/bash
# QuantMind AI 一键启动脚本

set -e

echo "================================"
echo "  QuantMind AI 启动脚本"
echo "================================"

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，正在从 .env.example 复制..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，请编辑配置后重新运行"
    exit 1
fi

echo "📦 启动所有服务..."
docker compose up -d

echo ""
echo "⏳ 等待服务就绪..."

# 等待后端健康检查
for i in {1..30}; do
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/health 2>/dev/null || echo "000")
    if [ "$STATUS" = "200" ]; then
        echo "✅ 后端服务就绪 (http://localhost:8000)"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "⚠️  后端服务启动超时，请检查日志"
    fi
    sleep 2
done

# 等待数据库迁移
echo "🗄️  执行数据库迁移..."
docker compose exec -T backend alembic upgrade head 2>/dev/null || echo "⚠️  迁移失败，请手动执行"

echo ""
echo "================================"
echo "  🎉 QuantMind AI 已启动！"
echo "================================"
echo ""
echo "  前端界面:  http://localhost:8088"
echo "  后端 API:   http://localhost:8000/api/v1/health"
echo "  Flower:     http://localhost:5555"
echo ""
echo "  查看日志:  docker compose logs -f"
echo "  停止服务:  docker compose down"
echo "================================"
