#!/bin/bash
# ============================================================
# infrastructure/ec2/user-data.sh
# ============================================================
# EC2 User Data script for Ubuntu 22.04 LTS.
# This script runs automatically when the EC2 instance starts.
#
# It installs:
#   - Docker Engine
#   - Docker Compose plugin
#   - Git (to clone the project)
#   - AWS CLI v2
#
# Usage:
#   Paste this script into the "User data" field when launching
#   an EC2 instance. It runs as root automatically.
# ============================================================

set -euo pipefail

LOG_FILE="/var/log/user-data.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "====================================================="
echo " Student CRUD App – EC2 Setup Script"
echo " Started: $(date)"
echo "====================================================="

# ---- Update system packages --------------------------------
echo "[1/6] Updating system packages..."
apt-get update -y
apt-get upgrade -y

# ---- Install prerequisites ----------------------------------
echo "[2/6] Installing prerequisites..."
apt-get install -y \
  ca-certificates \
  curl \
  gnupg \
  lsb-release \
  git \
  unzip \
  htop \
  nano

# ---- Install Docker Engine ----------------------------------
echo "[3/6] Installing Docker Engine..."

# Add Docker's official GPG key
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

# Set up the Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" \
  | tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
apt-get update -y
apt-get install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin

# ---- Start and enable Docker --------------------------------
systemctl start docker
systemctl enable docker

# ---- Add ubuntu user to docker group ------------------------
usermod -aG docker ubuntu

echo "[4/6] Docker installed: $(docker --version)"
echo "[4/6] Docker Compose: $(docker compose version)"

# ---- Install AWS CLI v2 -------------------------------------
echo "[5/6] Installing AWS CLI..."
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
unzip -q /tmp/awscliv2.zip -d /tmp/
/tmp/aws/install
rm -rf /tmp/aws /tmp/awscliv2.zip
echo "[5/6] AWS CLI: $(aws --version)"

# ---- Clone or pull the application --------------------------
echo "[6/6] Setting up application directory..."
APP_DIR="/home/ubuntu/student-crud-app"

# Option A: Clone from Git (replace with your repo URL)
# git clone https://github.com/YOUR_USERNAME/student-crud-app.git "$APP_DIR"

# Option B: Create the directory and let the user upload the files
mkdir -p "$APP_DIR/data"
chown -R ubuntu:ubuntu "$APP_DIR"

echo "====================================================="
echo " Setup complete!"
echo " Next steps (run as ubuntu user):"
echo "   cd $APP_DIR"
echo "   docker compose up -d --build"
echo " Access the app at: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):8000"
echo " Finished: $(date)"
echo "====================================================="
