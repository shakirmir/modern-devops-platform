output "ci_role_arn" {
  value       = aws_iam_role.ci_ecr_push.arn
  description = "IAM role ARN assumed via GitHub Actions OIDC without static keys."
}
