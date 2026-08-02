#!/bin/bash

# QuantMind AI - GitHub Upload Script for UOS/Linux
# 使用方法: chmod +x upload_to_github.sh && ./upload_to_github.sh

set -e

echo "========================================"
echo "  QuantMind AI - GitHub Upload Script"
echo "========================================"
echo ""

# 切换到脚本所在目录
cd "$(dirname "$0")"

# ---------- 步骤 1: 初始化 git 仓库 ----------
if [ -d ".git" ]; then
    echo "[1/5] .git 已存在，跳过初始化"
else
    echo "[1/5] 初始化 git 仓库..."
    git init
    echo "Done."
fi
echo ""

# ---------- 步骤 2: 配置 git 用户身份（如果未设置） ----------
echo "[2/5] 检查 git 用户身份..."
if ! git config user.email >/dev/null 2>&1; then
    # 默认使用 GitHub noreply 邮箱（GitHub 接受这种格式）
    git config user.email "787676985@users.noreply.github.com"
    git config user.name "achess"
    echo "已自动设置 git 身份:"
    echo "  user.email = 787676985@users.noreply.github.com"
    echo "  user.name  = achess"
else
    echo "使用已有 git 身份:"
    echo "  user.email = $(git config user.email)"
    echo "  user.name  = $(git config user.name)"
fi
echo ""

# ---------- 步骤 3: 添加文件 ----------
echo "[3/5] 添加文件 (遵循 .gitignore，不会上传 .env 等敏感文件)..."
git add -A
git status --short | head -5
echo "  ... (共 $(git status --short | wc -l) 个文件待提交)"
echo "Done."
echo ""

# ---------- 步骤 4: 创建初始提交 ----------
echo "[4/5] 创建初始提交..."
if git diff --cached --quiet && git rev-parse HEAD >/dev/null 2>&1; then
    echo "没有需要提交的内容（已提交过）"
elif git diff --cached --quiet; then
    # 已提交过但暂存区为空：补一个空提交确保 HEAD 存在
    git commit --allow-empty -q -m "Initial commit: QuantMind AI"
    echo "已提交（空提交）"
else
    git commit -m "Initial commit: QuantMind AI - A股量化交易辅助系统

- Backend: FastAPI + PostgreSQL + Redis + Celery
- Frontend: Vue 3 + Vite + Element Plus
- Strategy Engine: 多因子策略、MA/MACD/量价突破/资金流/板块轮动
- AI Analysis: 市场总览、个股分析、持仓诊断、股票推荐、风险预警
- Notification: 飞书 Webhook 通知
- Deploy: Docker Compose + Nginx"
    echo "Done."
fi

# 提交后确保分支名为 main
CURRENT_BRANCH=$(git symbolic-ref --short HEAD 2>/dev/null || echo "")
if [ -z "$CURRENT_BRANCH" ]; then
    echo "HEAD 不存在，尝试 checkout -b main"
    git checkout -b main
elif [ "$CURRENT_BRANCH" != "main" ]; then
    git branch -M main
fi
echo "当前分支: $(git symbolic-ref --short HEAD)"
echo ""

# ---------- 步骤 5: 关联远程并推送 ----------
echo "[5/5] 关联远程仓库并推送..."
git remote remove origin 2>/dev/null || true
git remote add origin https://github.com/787676985/quantmind-ai.git
echo "remote: $(git remote get-url origin)"
echo ""
git push -u origin main
echo ""

echo "========================================"
echo "  上传完成!"
echo "  仓库地址: https://github.com/787676985/quantmind-ai"
echo "========================================"
echo ""
echo "推送成功后可以删除此脚本: rm upload_to_github.sh"
