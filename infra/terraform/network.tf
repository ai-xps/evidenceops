# Network shape for a later approved staging apply.
# Default count is zero. Validate creates nothing.
# Decision: one-AZ private subnets plus VPC endpoints. No NAT Gateway.

data "aws_availability_zones" "available" {
  count = var.enable_paid_resources ? 1 : 0
  state = "available"
}

resource "aws_vpc" "staging" {
  count                = var.enable_paid_resources ? 1 : 0
  cidr_block           = "10.42.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = merge(local.tags, { Name = "${var.project}-${var.environment}-vpc" })
}

resource "aws_internet_gateway" "staging" {
  count  = var.enable_paid_resources ? 1 : 0
  vpc_id = aws_vpc.staging[0].id
  tags   = local.tags
}

resource "aws_subnet" "public" {
  count                   = var.enable_paid_resources ? 2 : 0
  vpc_id                  = aws_vpc.staging[0].id
  cidr_block              = cidrsubnet("10.42.0.0/16", 8, count.index)
  availability_zone       = data.aws_availability_zones.available[0].names[count.index]
  map_public_ip_on_launch = false
  tags                    = merge(local.tags, { Name = "${var.project}-public-${count.index}" })
}

resource "aws_subnet" "private" {
  count             = var.enable_paid_resources ? 2 : 0
  vpc_id            = aws_vpc.staging[0].id
  cidr_block        = cidrsubnet("10.42.0.0/16", 8, count.index + 10)
  availability_zone = data.aws_availability_zones.available[0].names[count.index]
  tags              = merge(local.tags, { Name = "${var.project}-private-${count.index}" })
}

resource "aws_route_table" "public" {
  count  = var.enable_paid_resources ? 1 : 0
  vpc_id = aws_vpc.staging[0].id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.staging[0].id
  }
  tags = local.tags
}

resource "aws_route_table_association" "public" {
  count          = var.enable_paid_resources ? 2 : 0
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public[0].id
}

resource "aws_route_table" "private" {
  count  = var.enable_paid_resources ? 1 : 0
  vpc_id = aws_vpc.staging[0].id
  tags   = local.tags
}

resource "aws_route_table_association" "private" {
  count          = var.enable_paid_resources ? 2 : 0
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private[0].id
}

resource "aws_security_group" "alb" {
  count       = var.enable_paid_resources ? 1 : 0
  name        = "${var.project}-${var.environment}-alb"
  description = "ALB ingress. Public exposure still requires a separate approval."
  vpc_id      = aws_vpc.staging[0].id
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "api" {
  count       = var.enable_paid_resources ? 1 : 0
  name        = "${var.project}-${var.environment}-api"
  description = "API tasks accept traffic only from the ALB."
  vpc_id      = aws_vpc.staging[0].id
  ingress {
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [aws_security_group.alb[0].id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "db" {
  count       = var.enable_paid_resources ? 1 : 0
  name        = "${var.project}-${var.environment}-db"
  description = "Postgres accepts traffic only from API tasks."
  vpc_id      = aws_vpc.staging[0].id
  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.api[0].id]
  }
  tags = local.tags
}

resource "aws_security_group" "endpoints" {
  count       = var.enable_paid_resources ? 1 : 0
  name        = "${var.project}-${var.environment}-endpoints"
  description = "Interface endpoints accept HTTPS from API tasks."
  vpc_id      = aws_vpc.staging[0].id
  ingress {
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [aws_security_group.api[0].id]
  }
  tags = local.tags
}

resource "aws_vpc_endpoint" "s3" {
  count             = var.enable_paid_resources ? 1 : 0
  vpc_id            = aws_vpc.staging[0].id
  service_name      = "com.amazonaws.${var.aws_region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.private[0].id]
  tags              = local.tags
}

resource "aws_vpc_endpoint" "interface" {
  for_each = var.enable_paid_resources ? toset([
    "ecr.api",
    "ecr.dkr",
    "logs",
    "secretsmanager",
  ]) : toset([])
  vpc_id              = aws_vpc.staging[0].id
  service_name        = "com.amazonaws.${var.aws_region}.${each.value}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = aws_subnet.private[*].id
  security_group_ids  = [aws_security_group.endpoints[0].id]
  private_dns_enabled = true
  tags                = local.tags
}
