"""Notes for SendToTemplate objects and many-to-many SendToTemplates and EmailFromTemplateJobTemplates

Revision ID: a7d0b05bbee7
Revises: 3c0038aa6836
Create Date: 2026-12-21 16:58:35.380895

"""
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision= 'a7d0b05bbee7'
down_revision = '3c0038aa6836'
branch_labels = None
depends_on = None

def upgrade():
    """Upgrade schema."""

    op.create_table(
        'send_to_template_note',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('send_to_template_id', sa.Uuid(), nullable=False),
        sa.Column('text', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['send_to_template_id'], ['send_to_template.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table(
        'send_to_template_association',
        sa.Column('send_to_template_id', sa.Uuid(), nullable=False),
        sa.Column('email_from_template_job_template_id', sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(['email_from_template_job_template_id'], ['job_template_email_from_template.id'], ),
        sa.ForeignKeyConstraint(['send_to_template_id'], ['send_to_template.id'], ),
        sa.PrimaryKeyConstraint('send_to_template_id', 'email_from_template_job_template_id')
    )

    # Preserve existing relationships in the new association table.
    op.execute("""
        INSERT INTO send_to_template_association (
            send_to_template_id,
            email_from_template_job_template_id
        )
        SELECT
            st.id,
            st.email_from_template_job_template_id
        FROM send_to_template AS st
        INNER JOIN job_template_email_from_template AS j
            ON j.id = st.email_from_template_job_template_id
    """)

    op.drop_constraint(
        op.f(
            'send_to_template_email_from_template_job_template_id_fkey'
        ),
        'send_to_template',
        type_='foreignkey',
    )
    op.drop_column(
        'send_to_template',
        'email_from_template_job_template_id',
    )
    op.alter_column('subject', 'name',
               existing_type=sa.VARCHAR(),
               comment='Short name for subject object',
               existing_nullable=True)

def downgrade():
    """Downgrade schema."""
    op.alter_column(
        'subject',
        'name',
        existing_type=sa.VARCHAR(),
        comment=None,
        existing_comment='Short name for subject object',
        existing_nullable=True,
    )
    op.add_column(
        'send_to_template',
        sa.Column(
            'email_from_template_job_template_id',
            sa.UUID(),
            autoincrement=False,
            nullable=True,
        ),
    )
    op.create_foreign_key(
        op.f('send_to_template_email_from_template_job_template_id_fkey'),
        'send_to_template',
        'job_template_email_from_template',
        ['email_from_template_job_template_id'],
        ['id'],
    )
    op.drop_table('send_to_template_association')
    op.drop_table('send_to_template_note')
