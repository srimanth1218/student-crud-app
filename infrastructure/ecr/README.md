# Amazon ECR – Container Registry Guide

## What is Amazon ECR?

Amazon **Elastic Container Registry (ECR)** is a fully managed Docker container image registry provided by AWS. It's like Docker Hub, but private and tightly integrated with AWS services.

**Why use ECR?**
- Private by default — your images aren't public.
- Integrated with IAM — control who can push or pull images.
- Automatically works with ECS and EKS without extra authentication config.
- Images are stored in the same AWS region as your cluster, reducing latency.
- Scans images for security vulnerabilities automatically.

---

## Prerequisites

- AWS CLI installed and configured (`aws configure`)
- Docker installed and running
- An AWS account with permissions to create ECR repositories

---

## Step-by-Step: Push Your Docker Image to ECR

### Step 1: Create an ECR Repository

```bash
# Replace YOUR_REGION and choose a repository name
aws ecr create-repository \
  --repository-name student-crud-app \
  --region YOUR_REGION \
  --image-scanning-configuration scanOnPush=true

# The command outputs the repository URI – note it down:
# YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app
```

---

### Step 2: Authenticate Docker with ECR

Docker needs a temporary password to push images. Run this command – it automatically passes the credentials to Docker:

```bash
aws ecr get-login-password --region YOUR_REGION \
  | docker login \
    --username AWS \
    --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com
```

Expected output: `Login Succeeded`

> The token is valid for **12 hours**. Re-authenticate if you get an authentication error.

---

### Step 3: Build the Docker Image

```bash
# From the project root directory (where the Dockerfile is)
cd /path/to/student-crud-app

docker build -t student-crud-app:latest .
```

---

### Step 4: Tag the Image for ECR

Docker images pushed to ECR must be tagged with the full ECR repository URI:

```bash
docker tag student-crud-app:latest \
  YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```

You can also tag with a version number for rollbacks:

```bash
docker tag student-crud-app:latest \
  YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:v1.0.0
```

---

### Step 5: Push the Image to ECR

```bash
docker push YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest

# If you tagged with a version too:
docker push YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:v1.0.0
```

The push uploads each layer. This may take a few minutes on the first push; subsequent pushes only upload changed layers.

---

### Step 6: Verify the Image in ECR

```bash
# List images in the repository
aws ecr list-images \
  --repository-name student-crud-app \
  --region YOUR_REGION

# Describe the image details
aws ecr describe-images \
  --repository-name student-crud-app \
  --region YOUR_REGION
```

You can also view the image in the AWS Console: **ECR → Repositories → student-crud-app**.

---

### Step 7: Pull the Image (on EC2 or EKS nodes)

After authentication, any AWS service with the right IAM permissions can pull the image:

```bash
docker pull YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```

---

## Quick Reference: Full Build-Tag-Push Workflow

```bash
export AWS_ACCOUNT_ID=YOUR_ACCOUNT_ID
export AWS_REGION=YOUR_REGION
export REPO=student-crud-app
export ECR_URI=$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$REPO

# 1. Authenticate
aws ecr get-login-password --region $AWS_REGION \
  | docker login --username AWS --password-stdin $ECR_URI

# 2. Build
docker build -t $REPO:latest .

# 3. Tag
docker tag $REPO:latest $ECR_URI:latest

# 4. Push
docker push $ECR_URI:latest
```

---

## Updating the EKS Deployment After a New Push

After pushing a new image, update the deployment:

```bash
kubectl rollout restart deployment/student-crud-app -n student-crud

# Watch the rollout
kubectl rollout status deployment/student-crud-app -n student-crud
```

---

## Lifecycle Policies (Cost Management)

ECR charges per GB of stored data. Set a lifecycle policy to automatically delete old images:

```bash
aws ecr put-lifecycle-policy \
  --repository-name student-crud-app \
  --region YOUR_REGION \
  --lifecycle-policy-text '{
    "rules": [{
      "rulePriority": 1,
      "description": "Keep only the last 5 images",
      "selection": {
        "tagStatus": "any",
        "countType": "imageCountMoreThan",
        "countNumber": 5
      },
      "action": { "type": "expire" }
    }]
  }'
```

---

## Common Issues

| Error | Solution |
|-------|----------|
| `no basic auth credentials` | Re-run the `get-login-password` command |
| `denied: User is not authorized` | Attach ECR permissions to your IAM user/role |
| `name unknown: The repository does not exist` | Create the repository first (Step 1) |
| Slow push | First push uploads all layers; subsequent pushes are faster |
