data "aws_availability_zones" "available" { state="available" }
data "aws_caller_identity" "current" {}
locals { azs=slice(data.aws_availability_zones.available.names,0,2) name="${var.project_name}-${var.environment}" }
module "vpc" {
 source="terraform-aws-modules/vpc/aws"
 version="5.21.0"
 name=local.name
 cidr=var.vpc_cidr
 azs=local.azs
 public_subnets=[for i in range(2):cidrsubnet(var.vpc_cidr,8,i)]
 private_subnets=[for i in range(2):cidrsubnet(var.vpc_cidr,8,i+10)]
 enable_nat_gateway=true
 single_nat_gateway=true
 enable_dns_hostnames=true
 enable_dns_support=true
 public_subnet_tags={"kubernetes.io/role/elb"="1"}
 private_subnet_tags={"kubernetes.io/role/internal-elb"="1"}
}
module "eks" {
 source="terraform-aws-modules/eks/aws"
 version="20.37.1"
 cluster_name=local.name
 cluster_version=var.cluster_version
 vpc_id=module.vpc.vpc_id
 subnet_ids=module.vpc.private_subnets
 control_plane_subnet_ids=module.vpc.private_subnets
 cluster_endpoint_public_access=true
 cluster_endpoint_private_access=true
 enable_cluster_creator_admin_permissions=true
 eks_managed_node_groups={general={instance_types=var.node_instance_types,min_size=var.node_min_size,max_size=var.node_max_size,desired_size=var.node_desired_size,subnet_ids=module.vpc.private_subnets}}
}
resource "aws_ecr_repository" "api" { name="${local.name}-api" force_delete=true image_scanning_configuration { scan_on_push=true } }
resource "aws_ecr_repository" "web" { name="${local.name}-web" force_delete=true image_scanning_configuration { scan_on_push=true } }
resource "aws_s3_bucket" "documents" { bucket="${local.name}-documents-${data.aws_caller_identity.current.account_id}" force_destroy=true }
resource "aws_s3_bucket_public_access_block" "documents" {
 bucket=aws_s3_bucket.documents.id
 block_public_acls=true
 block_public_policy=true
 ignore_public_acls=true
 restrict_public_buckets=true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "documents" {
 bucket=aws_s3_bucket.documents.id
 rule { apply_server_side_encryption_by_default { sse_algorithm="AES256" } }
}
