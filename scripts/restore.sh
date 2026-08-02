#!/bin/bash
set -euo pipefail
# QuantMind AI 数据库恢复脚本

if [ -z "$1" ]; then
    echo "⚠️  请指定备份文件"
    echo "用法: ./scripts/restore.sh <备份文件路径>"
    exit 1
fi

BACKUP_FILE=$1

if [ ! -f "$BACKUP_FILE" ]; then
    echo "⚠️  备份文件不存在: $BACKUP_FILE"
    exit 1
fi

echo "🔄 恢复数据库..."

# 从 .env 读取数据库配置（安全解析）
set -a
. .env 2>/dev/null || true
set +a

# 解压（如果是 .gz 文件）
if [[ "$BACKUP_FILE" == *.gz ]]; then
    gunzip -c "$BACKUP_FILE" | docker compose exec -T postgres psql -U "$POSTGRES_USER" "$POSTGRES_DB"
else
    cat "$BACKUP_FILE" | docker compose exec -T postgres psql -U "$POSTGRES_USER" "$POSTGRES_DB"
fi

echo "✅ 数据库恢复完成"
