"""harden_phase13_secureflow_testpilot_fks

Revision ID: f1a2b3c4d5e6
Revises: d4e5f6a7b8c9
Create Date: 2026-12-01 11:13:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: str | Sequence[str] | None = "d4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Enforce RESTRICT on fk_secureflow_findings_repo_workspace and composite tenant FK on testpilot_coverage_reports."""
    # 1. Replace CASCADE with RESTRICT on secureflow_findings composite repo/workspace FK
    op.drop_constraint(
        "fk_secureflow_findings_repo_workspace",
        "secureflow_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_findings_repo_workspace",
        "secureflow_findings",
        "repositories",
        ["repository_id", "workspace_id"],
        ["id", "workspace_id"],
        ondelete="RESTRICT",
    )

    # 2. Enforce composite tenant FK from testpilot_coverage_reports to testpilot_executions
    op.create_unique_constraint(
        "uq_testpilot_executions_id_repo_workspace",
        "testpilot_executions",
        ["id", "repository_id", "workspace_id"],
    )
    op.create_foreign_key(
        "fk_testpilot_coverage_reports_execution_tenant",
        "testpilot_coverage_reports",
        "testpilot_executions",
        ["execution_id", "repository_id", "workspace_id"],
        ["id", "repository_id", "workspace_id"],
    )


def downgrade() -> None:
    """Revert Phase 13 Step 1.1 FK hardening."""
    op.drop_constraint(
        "fk_testpilot_coverage_reports_execution_tenant",
        "testpilot_coverage_reports",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_testpilot_executions_id_repo_workspace",
        "testpilot_executions",
        type_="unique",
    )
    op.drop_constraint(
        "fk_secureflow_findings_repo_workspace",
        "secureflow_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_findings_repo_workspace",
        "secureflow_findings",
        "repositories",
        ["repository_id", "workspace_id"],
        ["id", "workspace_id"],
        ondelete="CASCADE",
    )
