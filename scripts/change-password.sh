#!/bin/bash
# QuantMind AI - 修改管理员密码脚本
# 用法: ./scripts/change-password.sh <新密码>

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${PROJECT_DIR}/.env"

if [ -z "${1:-}" ]; then
    echo "用法: $0 <新密码>"
    echo "示例: $0 MyNewPass123"
    exit 1
fi

NEW_PASSWORD="$1"

if [ ! -f "$ENV_FILE" ]; then
    echo "[ERROR] .env 文件不存在"
    exit 1
fi

echo "[INFO] 正在生成新密码哈希..."

# 生成密码哈希
HASH=$(python3 -c "
import hashlib, secrets
salt = secrets.token_hex(16)
iterations = 100000
dk = hashlib.pbkdf2_hmac('sha256', '${NEW_PASSWORD}'.encode(), salt.encode(), iterations)
print(f'pbkdf2_sha256\${iterations}\${salt}\${dk.hex()}')
")

# 转义 $ 符号
ESCAPED_HASH=$(echo "$HASH" | sed 's/\$/\\$/g')

# 更新 .env
sed -i "s|^ADMIN_PASSWORD_HASH=.*|ADMIN_PASSWORD_HASH=${ESCAPED_HASH}|" "$ENV_FILE"

echo "[OK] 密码已更新，正在重启后端服务..."

cd "$PROJECT_DIR"
if docker compose version &>/dev/null; then
    docker compose restart backend
else
    docker-compose restart backend
fi

echo "[OK] 完成！新密码已生效。"
