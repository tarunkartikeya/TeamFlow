# TEAMFLOW V3: Cloud VPS & Virtual Machine Deployment Guide

This guide covers production deployment of **TEAMFLOW V3** to any Linux Cloud VPS or Virtual Machine, including **AWS EC2**, **DigitalOcean Droplet**, **Linode**, **Hetzner**, or bare-metal servers running Ubuntu or Debian.

---

## 1. System Requirements

| Specification | Minimum | Recommended (Production) |
| :--- | :--- | :--- |
| **Operating System** | Ubuntu 22.04 / 24.04 LTS or Debian 12 | Ubuntu 24.04 LTS |
| **vCPU** | 2 vCPUs | 4 vCPUs |
| **RAM** | 4 GB | 8 GB |
| **Storage (SSD/NVMe)** | 25 GB | 50+ GB SSD |
| **Open Inbound Ports** | `22` (SSH), `80` (HTTP), `443` (HTTPS) | `22`, `80`, `443` |

---

## 2. Server Provisioning

### A. AWS EC2
1. Launch an EC2 instance:
   - **AMI**: Ubuntu Server 24.04 LTS (HVM), SSD Volume Type
   - **Instance Type**: `t3.medium` (2 vCPU, 4 GiB) or `t3.large` (2 vCPU, 8 GiB)
   - **Storage**: 30 GiB gp3
2. Configure **Security Group** Inbound rules:
   - **SSH**: Port `22` (Source: My IP or `0.0.0.0/0`)
   - **HTTP**: Port `80` (Source: `0.0.0.0/0`)
   - **HTTPS**: Port `443` (Source: `0.0.0.0/0`)
3. Allocate and associate an **Elastic IP** to your EC2 instance (prevents IP change on reboot).

### B. DigitalOcean Droplet
1. Create a Droplet:
   - **Distribution**: Ubuntu 24.04 x64
   - **Plan**: Basic Droplet -> Regular SSD (4 GB RAM / 2 CPUs / 80 GB SSD)
   - **Authentication**: SSH Keys
2. (Optional) Assign a **Reserved IP** to your Droplet.

### C. Linode / Akamai
1. Create a Linode:
   - **Image**: Ubuntu 24.04 LTS
   - **Plan**: Shared CPU Linode 4GB or Dedicated 4GB
   - **Region**: Closest to your users

---

## 3. One-Click Automated Deployment

Once connected to your VPS via SSH:

```bash
# 1. Connect to your server
ssh ubuntu@YOUR_SERVER_IP

# 2. Clone the repository
git clone https://github.com/your-org/TEAMFLOW_V3.git /opt/teamflow
cd /opt/teamflow

# 3. Run the automated deployment script
sudo ./scripts/deploy_vps.sh --seed
```

### What `deploy_vps.sh` does automatically:
1. **Installs System Dependencies**: Installs `curl`, `git`, `ufw`, Docker CE, and Docker Compose v2 if missing.
2. **Configures Firewall**: Opens ports `22`, `80`, and `443` via UFW.
3. **Generates Cryptographic Secrets**: Creates `.env.prod` with high-entropy random keys for `SECRET_KEY`, `MIGRATION_DB_PASSWORD`, and `DB_PASSWORD`.
4. **Builds Production Images**: Compiles the React frontend using a multi-stage Nginx build and prepares the Django Gunicorn backend.
5. **Initializes Database & RLS**: Runs migrations under the migration role and enforces Row-Level Security policies.
6. **Seeds Demonstration Data**: Seeds demo accounts and initial enterprise organizations (`--seed` flag).
7. **Installs Systemd Service**: Registers `teamflow.service` so containers automatically restart if the server reboots.

---

## 4. Custom Domain & DNS Setup

To attach your domain (e.g., `app.yourdomain.com`):

1. Open your DNS provider (Cloudflare, Route 53, Namecheap, GoDaddy).
2. Add an **A Record**:
   - **Host / Name**: `app` (or `@` for root domain)
   - **Value / Target**: `YOUR_SERVER_PUBLIC_IP`
   - **TTL**: Auto or 300 seconds
3. Update `ALLOWED_HOSTS` in `/opt/teamflow/.env.prod`:
   ```bash
   ALLOWED_HOSTS=app.yourdomain.com,YOUR_SERVER_PUBLIC_IP
   ```
4. Restart the backend:
   ```bash
   sudo docker compose -f docker-compose.prod.yml restart backend
   ```

---

## 5. Free Automated SSL/TLS (HTTPS) with Let's Encrypt

To secure your deployment with HTTPS:

```bash
# 1. Install Certbot
sudo apt-get update
sudo apt-get install -y certbot

# 2. Stop frontend container temporarily to free port 80 for verification
sudo docker compose -f /opt/teamflow/docker-compose.prod.yml stop frontend

# 3. Obtain certificate
sudo certbot certonly --standalone -d app.yourdomain.com --non-interactive --agree-tos -m admin@yourdomain.com

# 4. Mount certificates in Nginx and restart
sudo docker compose -f /opt/teamflow/docker-compose.prod.yml up -d frontend
```

---

## 6. Operations & Maintenance

### Check Service Health
```bash
# Container status
sudo docker compose -f /opt/teamflow/docker-compose.prod.yml ps

# Backend API health
curl -s http://localhost/health/ | jq
```

### View Live Logs
```bash
# View all services
sudo docker compose -f /opt/teamflow/docker-compose.prod.yml logs -f

# Specific service (e.g., Backend or Celery Worker)
sudo docker compose -f /opt/teamflow/docker-compose.prod.yml logs -f backend celery-worker
```

### Zero-Downtime Application Update
```bash
cd /opt/teamflow
git pull origin main
sudo docker compose -f docker-compose.prod.yml up -d --build
```

### Automated Database Backup
Create a daily PostgreSQL backup cron job:
```bash
sudo crontab -e
```
Add the following line (runs daily at 2:00 AM):
```cron
0 2 * * * docker exec teamflow-postgres-prod pg_dump -U teamflow_owner teamflow_db | gzip > /opt/backups/teamflow_$(date +\%F).sql.gz
```

---

## 7. Demo Credentials for Verification

Once deployed, open `http://YOUR_SERVER_IP` in your browser:

- **Superadmin**: `superadmin@teamflow.io` / `Password123!`
- **Acme Owner**: `owner@acme.com` / `Password123!`
- **Acme Admin**: `admin@acme.com` / `Password123!`
- **Nova Owner**: `owner@novasolutions.com` / `Password123!`
