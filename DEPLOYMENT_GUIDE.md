# Deployment Guide – Student CRUD Application

This guide walks through every deployment option for the Student CRUD Application, from running it on your laptop to deploying it on Amazon EKS.

**Audience:** Beginners new to AWS and cloud computing.

---

## Table of Contents

- [Part 1: Local Deployment](#part-1-local-deployment)
- [Part 2: Docker Deployment](#part-2-docker-deployment)
- [Part 3: AWS EC2 Deployment](#part-3-aws-ec2-deployment)
- [Part 4: Optional AWS S3 Integration](#part-4-optional-aws-s3-integration)
- [Part 5: Amazon ECR](#part-5-amazon-ecr)
- [Part 6: Amazon EKS Deployment](#part-6-amazon-eks-deployment)

---

# Part 1: Local Deployment

## What we're doing
Running the FastAPI backend and serving the static frontend directly on your computer without any containers.

## Why
The fastest way to test the application, debug issues, and understand the code before containerising.

## Prerequisites
- Python 3.11 or newer
- pip

## Steps

### 1. Navigate to the project directory
```bash
cd student-crud-app
```
**Where to run:** Your local terminal / command prompt.
**Expected result:** You are inside the `student-crud-app` folder.

### 2. Create a Python virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```
**Why:** A virtual environment isolates project dependencies from your system Python.
**Expected result:** Your terminal prompt shows `(venv)`.

### 3. Install dependencies
```bash
pip install -r backend/requirements.txt
```
**Why:** Installs FastAPI, SQLAlchemy, Pydantic, Uvicorn, and all other required packages.
**Expected result:** All packages installed without errors.

### 4. Create the data directory
```bash
# Windows
mkdir data

# macOS / Linux
mkdir -p data
```
**Why:** SQLite stores the database file in this directory.
**Expected result:** A `data/` folder exists in the project root.

### 5. Start the backend
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
**Why:** Starts the FastAPI application with auto-reload (restarts on code changes).
**Expected result:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 6. Open the application
Open your browser and visit: **http://localhost:8000**

Swagger API documentation: **http://localhost:8000/docs**

### Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: No module named 'fastapi'` | venv not activated or install failed | Activate venv; re-run pip install |
| `Address already in use` | Port 8000 is taken | Stop the other process or use `--port 8001` |
| `sqlite3.OperationalError: unable to open database` | `data/` directory missing | Create the `data/` directory |

---

# Part 2: Docker Deployment

## What we're doing
Packaging the entire application (backend + frontend) into a Docker container and running it with Docker Compose.

## Why
Docker ensures the application runs identically on every machine — your laptop, an EC2 instance, or a Kubernetes cluster. "It works on my machine" becomes "it works everywhere."

## Prerequisites
- Docker Desktop installed and running

## Steps

### 1. Navigate to the project root
```bash
cd student-crud-app
```
**Where:** Your local terminal.

### 2. Build and start the application
```bash
docker compose up --build
```
**What happens:**
1. Docker reads the `Dockerfile`.
2. Downloads the Python 3.11 base image.
3. Installs dependencies.
4. Copies the backend and frontend into the image.
5. Starts the container.
6. Creates a named volume (`student-data`) for the SQLite database.

**Expected result:**
```
student-crud-app  | INFO: Uvicorn running on http://0.0.0.0:8000
student-crud-app  | INFO: Application startup complete.
```

### 3. Access the application
Browser: **http://localhost:8000**

### 4. Run in the background (detached mode)
```bash
docker compose up -d --build
```
**Why:** The `-d` flag runs containers in the background, freeing your terminal.

### 5. Useful management commands

```bash
# View real-time logs
docker compose logs -f

# Check running containers
docker compose ps

# Stop (preserve data)
docker compose down

# Stop and delete data volume (fresh start)
docker compose down -v

# Rebuild after code changes
docker compose up --build
```

### How data persistence works
The `docker-compose.yml` creates a named Docker volume called `student-data` and mounts it at `/app/data` inside the container. Even if you stop, restart, or recreate the container, the SQLite database file is preserved in this volume.

```bash
# Check volumes
docker volume ls

# Inspect the data volume
docker volume inspect student-crud-app_student-data
```

### Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Cannot connect to Docker daemon` | Docker Desktop not running | Start Docker Desktop |
| Port conflict | Port 8000 already used | Stop the conflicting app or change the port in `docker-compose.yml` |
| `permission denied` | File permissions | Run with `sudo` on Linux or check Docker Desktop settings |

---

# Part 3: AWS EC2 Deployment

## What we're doing
Deploying the Docker container on a virtual server (EC2 instance) in AWS so anyone on the internet can access it.

## Why use EC2
EC2 is the most straightforward AWS compute service. It's essentially a managed Linux server. If you can run the app locally, you can run it on EC2 — it's the same Docker commands, just on a remote server.

## Prerequisites
- An AWS account
- AWS Console access

## Steps

### 1. Launch an EC2 Instance

1. Sign in to the **AWS Console** → search for **EC2** → click **Launch Instance**.
2. Configure:
   - **Name:** `student-crud-app`
   - **AMI:** Ubuntu Server 22.04 LTS
   - **Instance type:** `t3.small` (2 vCPU, 2 GB RAM)
   - **Key pair:** Create new → download `.pem` file → store safely
   - **Security group:** Add these inbound rules:

   | Type | Port | Source | Reason |
   |------|------|--------|--------|
   | SSH | 22 | My IP | Secure admin access |
   | Custom TCP | 8000 | 0.0.0.0/0 | App access for demo |

   - **User data (optional):** Paste `infrastructure/ec2/user-data.sh` to auto-install Docker.

3. Click **Launch Instance**.
4. Wait 2-3 minutes for the instance to reach "Running" state.

**Expected result:** EC2 instance shows "Running" with a Public IPv4 address.

### 2. Connect to EC2 via SSH

```bash
# Fix key permissions (Linux/Mac only)
chmod 400 /path/to/your-key.pem

# Connect (replace with your instance's Public IP)
ssh -i /path/to/your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```
**Where:** Your local terminal.
**Expected result:** You see the Ubuntu command prompt on the remote server.

### 3. Install Docker (if user-data.sh was not used)

```bash
# On the EC2 instance
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu
# Log out and back in
exit
ssh -i /path/to/your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

### 4. Upload the project to EC2

**Option A: Copy with SCP (from your local machine):**
```bash
scp -i /path/to/your-key.pem -r student-crud-app ubuntu@YOUR_EC2_PUBLIC_IP:~/
```

**Option B: Clone from GitHub (on the EC2 instance):**
```bash
git clone https://github.com/YOUR_USERNAME/student-crud-app.git
```

**Option C: Pull from ECR (after Step 5):**
```bash
# See Part 5 for ECR setup
docker pull YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```

### 5. Run the Application on EC2

```bash
# On the EC2 instance
cd ~/student-crud-app
docker compose up -d --build

# Check it's running
docker compose ps
docker compose logs
```

### 6. Access the Application

Browser: **http://YOUR_EC2_PUBLIC_IP:8000**

**Expected result:** The Student CRUD Application loads in your browser.

### 7. Clean Up

```bash
# Stop the application
docker compose down

# In the AWS Console: EC2 → Instances → select → Instance State → Stop (pause billing)
# Or: Instance State → Terminate (permanently delete)
```

---

# Part 4: Optional AWS S3 Integration

## What we're doing
Enabling the student document upload feature that stores files in AWS S3.

## Why
S3 is the most popular object storage service. This demonstrates how a web application integrates with cloud storage.

## Prerequisites
- AWS account with permissions to create S3 buckets and IAM policies
- AWS CLI configured (`aws configure`)

## Steps

### 1. Create an S3 Bucket
```bash
aws s3api create-bucket \
  --bucket YOUR_UNIQUE_BUCKET_NAME \
  --region us-east-1

# Block public access
aws s3api put-public-access-block \
  --bucket YOUR_UNIQUE_BUCKET_NAME \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```
**Expected result:** Bucket created; no public access.

### 2. Create an IAM Policy
```bash
cat > s3-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
    "Resource": "arn:aws:s3:::YOUR_UNIQUE_BUCKET_NAME/students/*"
  }]
}
EOF

aws iam create-policy \
  --policy-name StudentCrudS3Policy \
  --policy-document file://s3-policy.json
```

### 3. Enable S3 in the Application

Create or edit `.env`:
```bash
STORAGE_BACKEND=s3
AWS_REGION=us-east-1
AWS_S3_BUCKET=YOUR_UNIQUE_BUCKET_NAME
```

Restart:
```bash
docker compose down && docker compose up -d
```

### 4. Test the Upload
```bash
curl -X POST "http://localhost:8000/api/students/1/upload" \
  -F "file=@/path/to/document.pdf"
```

**Expected result:** Response with `object_key` and `presigned_url`.

For detailed S3 setup, see [infrastructure/s3/README.md](infrastructure/s3/README.md).

---

# Part 5: Amazon ECR

## What we're doing
Pushing the Docker image to AWS's private container registry so EC2 and EKS can pull it.

## Why
ECR stores your Docker image in AWS infrastructure close to your EC2/EKS resources, enabling fast pulls without public internet exposure.

## Prerequisites
- AWS CLI configured
- Docker running
- ECR permissions in your AWS account

## Steps

### 1. Create the ECR Repository
```bash
aws ecr create-repository \
  --repository-name student-crud-app \
  --region YOUR_REGION
```
**Expected result:** Repository URI printed in output.

### 2. Authenticate Docker with ECR
```bash
aws ecr get-login-password --region YOUR_REGION \
  | docker login \
    --username AWS \
    --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com
```
**Expected result:** `Login Succeeded`

### 3. Build, Tag, and Push
```bash
# Build
docker build -t student-crud-app:latest .

# Tag
docker tag student-crud-app:latest \
  YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest

# Push
docker push YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```
**Expected result:** Image layers uploaded; image visible in ECR console.

### 4. Verify
```bash
aws ecr list-images --repository-name student-crud-app --region YOUR_REGION
```

For the complete ECR guide, see [infrastructure/ecr/README.md](infrastructure/ecr/README.md).

---

# Part 6: Amazon EKS Deployment

## What we're doing
Deploying the application to a managed Kubernetes cluster on AWS using the YAML manifests in `infrastructure/eks/`.

## Why
EKS demonstrates how to run containerised applications at scale with automatic restarts, load balancing, and rolling updates.

## Prerequisites
- AWS CLI, kubectl, and eksctl installed
- Docker image pushed to ECR (Part 5)

## Steps

### 1. Create an EKS Cluster
```bash
eksctl create cluster \
  --name student-crud-cluster \
  --region YOUR_REGION \
  --node-type t3.small \
  --nodes 2 \
  --managed
```
**Why:** This creates a managed Kubernetes control plane and 2 EC2 worker nodes.
**Expected result:** Cluster created in ~15-20 minutes; kubeconfig updated.

> ⚠️ **Cost:** EKS control plane costs ~$0.10/hr. Worker nodes (t3.small × 2) add ~$0.046/hr each. **Delete when done.**

### 2. Update the Deployment Image

Edit `infrastructure/eks/deployment.yaml`:
```yaml
image: YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```

### 3. Apply Kubernetes Manifests
```bash
kubectl apply -f infrastructure/eks/namespace.yaml
kubectl apply -f infrastructure/eks/deployment.yaml
kubectl apply -f infrastructure/eks/service.yaml
```
**Expected result:** Namespace, deployment, PVC, and service created.

### 4. Monitor Deployment
```bash
# Watch pods come up
kubectl get pods -n student-crud --watch

# Get the external URL (wait 2-3 minutes for EXTERNAL-IP)
kubectl get service student-crud-service -n student-crud
```

### 5. Access the Application

```bash
# Get the load balancer hostname
kubectl get svc student-crud-service -n student-crud -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'
```
Open: `http://LOAD_BALANCER_HOSTNAME`

### 6. View Logs
```bash
kubectl logs -n student-crud -l app=student-crud-app -f
```

### 7. Scale
```bash
# Single replica for SQLite (default)
kubectl scale deployment student-crud-app --replicas=1 -n student-crud

# Multiple replicas (PostgreSQL required)
kubectl scale deployment student-crud-app --replicas=3 -n student-crud
```

### 8. Clean Up (IMPORTANT – Avoid Charges)
```bash
# Delete all app resources
kubectl delete namespace student-crud

# Delete the EKS cluster and all nodes
eksctl delete cluster --name student-crud-cluster --region YOUR_REGION
```

**After deletion, verify in the AWS Console:**
- EKS cluster → deleted
- EC2 instances → terminated
- Load Balancer → deleted
- EBS volumes → deleted

For the complete EKS guide, see [infrastructure/eks/README.md](infrastructure/eks/README.md).
