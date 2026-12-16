"""Nested OFPCondition objects for combinator support

Revision ID: 125de6311db4
Revises: 908f8b608a09
Create Date: 2026-12-14 10:42:33.036522

"""
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision= '125de6311db4'
down_revision = '908f8b608a09'
branch_labels = None
depends_on = None

def upgrade():
    """Upgrade schema."""
    op.create_table(
        'ofp_condition_member',
        sa.Column('parent_id', sa.Uuid(), nullable=False, comment='Group OFPCondition objects together.'),
        sa.Column('child_id', sa.Uuid(), nullable=False, comment='OFPCondition object grouped under a parent.'),
        sa.Column('position', sa.Integer(), nullable=False, comment='Explicit ordering field for members of group.'),
        sa.ForeignKeyConstraint(['child_id'], ['ofp_condition.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['parent_id'], ['ofp_condition.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('parent_id', 'child_id'),
    )
    op.add_column(
        'ofp_condition',
        sa.Column(
            'combinator',
            sa.String(),
            nullable=True,
            comment='"and" / "or" for group conditions. null for leaf conditions.',
        ),
    )
    op.alter_column(
        'ofp_condition',
        'blurb',
        existing_type=sa.VARCHAR(),
        comment='Short description of the purpose of this condition.',
        existing_nullable=True
    )
    op.alter_column(
        'ofp_condition',
        'ofp_key',
        existing_type=sa.VARCHAR(),
        nullable=True,
        comment='An attribute of OFPFile. If null, this condition is participating as a grouping of OFPCondition objects.',
    )
    op.alter_column(
        'ofp_condition',
        'operator',
        existing_type=sa.VARCHAR(),
        comment='Name of Python operator module function to use to compare ofp_key against an OFPFile object.',
        existing_nullable=True,
    )
    op.create_check_constraint(
        'ck_ofp_condition_leaf_or_group',
        'ofp_condition',
        # Constraint prevents condition defined as leaf and group at the same time.
        '(combinator is NULL and ofp_key IS NOT NULL AND operator IS NOT NULL) or (combinator is NOT NULL and ofp_key IS NULL and operator IS NULL)'
    )

def downgrade():
    """Downgrade schema."""
    op.drop_constraint('ck_ofp_condition_leaf_or_group', 'ofp_condition', type_='check')
    op.alter_column('ofp_condition', 'operator',
               existing_type=sa.VARCHAR(),
               comment=None,
               existing_comment='Name of Python operator module function to use to compare ofp_key against an OFPFile object.',
               existing_nullable=True)
    op.alter_column('ofp_condition', 'ofp_key',
               existing_type=sa.VARCHAR(),
               nullable=False,
               comment=None,
               existing_comment='An attribute of OFPFile. If null, this condition is participating as a grouping of OFPCondition objects.')
    op.alter_column('ofp_condition', 'blurb',
               existing_type=sa.VARCHAR(),
               comment=None,
               existing_comment='Short description of the purpose of this condition.',
               existing_nullable=True)
    op.drop_column('ofp_condition', 'combinator')
    op.drop_table('ofp_condition_member')
