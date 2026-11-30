# Amazon EKS & Kubernetes – Deployment Guide

## Kubernetes Concepts (For Beginners)

### What is Kubernetes?
Kubernetes (K8s) is an open-source system that **automates the deployment, scaling, and management of containerized applications**. Instead of manually running `docker run` on a server, you tell Kubernetes what you want (e.g., "run 3 copies of my app") and Kubernetes makes it happen and keeps it that way.

### Why use Kubernetes?
- **Self-healing:** Automatically restarts crashed containers.
- **Scaling:** Easily run 1 or 100 replicas with one command.
- **Rolling updates:** Deploy new versions without downtime.
- **Load balancing:** Distributes traffic across replicas automatically.

### Key Terms

| Term | Simple Explanation |
|------|-------------------|
| **Cluster** | A group of computers (nodes) managed by Kubernetes |
| **Node** | A single server (EC2 instance) in the cluster |
| **Pod** | The smallest unit — one or more containers running together |
| **Deployment** | Declares how many pods to run and what image to use |
| **Service** | A stable network endpoint (load balancer) pointing to pods |
| **Namespace** | A logical partition to organise resources within a cluster |
| **PVC** | PersistentVolumeClaim — requests storage (like an EBS disk) |

### What is Amazon EKS?
Amazon **Elastic Kubernetes Service (EKS)** is a managed Kubernetes service. AWS manages the Kubernetes control plane (the master node) for you. You only manage the worker nodes (EC2 instances or Fargate).

### EKS vs EC2
| Feature | EC2 | EKS |
|---------|-----|-----|
| Complexity | Simple | More setup required |
| Scaling | Manual | Automatic |
| Self-healing | No | Yes |
| Cost | Cheaper for single instance | Additional EKS cluster fee ($0.10/hr) |
| Best for | Simple demos, single instance | Production, scalable apps |

---

## Prerequisites

Install these tools on your local machine:

### 1. AWS CLI
```bash
# macOS
brew install awscli

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip && sudo ./aws/install

# Windows: Download installer from https://aws.amazon.com/cli/

# Configure
aws configure
# Enter: Access Key ID, Secret Access Key, Region, output format (json)
```

### 2. kubectl
```bash
# macOS
brew install kubectl

# Linux
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl && sudo mv kubectl /usr/local/bin/

# Windows: https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/

# Verify
kubectl version --client
```

### 3. eksctl
```bash
# macOS
brew tap weaveworks/tap && brew install weaveworks/tap/eksctl

# Linux
curl --silent --location "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" | tar xz -C /tmp
sudo mv /tmp/eksctl /usr/local/bin

# Windows: https://eksctl.io/installation/

# Verify
eksctl version
```

---

## Step-by-Step: Deploy on EKS

### Step 1: Create an EKS Cluster

> ⚠️ **Cost warning:** An EKS cluster costs ~$0.10/hour (~$73/month) for the control plane alone, plus EC2 node costs. **Delete the cluster when the demo is finished.**

```bash
eksctl create cluster \
  --name student-crud-cluster \
  --region YOUR_REGION \
  --node-type t3.small \
  --nodes 2 \
  --nodes-min 1 \
  --nodes-max 3 \
  --with-oidc \
  --managed

# This takes 15-20 minutes. eksctl will update your kubeconfig automatically.
```

### Step 2: Verify Cluster Connection

```bash
# Check that kubectl is connected to your EKS cluster
kubectl get nodes

# Expected output:
# NAME                          STATUS   ROLES    AGE   VERSION
# ip-192-168-xx-xx.ec2.internal Ready    <none>   2m    v1.29.x
```

### Step 3: Update the Deployment Image

Edit `infrastructure/eks/deployment.yaml` and replace:
```yaml
image: YOUR_ACCOUNT_ID.dkr.ecr.YOUR_REGION.amazonaws.com/student-crud-app:latest
```
with your actual ECR image URI.

### Step 4: Apply Kubernetes Manifests

```bash
# Apply all manifests from the project root
kubectl apply -f infrastructure/eks/namespace.yaml
kubectl apply -f infrastructure/eks/deployment.yaml
kubectl apply -f infrastructure/eks/service.yaml
```

### Step 5: Monitor the Deployment

```bash
# Check pods
kubectl get pods -n student-crud

# Watch pods until Running
kubectl get pods -n student-crud --watch

# Check the deployment
kubectl get deployments -n student-crud

# Check the service (wait for EXTERNAL-IP to appear – takes 2-3 minutes)
kubectl get services -n student-crud

# Check events if something is wrong
kubectl describe pod -n student-crud
```

### Step 6: Access the Application

After the LoadBalancer service gets an external IP:

```bash
kubectl get service student-crud-service -n student-crud
# NAME                    TYPE           CLUSTER-IP      EXTERNAL-IP                        PORT(S)
# student-crud-service   LoadBalancer   10.100.x.x      abc123.us-east-1.elb.amazonaws.com   80:30xxx/TCP
```

Open in your browser:
```
http://abc123.us-east-1.elb.amazonaws.com
```

### Step 7: View Application Logs

```bash
# Get pod name
kubectl get pods -n student-crud

# View logs
kubectl logs -n student-crud POD_NAME

# Follow logs in real time
kubectl logs -n student-crud POD_NAME -f
```

### Step 8: Scale the Application

> ⚠️ **Important:** Scaling to multiple replicas only works correctly with PostgreSQL. With SQLite, keep replicas at 1.

```bash
# Scale to 2 replicas (PostgreSQL required)
kubectl scale deployment student-crud-app --replicas=2 -n student-crud

# Scale back to 1
kubectl scale deployment student-crud-app --replicas=1 -n student-crud
```

### Step 9: Update the Application

After pushing a new image to ECR:

```bash
# Trigger a rolling restart
kubectl rollout restart deployment/student-crud-app -n student-crud

# Watch the rollout
kubectl rollout status deployment/student-crud-app -n student-crud
```

---

## SQLite on Kubernetes – Trade-offs

| Approach | Replicas | Complexity | Use Case |
|----------|----------|------------|----------|
| SQLite + PVC (single pod) | 1 | Low | Demos, learning |
| PostgreSQL RDS | Many | Medium | Production |

### Optional: Using PostgreSQL Instead

1. Create an RDS PostgreSQL instance in the same VPC as EKS.
2. Update `DATABASE_URL` in `deployment.yaml`:
   ```yaml
   - name: DATABASE_URL
     value: "postgresql://username:password@rds-endpoint:5432/studentsdb"
   ```
3. Remove the PVC volume and volumeMount sections.
4. Scale replicas to 3 or more.

---

## Cleanup – Delete All Resources

```bash
# Delete Kubernetes resources
kubectl delete namespace student-crud

# Delete the EKS cluster (also deletes node EC2 instances)
eksctl delete cluster --name student-crud-cluster --region YOUR_REGION

# This takes 10-15 minutes.
```

> ✅ After deletion, verify in the AWS Console that:
> - The EKS cluster is deleted.
> - The EC2 instances (nodes) are terminated.
> - The Load Balancer is deleted.
> - The EBS volumes (PVCs) are deleted.

---

## Common Issues

| Issue | Solution |
|-------|----------|
| `ImagePullBackOff` | ECR authentication; ensure node IAM role has ECR pull permissions |
| Pod stuck in `Pending` | Not enough node resources; check `kubectl describe pod` |
| Service has no EXTERNAL-IP | Wait 2-3 minutes; check security groups |
| `CrashLoopBackOff` | App crashing; check logs with `kubectl logs` |
| PVC stuck in `Pending` | EBS CSI driver not installed; run `eksctl utils install-csi-driver` |
