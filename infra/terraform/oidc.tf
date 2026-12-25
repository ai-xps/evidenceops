# GitHub Actions OIDC for a later approved plan role.
# Count stays zero while enable_paid_resources=false, so validate creates nothing.
# Long-lived AWS access keys are not used.

resource "aws_iam_openid_connect_provider" "github" {
  count          = var.enable_paid_resources ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
  tags           = local.tags
}

resource "aws_iam_role" "github_plan" {
  count = var.enable_paid_resources ? 1 : 0
  name  = "${var.project}-${var.environment}-github-plan"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Federated = aws_iam_openid_connect_provider.github[0].arn
        }
        Action = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          }
          StringLike = {
            "token.actions.githubusercontent.com:sub" = "repo:${var.github_org}/${var.github_repo}:*"
          }
        }
      }
    ]
  })
  tags = local.tags
}

# Plan/read only. Apply, spend, and public exposure stay separately approved.
resource "aws_iam_role_policy" "github_plan" {
  count = var.enable_paid_resources ? 1 : 0
  name  = "${var.project}-${var.environment}-github-plan"
  role  = aws_iam_role.github_plan[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "sts:GetCallerIdentity",
          "iam:GetRole",
          "iam:GetOpenIDConnectProvider"
        ]
        Resource = "*"
      }
    ]
  })
}
