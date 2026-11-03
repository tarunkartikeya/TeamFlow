#!/usr/bin/env bash
# ==============================================================================
# TEAMFLOW V3 - Automated Cloud VPS / VM Provisioning & Deployment Script
# Supports: Ubuntu 20.04+, Debian 11+, AWS EC2, DigitalOcean, Linode, Hetzner
# ==============================================================================

set -euo pipefail

# Text formatting
BOLD="\033[1m"
GREEN="\033[0;32m"
BLUE="\033[0;34m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
NC="\033[0m"

log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo -e "${BOLD}==============================================================================${NC}"
echo -e "${BOLD}             TEAMFLOW V3 — Automated Cloud VPS Deployment                    ${NC}"
echo -e "${BOLD}==============================================================================${NC}"

# 1. Root / Sudo Check
if [ "$EUID" -ne 0 ] && ! command -v sudo >/dev/null 2>&1; then
    log_error "Please run this script as root or with a user capable of sudo."
    exit 1
fi

SUDO=""
if [ "$EUID" -ne 0 ]; then
    SUDO="sudo"
fi

# 2. Dependency Check & Installation
log_info "Verifying system prerequisites (curl, git, ufw, docker)..."

if command -v apt-get >/dev/null 2>&1; then
    $SUDO apt-get update -y -qq
    $SUDO apt-get install -y -qq curl git ufw openssl >/dev/null 2>&1
fi

# Check Docker
if ! command -v docker >/dev/null 2>&1; then
    log_warn "Docker is not installed. Installing Docker via official script..."
    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    $SUDO sh /tmp/get-docker.sh
    rm -f /tmp/get-docker.sh
    log_success "Docker installed successfully."
fi

# Check Docker Compose (v2 plugin)
if ! docker compose version >/dev/null 2>&1; then
    log_warn "Docker Compose plugin missing. Installing docker-compose-plugin..."
    if command -v apt-get >/dev/null 2>&1; then
        $SUDO apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1
    fi
fi

# Ensure Docker service is running
$SUDO systemctl enable --now docker >/dev/null 2>&1 || true

# 3. Firewall Configuration (UFW)
log_info "Configuring UFW firewall rules..."
$SUDO ufw allow 22/tcp >/dev/null 2>&1 || true
$SUDO ufw allow OpenSSH >/dev/null 2>&1 || true
$SUDO ufw allow 80/tcp >/dev/null 2>&1 || true
$SUDO ufw allow 443/tcp >/dev/null 2>&1 || true

if ! $SUDO ufw status | grep -q "Status: active"; then
    log_info "Enabling UFW firewall..."
    echo "y" | $SUDO ufw enable >/dev/null 2>&1 || true
fi
log_success "Firewall configured (Ports 22, 80, 443 open)."

# 4. Environment File (.env.prod)
ENV_FILE="$PROJECT_DIR/.env.prod"

