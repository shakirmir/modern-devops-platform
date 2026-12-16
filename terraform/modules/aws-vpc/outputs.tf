output "vpc_id" {
  value       = aws_vpc.this.id
  description = "VPC identifier."
}

output "public_subnet_ids" {
  value       = [for az in var.availability_zones : aws_subnet.public[az].id]
  description = "Ordered list of public subnet IDs."
}

output "private_subnet_ids" {
  value       = [for az in var.availability_zones : aws_subnet.private[az].id]
  description = "Ordered list of private subnet IDs."
}
