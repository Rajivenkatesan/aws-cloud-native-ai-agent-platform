# AWS Cloud-Native AI Agent Platform

A Kubernetes-hosted AI platform on AWS. This starter includes Terraform for VPC/EKS/ECR/S3, a FastAPI backend using Amazon Bedrock, a React chat UI, and Kubernetes manifests.

## Architecture
Browser → AWS Load Balancer (HTTPS) → Amazon EKS private worker nodes → React + FastAPI → Amazon Bedrock and S3.

## Stack
AWS ap-south-1, Terraform, Amazon EKS, ECR, S3, Bedrock, Python/FastAPI, React/Vite, Docker, Kubernetes.

## Important
This is an MVP starter, not production-hardened. Authentication, semantic vector search, MCP tool execution, per-user document permissions, and full CI/CD are roadmap items. EKS, EC2, NAT Gateway, ALB, S3, Bedrock and data transfer cost money; do not assume the project will fit ₹3,000–₹5,000/month. Set AWS Budget alerts and destroy resources when not in use.

## Run locally
Backend:
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```
Frontend:
```bash
cd frontend
npm install
npm run dev
```
Set backend variables in `backend/.env`. Use an AWS profile/credential chain; never hardcode access keys.

## Deploy infrastructure
Copy `infra/terraform/terraform.tfvars.example` to `terraform.tfvars`, review it, then:
```bash
cd infra/terraform
terraform init
terraform fmt -recursive
terraform validate
terraform plan
terraform apply
aws eks update-kubeconfig --region ap-south-1 --name ai-agent-platform-dev
kubectl get nodes
```
Terraform uses local state. Configure encrypted remote state and locking before team use.

## Build and deploy
Build backend and frontend Docker images, push to the ECR URLs shown by `terraform output`, then replace the image placeholders in `k8s/*deployment.yaml`. Apply:
```bash
kubectl apply -f k8s/namespace.yaml
kubectl -n ai-agent create secret generic ai-agent-secrets --from-literal=S3_BUCKET=<BUCKET> --from-literal=BEDROCK_MODEL_ID=<MODEL_ID>
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/api-deployment.yaml
kubectl apply -f k8s/api-service.yaml
kubectl apply -f k8s/web-deployment.yaml
kubectl apply -f k8s/web-service.yaml
```
For Bedrock and S3 access, configure EKS Pod Identity or IRSA with least-privilege IAM. Do not put AWS access keys in Kubernetes Secrets.

## Public HTTPS
Install AWS Load Balancer Controller, create an ACM certificate in the ALB region, update `k8s/ingress.yaml` with certificate ARN and DNS hostname, and apply it. Configure controller IAM permissions and subnet tags. Do not expose an unauthenticated API publicly.

## API
- `GET /health`
- `POST /api/chat`
- `POST /api/documents` (plain text upload to S3)
- `POST /api/rag/query` (simple lexical retrieval)

The RAG endpoint is a demonstration, not semantic vector search. Add document parsing, chunking, Bedrock embeddings and OpenSearch Serverless/Aurora pgvector for a real RAG system.

## Production roadmap
Cognito authentication; vector database and background ingestion; MCP allowlisted tools with approvals; Pod Identity/IRSA; Secrets Manager; rate limits and prompt-injection defenses; CloudWatch/Prometheus/Grafana; image scanning; CI/CD; backups and monitoring.

## Cleanup
Delete the ingress and run `terraform destroy`. Empty the S3 bucket if required and check for leftover load balancers, NAT gateways, ECR images and log groups. Verify AWS Billing after cleanup.
