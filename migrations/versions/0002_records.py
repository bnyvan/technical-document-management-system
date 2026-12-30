"""Add assessment and issue record tables."""
from alembic import op
from backend.database import replica_assessments, issue_records
revision = '0002_records'
down_revision = '0001_initial'
branch_labels = None
depends_on = None

def upgrade():
    for table in (replica_assessments,issue_records):
        table.create(op.get_bind(),checkfirst=True)

def downgrade():
    for table in (issue_records,replica_assessments):
        table.drop(op.get_bind(),checkfirst=True)
