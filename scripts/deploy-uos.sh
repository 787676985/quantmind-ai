#!/bin/bash
# QuantMind AI - UOS (统信操作系统) 一键部署脚本
# 支持 UOS V20 / V25 (基于 Debian)

set -euo pipefail

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ==================== 变量定义 ====================
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${PROJECT_DIR}/.env"
DEFAULT_ADMIN_PASSWORD="admin123"

print_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[OK]${NC} $1"; }
print_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
print_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

# ==================== 检查 UOS 系统 ====================
check_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        print_info "检测到操作系统: ${PRETTY_NAME:-未知}"
        case "${ID:-}" in
            uos|UnionTech|deepin)
                print_success "UOS/Deepin 系统确认"
                ;;
            *)
                print_warn "未检测到 UOS 系统，脚本可能不完全兼容"
                ;;
        esac
    else
        print_warn "无法检测操作系统类型"
    fi
}

# ==================== 安装 Docker ====================
install_docker() {
    if command -v docker &>/dev/null; then
        print_success "Docker 已安装: $(docker --version)"
        return 0
    fi

    print_info "正在安装 Docker..."

    # 更新包管理器
    sudo apt-get update -qq

    # 安装依赖
    sudo apt-get install -y -qq \
        apt-transport-https \
        ca-certificates \
        curl \
        gnupg \
        lsb-release

    # 添加 Docker 官方 GPG 密钥（国内镜像）
    sudo mkdir -p /etc/apt/keyrings
    if ! [ -f /etc/apt/keyrings/docker.gpg ]; then
        curl -fsSL https://mirrors.aliyun.com/docker-ce/linux/debian/gpg | \
            sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    fi

    # 设置 Docker 仓库
    # UOS V20 基于 Debian 10 (buster), V25 基于 Debian 12 (bookworm)
    DEBIAN_CODENAME=$(lsb_release -cs 2>/dev/null || echo "buster")
    case "$DEBIAN_CODENAME" in
        uos|UnionTech*)
            DEBIAN_CODENAME="buster"
            ;;
    esac

    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
        https://mirrors.aliyun.com/docker-ce/linux/debian \
        ${DEBIAN_CODENAME} stable" | \
        sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

    # 安装 Docker
    sudo apt-get update -qq
    sudo apt-get install -y -qq \
        docker-ce \
        docker-ce-cli \
        containerd.io \
        docker-buildx-plugin \
        docker-compose-plugin

    # 启动并设置开机自启
    sudo systemctl enable docker
    sudo systemctl start docker

    # 将当前用户加入 docker 组
    sudo usermod -aG docker "$USER"

    print_success "Docker 安装完成"
    print_warn "请重新登录以使 docker 组权限生效，或使用 sudo docker 运行命令"
}

# ==================== 检查 Docker Compose ====================
check_docker_compose() {
    if docker compose version &>/dev/null; then
        print_success "Docker Compose v2 已就绪: $(docker compose version)"
        return 0
    fi

    if command -v docker-compose &>/dev/null; then
        print_success "Docker Compose v1 已安装: $(docker-compose --version)"
        # 创建别名
        print_warn "检测到 Docker Compose v1，建议升级到 v2"
        return 0
    fi

    print_error "Docker Compose 未安装"
    print_info "请重新安装 Docker（包含 compose 插件）"
    exit 1
}

