import smtplib
import uuid
import logging

from datetime import datetime
from email.message import EmailMessage
from html import escape

import sqlalchemy as sa

from flask import current_app
from jinja2 import TemplateError

from central_load_plan import rendering
from central_load_plan.extension import db
from central_load_plan.rendering import template_from_name

from .job_type import JobTypeEnum
from .polybase import Job

logger = logging.getLogger(__name__)

class EmailFromTemplateJob(Job):
    """
    Work to do against an OFP file object, created from a template.
    """

    __tablename__ = 'job_email_from_template'

    __mapper_args__ = {
        'polymorphic_identity': JobTypeEnum.EMAIL_FROM_TEMPLATE.name,
    }

    from_email_id = sa.Column(sa.Uuid(as_uuid=True), sa.ForeignKey('email.id'))

    from_email = sa.orm.relationship('Email')

    send_tos = sa.orm.relationship(
        'SendTo',
        back_populates = 'email_from_template_job',
    )

    template_name = sa.Column(sa.String, nullable=False)

    @db.validates('template_name')
    def validate_template_name(self, key, value):
        return value

    subject_id = sa.Column(
        sa.Uuid,
        sa.ForeignKey('subject.id'),
        nullable = False,
    )

    subject = sa.orm.relationship(
        'Subject',
        back_populates = '',
    )

    id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('job.id'),
        primary_key = True,
        default = uuid.uuid4,
    )

    def create_email(self):
        # Build OFP data
        ofp_data = self.ofp_file.as_dict_with_crew()

        # Resolve addresses
        from_addr = self.from_email.address.format(**ofp_data)

        # The proper matching send-to addresses are created by
        # the EmailFromTemplateJobTemplate.send_tos_for_conditions method.
        to_addresses = [
            send_to.email.address.format(**ofp_data)
            for send_to in self.send_tos
        ]

        to_addresses.append('Carl.Harris@airborneglobal.com')

        # Render subject from scraped data.
        subject_string = self.subject.template.format(**ofp_data)

        # Create email message.
        msg = EmailMessage()
        msg['Subject'] = subject_string
        msg['From'] = from_addr
        msg['To'] = ', '.join(to_addresses)
        msg['Auto-Submitted'] = 'auto-generated'

        body = rendering.render(self.template_name, ofp_data, self.ofp_file)
        msg.set_content(body)

        html_body = f'<pre>{escape(body)}</pre>'
        msg.add_alternative(html_body, subtype='html')

        return msg

    def do_work(self):
        # Wanted this to be like other extenions but that module imports the
        # base model.
        from central_load_plan.extension import smtp

        msg = self.create_email()

        # Send
        smtp.send_email(msg)
