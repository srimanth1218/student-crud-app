# Amazon S3 – Student Document Upload (Optional Extension)

## What is Amazon S3?

Amazon **Simple Storage Service (S3)** is an object storage service. Unlike a database (which stores structured rows and columns) or a file system, S3 stores objects — any file — in flat containers called **buckets**.

**Why use S3?**
- Virtually unlimited storage.
- 99.999999999% (11 nines) durability.
- Scales automatically — no provisioning required.
- Fine-grained access control.
- Cheap for large amounts of data.

---

## Key Concepts

### Bucket
A bucket is the top-level container. Bucket names are globally unique across all AWS accounts.

```
Example: my-student-app-documents-123456
```

### Object
An object is any file stored in S3. Each object has:
- A **key** (the filename/path within the bucket): `students/42/profile.jpg`
- A **value** (the file contents/bytes)
- **Metadata** (content type, size, etc.)

### Presigned URL
A time-limited URL that grants temporary access to a private S3 object without requiring AWS credentials. Perfect for letting users download files without exposing your bucket publicly.

---

## How This Application Uses S3

The optional upload feature works as follows:

```
User selects file
       ↓
Frontend sends file to FastAPI (POST /api/students/{id}/upload)
       ↓
FastAPI validates: file type (JPEG/PNG/GIF/PDF) and size (max 5 MB)
       ↓
FastAPI generates a unique key: students/{id}/{uuid}.ext
       ↓
FastAPI uploads file to S3 using boto3
       ↓
FastAPI stores the object key in the student's database record
       ↓
FastAPI returns a presigned URL (valid 1 hour) to the frontend
       ↓
User can view/download the file via the presigned URL
```

---

## Setup Instructions

### Step 1: Create an S3 Bucket

```bash
# Replace YOUR_BUCKET_NAME and YOUR_REGION
aws s3api create-bucket \
  --bucket YOUR_BUCKET_NAME \
  --region YOUR_REGION \
  --create-bucket-configuration LocationConstraint=YOUR_REGION

# Block all public access (keep bucket private)
aws s3api put-public-access-block \
  --bucket YOUR_BUCKET_NAME \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

> **Note:** For `us-east-1`, omit `--create-bucket-configuration` (it's the default region).

---

### Step 2: Create an IAM Policy for S3 Access

Create a file `s3-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/students/*"
    }
  ]
}
```

Apply the policy:

```bash
aws iam create-policy \
  --policy-name StudentCrudS3Policy \
  --policy-document file://s3-policy.json
```

---

### Step 3: Attach the Policy to Your EC2 / EKS IAM Role

**On EC2:** Attach the policy to the EC2 instance's IAM Role.
```bash
aws iam attach-role-policy \
  --role-name YOUR_EC2_ROLE_NAME \
  --policy-arn arn:aws:iam::YOUR_ACCOUNT_ID:policy/StudentCrudS3Policy
```

**On EKS:** Use IRSA (IAM Roles for Service Accounts) for pod-level permissions.
Refer to the EKS README for IRSA setup.

---

### Step 4: Enable S3 Integration

Set the following environment variables:

```bash
# In .env or docker-compose.yml or your Kubernetes ConfigMap:
STORAGE_BACKEND=s3
AWS_REGION=us-east-1
AWS_S3_BUCKET=YOUR_BUCKET_NAME
```

Restart the application:

```bash
docker compose down && docker compose up -d
```

---

### Step 5: Test the Upload

```bash
# Upload a file for student with ID 1
curl -X POST "http://localhost:8000/api/students/1/upload" \
  -F "file=@/path/to/document.pdf"

# Get a presigned download URL
curl "http://localhost:8000/api/students/1/document-url"
```

---

## Database Changes for S3

When S3 is enabled, the Student model gains a nullable field:

| Column         | Type         | Purpose                          |
|----------------|--------------|----------------------------------|
| `document_key` | VARCHAR(512) | S3 object key for the uploaded file |

This column is already included in `models.py`. No migration is needed — SQLAlchemy creates it automatically.

---

## Security Best Practices

| Practice | Description |
|----------|-------------|
| **Private bucket** | Never grant public read access to the bucket |
| **IAM roles** | Use EC2/EKS IAM roles — never hardcode credentials |
| **Presigned URLs** | Generate per-request URLs with short expiry (1 hour) |
| **File validation** | Only allow JPEG, PNG, GIF, PDF; max 5 MB |
| **Unique keys** | Use UUIDs in object keys to prevent guessing |
| **Versioning** | Enable S3 versioning to recover accidentally deleted files |
