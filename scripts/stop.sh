#!/bin/bash
# QuantMind AI 停止脚本

echo "🛑 停止所有服务..."
docker compose down

echo "✅ 所有服务已停止"
