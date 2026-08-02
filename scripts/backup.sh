#!/bin/bash
set -euo pipefail
# QuantMind AI 数据库备份脚本

BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/quantmind_backup_$DATE.sql"

# 创建备份目录
mkdir -p "$BACKUP_DIR"

echo "📦 开始备份数据库..."

# 从 .env 读取数据库配置（安全解析）
set -a
. .env 2>/dev/null || true
set +a

# 备份 PostgreSQL
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > "$BACKUP_FILE"

# 压缩
gzip "$BACKUP_FILE"

echo "✅ 备份完成: ${BACKUP_FILE}.gz"

# 保留最近 30 天备份，删除旧备份
find "$BACKUP_DIR" -name "*.gz" -mtime +30 -delete
