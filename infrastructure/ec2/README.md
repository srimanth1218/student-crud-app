# Amazon EC2 – Deployment Guide

## What is Amazon EC2?

Amazon **Elastic Compute Cloud (EC2)** is a web service that provides resizable virtual server capacity in the AWS cloud. You rent a virtual machine (called an **instance**) and run your application on it, just like a physical server — but without buying hardware.

**Why use EC2?**
- Full control over the operating system and software stack.
- Simple to understand for beginners — it's just a Linux server.
- Good for single-instance demos and straightforward deployments.
- Pay only for what you use (per-second billing).

---

## Key Concepts

### Instance Type
The instance type determines the CPU, RAM, and network capacity. For this demo:

| Instance  | vCPU | RAM   | Use Case              |
|-----------|------|-------|-----------------------|
| `t3.micro`  | 2  | 1 GB  | Free Tier eligible, fine for demos |
| `t3.small`  | 2  | 2 GB  | Recommended for Docker |
| `t3.medium` | 2  | 4 GB  | More comfortable       |

### AMI (Amazon Machine Image)
An AMI is a snapshot of an operating system. Use **Ubuntu Server 22.04 LTS** (search for `ubuntu/images/hvm-ssd/ubuntu-jammy-22.04`).

### Key Pair
An SSH key pair lets you securely connect to your instance. AWS stores the public key; you download the private key (`.pem` file) once and keep it safe.

### Security Group
A virtual firewall that controls inbound and outbound traffic. You define rules specifying which IP addresses can reach which ports.

---

## Step-by-Step Deployment

### Step 1: Launch an EC2 Instance

1. Sign in to the **AWS Console** → EC2 → **Launch Instance**.
2. **Name:** `student-crud-app`
3. **AMI:** Ubuntu Server 22.04 LTS (64-bit x86)
4. **Instance type:** `t3.small` (or `t3.micro` for Free Tier)
5. **Key pair:** Create a new key pair → download the `.pem` file → save it safely.
6. **Security group:** Create a new security group with the following inbound rules:

   | Type        | Port | Source          | Why                       |
   |-------------|------|-----------------|---------------------------|
   | SSH         | 22   | Your IP only    | Secure admin access       |
   | Custom TCP  | 8000 | 0.0.0.0/0       | App port (for demo only)  |

   > ⚠️ **Security note:** Restrict SSH (port 22) to your own IP address. Use "My IP" in the console. Never open SSH to 0.0.0.0/0.

7. **User data (optional automation):** Paste the contents of `user-data.sh` into the "Advanced → User data" field. This auto-installs Docker when the instance launches.

8. **Storage:** 20 GB gp3 (default is fine).

9. Click **Launch Instance**.

---

### Step 2: Connect via SSH

After the instance is running:

```bash
# Fix key permissions (required on Linux/Mac)
chmod 400 /path/to/your-key.pem

# Connect (replace with your instance's Public IP)
ssh -i /path/to/your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

**Find your Public IP:** EC2 Console → Instances → select your instance → "Public IPv4 address".

---

### Step 3: Install Docker (if you didn't use user-data.sh)

```bash
# Update packages
sudo apt-get update -y && sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sh

# Add your user to the docker group (so you don't need sudo)
sudo usermod -aG docker ubuntu

# Log out and back in for the group change to take effect
exit
ssh -i /path/to/your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Verify
docker --version
docker compose version
```

---

### Step 4: Transfer and Run the Application

**Option A – Clone from GitHub (recommended):**
```bash
git clone https://github.com/YOUR_USERNAME/student-crud-app.git
cd student-crud-app
```

**Option B – Copy files with SCP (from your local machine):**
```bash
# Run this on YOUR LOCAL MACHINE, not on EC2
scp -i /path/to/your-key.pem -r ./student-crud-app ubuntu@YOUR_EC2_PUBLIC_IP:~/
```

**Option C – Pull Docker image from ECR (after pushing):**
```bash
# See infrastructure/ecr/README.md for ECR setup
docker pull YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```

---

### Step 5: Run the Application

```bash
cd ~/student-crud-app

# Start the application in the background
docker compose up -d --build

# View logs
docker compose logs -f

# Check status
docker compose ps
```

---

### Step 6: Access the Application

Open your browser and visit:

```
http://YOUR_EC2_PUBLIC_IP:8000
```

The Swagger API docs are at:

```
http://YOUR_EC2_PUBLIC_IP:8000/docs
```

---

### Step 7: Clean Up (Avoid Charges)

When the demo is finished:

```bash
# Stop and remove containers (keep data)
docker compose down

# Or stop and remove everything including volumes
docker compose down -v
```

To stop the EC2 instance:
- AWS Console → EC2 → Instances → select instance → **Instance State → Stop**

To permanently delete and stop billing:
- **Instance State → Terminate**

> ⚠️ Terminating an instance **permanently deletes** it and its local storage. Make sure you've saved any data you need.

---

## Common Issues

| Problem | Solution |
|---------|----------|
| SSH connection refused | Check security group – port 22 must allow your IP |
| App not reachable in browser | Check security group – port 8000 must be open |
| `docker: command not found` | Re-run the Docker installation steps |
| Data lost after restart | Use `docker compose down` (not `down -v`) to keep the volume |
| EC2 instance won't start | Check that you selected a supported AMI for your region |
