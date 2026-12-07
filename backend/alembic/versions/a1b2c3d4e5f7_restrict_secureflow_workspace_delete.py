"""restrict_secureflow_workspace_delete

Revision ID: a1b2c3d4e5f7
Revises: f1a2b3c4d5e6
Create Date: 2026-12-01 11:33:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f7"
down_revision: str | Sequence[str] | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Replace workspace-level ON DELETE CASCADE with RESTRICT on secureflow_scans and secureflow_findings."""
    op.drop_constraint(
        "fk_secureflow_scans_workspace_id_workspaces",
        "secureflow_scans",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_scans_workspace_id_workspaces",
        "secureflow_scans",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.drop_constraint(
        "fk_secureflow_findings_workspace_id_workspaces",
        "secureflow_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_findings_workspace_id_workspaces",
        "secureflow_findings",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    """Revert workspace-level FK ondelete back to CASCADE."""
    op.drop_constraint(
        "fk_secureflow_findings_workspace_id_workspaces",
        "secureflow_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_findings_workspace_id_workspaces",
        "secureflow_findings",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "fk_secureflow_scans_workspace_id_workspaces",
        "secureflow_scans",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_secureflow_scans_workspace_id_workspaces",
        "secureflow_scans",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="CASCADE",
    )