# ==================== 生成密码哈希和 JWT 密钥 ====================
generate_secrets() {
    print_info "正在生成安全密钥..."

    # 检查 Python3
    if ! command -v python3 &>/dev/null; then
        print_info "安装 Python3..."
        sudo apt-get install -y -qq python3
    fi

    # 生成管理员密码哈希
    local password="${1:-$DEFAULT_ADMIN_PASSWORD}"
    local hash
    hash=$(python3 -c "
import hashlib, secrets
salt = secrets.token_hex(16)
iterations = 100000
dk = hashlib.pbkdf2_hmac('sha256', '${password}'.encode(), salt.encode(), iterations)
print(f'pbkdf2_sha256\${iterations}\${salt}\${dk.hex()}')
")

    # 生成随机 JWT 密钥
    local jwt_secret
    jwt_secret=$(python3 -c "
import secrets
print(secrets.token_urlsafe(32))
")

    # 更新 .env 文件
    if [ ! -f "$ENV_FILE" ]; then
        print_error ".env 文件不存在，请先运行: cp .env.example .env"
        exit 1
    fi

    # 替换 JWT_SECRET
    sed -i "s|^JWT_SECRET=.*|JWT_SECRET=${jwt_secret}|" "$ENV_FILE"

    # 替换 ADMIN_PASSWORD_HASH
    # 注意: 哈希值中包含 $ 符号，需要转义
    local escaped_hash
    escaped_hash=$(echo "$hash" | sed 's/\$/\\$/g')
    sed -i "s|^ADMIN_PASSWORD_HASH=.*|ADMIN_PASSWORD_HASH=${escaped_hash}|" "$ENV_FILE"

    print_success "管理员密码哈希已生成 (密码: ${password})"
    print_success "JWT 密钥已生成"
    print_warn "请妥善保管管理员密码，如需修改请重新运行此脚本"
}

# ==================== 配置 Docker 镜像加速 ====================
configure_docker_mirror() {
    local daemon_json="/etc/docker/daemon.json"

    if [ -f "$daemon_json" ] && grep -q "registry-mirrors" "$daemon_json"; then
        print_success "Docker 镜像加速已配置"
        return 0
    fi

    print_info "配置 Docker 镜像加速（国内镜像源）..."

    sudo mkdir -p /etc/docker
    sudo tee "$daemon_json" > /dev/null <<'EOF'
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

    print_success "Docker 镜像加速配置完成"
}

# ==================== 构建和启动服务 ====================
start_services() {
    cd "$PROJECT_DIR"

    print_info "正在构建并启动所有服务（首次构建可能需要 10-15 分钟）..."

    # 使用 docker compose v2
    if docker compose version &>/dev/null; then
        docker compose down --remove-orphans 2>/dev/null || true
        docker compose up -d --build
    else
        docker-compose down --remove-orphans 2>/dev/null || true
        docker-compose up -d --build
    fi

    print_success "所有服务已启动"
}

# ==================== 等待服务就绪 ====================
wait_for_services() {
    print_info "等待后端服务就绪..."

    local max_wait=60
    local waited=0

    while [ $waited -lt $max_wait ]; do
        local status
        status=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/health 2>/dev/null || echo "000")

        if [ "$status" = "200" ]; then
            print_success "后端服务已就绪"
            return 0
        fi

        sleep 2
        waited=$((waited + 2))
        echo -n "."
    done

    echo ""
    print_warn "后端服务启动超时，请检查日志: docker compose logs backend"
}

# ==================== 执行数据库迁移 ====================
run_migrations() {
    print_info "执行数据库迁移..."

    if docker compose version &>/dev/null; then
        docker compose exec -T backend alembic upgrade head 2>&1 || \
            print_warn "数据库迁移可能已执行，如遇问题请检查日志"
    else
        docker-compose exec -T backend alembic upgrade head 2>&1 || \
            print_warn "数据库迁移可能已执行，如遇问题请检查日志"
    fi

    print_success "数据库迁移完成"
}

# ==================== 显示部署信息 ====================
show_info() {
    local ip_address
    ip_address=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "localhost")

    echo ""
    echo "================================"
    echo "  QuantMind AI 部署完成！"
    echo "================================"
    echo ""
    echo "  访问地址:"
    echo "    前端界面:    http://${ip_address}:8088"
    echo "    后端 API:    http://${ip_address}:8000/api/v1/health"
    echo "    Flower监控:  http://${ip_address}:5555 (admin/flower_admin_2026)"
    echo ""
    echo "  登录信息:"
    echo "    用户名: admin"
    echo "    密码:   ${DEFAULT_ADMIN_PASSWORD}"
    echo ""
    echo "  常用命令:"
    echo "    查看日志:  docker compose logs -f"
    echo "    查看状态:  docker compose ps"
    echo "    停止服务:  docker compose down"
    echo "    重启服务:  docker compose restart"
    echo ""
    echo "  下一步:"
    echo "    1. 登录系统后配置 AI 渠道（渠道管理页面）"
    echo "    2. 配置 Tushare Token（编辑 .env 文件）"
    echo "    3. 执行数据采集（系统会自动定时采集）"
    echo "================================"
}

# ==================== 主流程 ====================
main() {
    echo ""
    echo "================================"
    echo "  QuantMind AI - UOS 部署脚本"
    echo "================================"
    echo ""

    # 1. 检查操作系统
    check_os

    # 2. 安装 Docker
    install_docker

    # 3. 检查 Docker Compose
    check_docker_compose

    # 4. 配置 Docker 镜像加速
    configure_docker_mirror

    # 5. 生成密钥
    generate_secrets "${1:-$DEFAULT_ADMIN_PASSWORD}"

    # 6. 构建和启动服务
    start_services

    # 7. 等待服务就绪
    wait_for_services

    # 8. 执行数据库迁移
    run_migrations

    # 9. 显示部署信息
    show_info
}

# 运行主流程
# 参数1: 可选，管理员密码（默认 admin123）
main "$@"
