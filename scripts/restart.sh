#!/bin/bash
set -euo pipefail
# QuantMind AI 重启脚本

echo "🔄 重启所有服务..."
docker compose down
docker compose up -d

echo "✅ 服务已重启"