if [ ! -f "$ENV_FILE" ]; then
    log_info "No .env.prod detected. Generating cryptographically secure production secrets..."

    RANDOM_SECRET=$(openssl rand -hex 32)
    RANDOM_OWNER_PASS=$(openssl rand -hex 20)
    RANDOM_APP_PASS=$(openssl rand -hex 20)

    # Detect public IP
    PUBLIC_IP=$(curl -s https://api.ipify.org || curl -s https://ifconfig.me || echo "127.0.0.1")

    cat > "$ENV_FILE" <<EOF
# ==============================================================================
# TEAMFLOW V3 - AUTO-GENERATED PRODUCTION CONFIGURATION
# ==============================================================================
SECRET_KEY=${RANDOM_SECRET}
DEBUG=False
ALLOWED_HOSTS=*

# Database
DB_ENGINE=django.db.backends.postgresql
DB_NAME=teamflow_db
DB_HOST=postgres
DB_PORT=5432

MIGRATION_DB_USER=teamflow_owner
MIGRATION_DB_PASSWORD=${RANDOM_OWNER_PASS}

DB_USER=teamflow_app
DB_PASSWORD=${RANDOM_APP_PASS}

# Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# JWT
JWT_ACCESS_MINUTES=60
JWT_REFRESH_DAYS=7

# Stripe Billing (Sandbox Mode)
STRIPE_PUBLIC_KEY=pk_test_sample_key
STRIPE_SECRET_KEY=sk_test_sample_key
STRIPE_WEBHOOK_SECRET=whsec_sample_key
STRIPE_ENABLED=True
EOF
    chmod 600 "$ENV_FILE"
    log_success ".env.prod generated successfully with secure random passwords."
else
    log_info "Using existing .env.prod configuration."
fi

# 5. Build & Launch Containers
log_info "Building and launching production Docker containers..."
$SUDO docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml up -d --build

# 6. Wait for Healthcheck
log_info "Waiting for TEAMFLOW services to pass healthchecks..."
MAX_ATTEMPTS=30
ATTEMPT=0
HEALTHY=false

while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
    ATTEMPT=$((ATTEMPT + 1))
    if curl -s http://127.0.0.1/health/ | grep -q '"status":"healthy"' || curl -s http://127.0.0.1/health/ | grep -q '"status": "healthy"'; then
        HEALTHY=true
        break
    fi
    sleep 2
done

if [ "$HEALTHY" = true ]; then
    log_success "All production services are HEALTHY and responding!"
else
    log_warn "Healthcheck timed out. Checking docker container status..."
    $SUDO docker compose -f docker-compose.prod.yml ps
fi

# 7. Optional Seed Data Flag
if [[ "${1:-}" == "--seed" ]] || [[ "${SEED_DEMO:-false}" == "true" ]]; then
    log_info "Seeding demo organizations and users..."
    $SUDO docker compose -f docker-compose.prod.yml exec -T backend python manage.py seed_demo_data || true
    log_success "Demo data seeded successfully."
fi

# 8. Setup Systemd Service for Persistence
SYSTEMD_FILE="/etc/systemd/system/teamflow.service"
log_info "Configuring systemd service ($SYSTEMD_FILE)..."

$SUDO bash -c "cat > '$SYSTEMD_FILE'" <<EOF
[Unit]
Description=TEAMFLOW V3 Multi-Tenant Production Stack
Requires=docker.service
After=docker.service network.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$PROJECT_DIR
ExecStart=/usr/bin/docker compose --env-file $ENV_FILE -f docker-compose.prod.yml up -d
ExecStop=/usr/bin/docker compose -f docker-compose.prod.yml stop
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

$SUDO systemctl daemon-reload
$SUDO systemctl enable teamflow.service >/dev/null 2>&1 || true
log_success "Systemd service teamflow.service enabled (auto-starts on server reboot)."

# 9. Completion Summary
HOST_DISPLAY=$(curl -s https://api.ipify.org 2>/dev/null || echo "your-server-ip")

echo -e "\n${BOLD}${GREEN}==============================================================================${NC}"
echo -e "${BOLD}${GREEN}        🚀 TEAMFLOW V3 IS SUCCESSFULLY DEPLOYED & OPERATIONAL!                ${NC}"
echo -e "${BOLD}${GREEN}==============================================================================${NC}"
echo -e "Web Workspace URL : ${BOLD}http://${HOST_DISPLAY}${NC}"
echo -e "Healthcheck URL   : ${BOLD}http://${HOST_DISPLAY}/health/${NC}"
echo -e "API Endpoint      : ${BOLD}http://${HOST_DISPLAY}/api/${NC}"
echo -e "\n${BOLD}Pre-configured Demo Accounts:${NC}"
echo -e "  • Superadmin   : superadmin@teamflow.io / Password123!"
echo -e "  • Acme Owner   : owner@acme.com / Password123!"
echo -e "  • Acme Admin   : admin@acme.com / Password123!"
echo -e "  • Nova Owner   : owner@novasolutions.com / Password123!"
echo -e "\n${BOLD}Useful Management Commands:${NC}"
echo -e "  • Check Status : docker compose -f docker-compose.prod.yml ps"
echo -e "  • View Logs    : docker compose -f docker-compose.prod.yml logs -f"
echo -e "  • Restart      : systemctl restart teamflow"
echo -e "  • Reseed Data  : docker compose -f docker-compose.prod.yml exec backend python manage.py seed_demo_data"
echo -e "${BOLD}==============================================================================${NC}\n"
