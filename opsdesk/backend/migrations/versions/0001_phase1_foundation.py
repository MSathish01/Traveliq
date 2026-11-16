"""Create the Phase 1 foundation schema."""

from alembic import op

from opsdesk.backend.app.core.database import Base
from opsdesk.backend.app.core import models  # noqa: F401

revision = "0001_phase1"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
