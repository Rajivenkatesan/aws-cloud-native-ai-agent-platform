output "cluster_name" { value=module.eks.cluster_name }
output "api_ecr_url" { value=aws_ecr_repository.api.repository_url }
output "web_ecr_url" { value=aws_ecr_repository.web.repository_url }
output "documents_bucket" { value=aws_s3_bucket.documents.bucket }
