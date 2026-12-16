"""Lift (email) Subject up to an object

Revision ID: 3c0038aa6836
Revises: 125de6311db4
Create Date: 2026-12-16 15:00:42.245375

"""
import uuid
import sqlalchemy as sa

from alembic import op


# revision identifiers, used by Alembic.
revision= '3c0038aa6836'
down_revision = '125de6311db4'
branch_labels = None
depends_on = None


def upgrade():
    """Upgrade schema."""
    op.create_table(
        'subject',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String),
        sa.Column(
            'template',
            sa.String(),
            nullable=False,
            comment='Python format string given scraped OFP data for email subject',
        ),
        sa.PrimaryKeyConstraint('id')
    )
    # New FK columns to Subject objects
    op.add_column(
        'job_email_from_template',
        sa.Column(
            'subject_id',
            sa.Uuid(),
            nullable=True,
        ),
    )
    op.add_column(
        'job_template_email_from_template',
        sa.Column(
            'subject_id',
            sa.Uuid(),
            nullable=True,
        ),
    )

    connection = op.get_bind()

    tables = (
        'job_email_from_template',
        'job_template_email_from_template',
    )

    subjects = {}

    # Collect distinct subject strings from both tables.
    for table in tables:
        result = connection.execute(
            sa.text(f'SELECT DISTINCT subject FROM {table}')
        )

        for row in result:
            subjects[row.subject] = subjects.get(row.subject, uuid.uuid4())

    # Create the Subject records.
    connection.execute(
        sa.text(
            'INSERT INTO subject (id, template) '
            'VALUES (:id, :template)'
        ),
        [
            {'id': subject_id, 'template': template}
            for template, subject_id in subjects.items()
        ],
    )

    # Update the existing objects to reference their Subject records.
    for table in tables:
        for template, subject_id in subjects.items():
            connection.execute(
                sa.text(
                    f'UPDATE {table} '
                    'SET subject_id = :subject_id '
                    'WHERE subject = :template'
                ),
                {
                    'subject_id': subject_id,
                    'template': template,
                },
            )

    # Now that every existing row has a subject_id, enforce NOT NULL.
    for table in tables:
        op.alter_column(
            table,
            'subject_id',
            nullable=False,
        )

    op.create_foreign_key(
        None,
        'job_email_from_template',
        'subject',
        ['subject_id'],
        ['id'],
    )
    op.drop_column('job_email_from_template', 'subject')
    op.create_foreign_key(
        None,
        'job_template_email_from_template',
        'subject',
        ['subject_id'],
        ['id'],
    )
    # Drop old string subject field.
    op.drop_column(
        'job_template_email_from_template',
        'subject',
    )

def downgrade():
    """Downgrade schema."""
    op.add_column('job_template_email_from_template', sa.Column('subject', sa.VARCHAR(), autoincrement=False, nullable=False, comment='Format string given scraped OFP data for email subject'))
    op.drop_constraint(None, 'job_template_email_from_template', type_='foreignkey')
    op.drop_column('job_template_email_from_template', 'subject_id')
    op.add_column('job_email_from_template', sa.Column('subject', sa.VARCHAR(), autoincrement=False, nullable=False, comment='Format string given scraped OFP data for email subject'))
    op.drop_constraint(None, 'job_email_from_template', type_='foreignkey')
    op.drop_column('job_email_from_template', 'subject_id')
    op.drop_table('subject')
