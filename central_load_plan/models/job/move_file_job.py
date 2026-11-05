import os
import shutil
import uuid
import logging

import sqlalchemy as sa

from .job_type import JobTypeEnum
from .polybase import Job

logger = logging.getLogger(__name__)

class MoveFileJob(Job):
    """
    Move the original OFPFile object job. Meant to be an archiving step to
    avoid duplicate work.
    """

    __tablename__ = 'job_move_file'

    __mapper_args__ = {
        'polymorphic_identity': JobTypeEnum.MOVE_FILE.name,
    }

    id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('job.id'),
        primary_key = True,
        default = uuid.uuid4,
    )

    destination_path = sa.Column(
        sa.String,
        nullable=False,
        comment =
            'Python format string taking OFP data to produce'
            ' the destination path.',
    )

    def do_work(self):
        if self.ofp_file.original_path is None and self.ofp_file.archive_path is not None:
            logger.warning(
                'skipping move, file appears to be loaded'
                ' from archive %s', self.ofp_file.archive_path)
            return

        ofp_data = self.ofp_file.as_dict_with_crew()

        destination = self.destination_path.format(**ofp_data)
        if os.path.exists(destination):
            logger.warning('skipping, destination already exists %s', destination)
            return

        dirpath = os.path.dirname(destination)
        os.makedirs(dirpath, exist_ok=True)

        if os.path.exists(self.ofp_file.original_path):
            shutil.move(self.ofp_file.original_path, destination)

            self.ofp_file.archive_path = destination

            logger.info('move %r to %r', self.ofp_file.original_path, destination)
