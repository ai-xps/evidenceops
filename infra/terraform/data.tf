resource "aws_kms_key" "staging" {
  count                   = var.enable_paid_resources ? 1 : 0
  description             = "EvidenceOps staging encryption. Synthetic teaching data only."
  deletion_window_in_days = 7
  enable_key_rotation     = true
  tags                    = local.tags
}

resource "aws_db_subnet_group" "staging" {
  count      = var.enable_paid_resources ? 1 : 0
  name       = "${var.project}-${var.environment}"
  subnet_ids = aws_subnet.private[*].id
  tags       = local.tags
}

resource "aws_secretsmanager_secret" "db" {
  count      = var.enable_paid_resources ? 1 : 0
  name       = "${var.project}/${var.environment}/db"
  kms_key_id = aws_kms_key.staging[0].arn
  tags       = local.tags
}

resource "aws_db_instance" "postgres" {
  count                       = var.enable_paid_resources ? 1 : 0
  identifier                  = "${var.project}-${var.environment}"
  engine                      = "postgres"
  engine_version              = "16"
  instance_class              = "db.t4g.micro"
  allocated_storage           = 20
  storage_encrypted           = true
  kms_key_id                  = aws_kms_key.staging[0].arn
  db_name                     = "evidenceops"
  username                    = "evidenceops"
  manage_master_user_password = true
  db_subnet_group_name        = aws_db_subnet_group.staging[0].name
  vpc_security_group_ids      = [aws_security_group.db[0].id]
  publicly_accessible         = false
  skip_final_snapshot         = true
  backup_retention_period     = 1
  deletion_protection         = false
  tags                        = local.tags
}

resource "aws_ecr_repository" "api" {
  count                = var.enable_paid_resources ? 1 : 0
  name                 = "${var.project}-${var.environment}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.staging[0].arn
  }
  tags = local.tags
}
