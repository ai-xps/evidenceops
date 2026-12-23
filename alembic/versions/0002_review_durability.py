"""Durable review lifecycle, budget persistence, and model-call telemetry.

Revision ID: 0002_review_durability
Revises: 0001_initial
Create Date: 2026-12-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_review_durability"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("executions", sa.Column("budget_json", sa.JSON(), nullable=True))
    op.add_column(
        "executions",
        sa.Column("worker_mode", sa.String(32), nullable=False, server_default="offline_mock"),
    )
    op.add_column("executions", sa.Column("runtime_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.add_column(
        "review_requests",
        sa.Column("resume_status", sa.String(32), nullable=False, server_default="none"),
    )
    op.add_column("review_requests", sa.Column("requested_information", sa.Text(), nullable=True))
    op.add_column("review_requests", sa.Column("owner_information", sa.Text(), nullable=True))
    op.add_column("review_requests", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("review_decisions", sa.Column("tenant_id", sa.String(64), nullable=False, server_default=""))
    op.add_column(
        "review_decisions",
        sa.Column("policy_version", sa.String(32), nullable=False, server_default="policy-v1"),
    )
    op.create_unique_constraint("uq_review_one_decision", "review_decisions", ["review_id"])
    op.create_table(
        "model_calls",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("execution_id", sa.String(64), nullable=False, index=True),
        sa.Column("role", sa.String(64), nullable=False),
        sa.Column("worker_mode", sa.String(32), nullable=False),
        sa.Column("provider", sa.String(64), nullable=False),
        sa.Column("model", sa.String(128), nullable=False),
        sa.Column("prompt_version", sa.String(64), nullable=False),
        sa.Column("prompt_hash", sa.String(64), nullable=False),
        sa.Column("request_id", sa.String(128), nullable=False),
        sa.Column("finish_reason", sa.String(64), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Float(), nullable=False),
        sa.Column("retries", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("model_calls")
    op.drop_constraint("uq_review_one_decision", "review_decisions", type_="unique")
    op.drop_column("review_decisions", "policy_version")
    op.drop_column("review_decisions", "tenant_id")
    op.drop_column("review_requests", "expires_at")
    op.drop_column("review_requests", "owner_information")
    op.drop_column("review_requests", "requested_information")
    op.drop_column("review_requests", "resume_status")
    op.drop_column("executions", "runtime_json")
    op.drop_column("executions", "worker_mode")
    op.drop_column("executions", "budget_json")
