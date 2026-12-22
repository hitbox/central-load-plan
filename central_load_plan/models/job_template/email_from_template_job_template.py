import os
import uuid

import sqlalchemy as sa

from markupsafe import Markup
from markupsafe import escape
from sqlalchemy.ext.associationproxy import association_proxy

from ..job import EmailFromTemplateJob
from ..job import JobTypeEnum

from .send_to_template_association import SendToTemplateAssociation

from central_load_plan import rendering
from central_load_plan.extension import db

from .polybase import JobTemplate

class EmailFromTemplateJobTemplate(JobTemplate):
    """
    A JobTemplate with the values to conditionally create a Job object that
    sends emails using a reusable Subject and Jinja2 body template.
    """

    __job_class__ = EmailFromTemplateJob

    __tablename__ = 'job_template_email_from_template'

    __table_args__ = {
        'comment':
            'Template for job to send an email whose body is produced from a'
            ' jinja2 template, to a list of recipients',
    }

    __python_defaults__ = {
        'execution_position': 10,
        'min_size': 1, # no empty files
    }

    __mapper_args__ = {
        'polymorphic_identity': JobTypeEnum.EMAIL_FROM_TEMPLATE.name,
    }

    id = db.Column(
        db.Uuid,
        db.ForeignKey('job_template.id'),
        primary_key = True,
        default = uuid.uuid4,
    )

    @property
    def send_tos_html_list(self):
        html = ['<ul>']
        for recipient in self.send_tos:
            html.append(f'<li>{recipient.address_html_with_condition}</li>')
        html.append('</ul>')
        return Markup(''.join(html))

    from_email_id = db.Column(db.Uuid, db.ForeignKey('email.id'))

    from_email = db.orm.relationship('Email')

    template_name = db.Column(db.String, nullable=False)

    subject_id = db.Column(
        db.Uuid,
        db.ForeignKey('subject.id'),
        nullable = False,
    )

    subject = db.orm.relationship(
        'Subject',
        back_populates = 'email_from_template_job_templates',
    )

    send_to_associations = db.orm.relationship(
        'SendToTemplateAssociation',
        back_populates = 'email_from_template_job_template',
        cascade = 'all, delete-orphan',
    )

    send_tos = association_proxy(
        'send_to_associations',
        'send_to_template',
        creator = lambda send_to: SendToTemplateAssociation(
            send_to_template = send_to,
        )
    )

    @sa.orm.validates('template_name')
    def validate_template_name(self, key, value):
        # Let raise for missing template name.
        rendering.template_from_name(value)
        return value

    def send_tos_for_conditions(self, ofp_file):
        """
        List of matching send-to addresses.
        """
        send_tos = []
        for send_to_template in self.send_tos:
            # Has OFPCondition and it matches or no condition.
            if (
                send_to_template.ofp_condition is None
                or
                send_to_template.ofp_condition.is_match(ofp_file)
            ):
                send_tos.append(send_to_template.make_job())
        return send_tos

    def is_match(self, ofp_file):
        return self.ofp_condition.is_match(ofp_file)

    def make_job(self, ofp_file):
        # polybase.Job:
        kwargs = {
            'ofp_file': ofp_file,
            'job_template': self,
        }

        # EmailFromTemplateJob subclass:
        kwargs.update({
            'from_email': self.from_email,
            'send_tos': self.send_tos_for_conditions(ofp_file),
            'template_name': self.template_name,
            'subject': self.subject,
            'execution_position': self.execution_position,
        })

        return self.__job_class__(**kwargs)

    def html_preview(self, ofp_file):
        """
        HTML Markup for preview of the email this job template would produce.
        """
        ofp_data = ofp_file.as_dict_with_crew()

        html = ['<div>']

        html.append('<p>Name</p>')
        html.append(f'<pre>{self.name}</pre>')

        html.append('<p>For OFP File</p>')
        html.append(f'<pre class="value">{os.path.normpath(ofp_file.display_path)}</pre>')

        html.append('<p>From:</p>')
        html.append(
            '<pre class="value">'
            f'{ self.from_email.address.format(**ofp_data) }'
            '</pre>'
        )

        html.append('<p>To:</p>')
        for send_to in self.send_tos_for_conditions(ofp_file):
            address = send_to.email.address.format(**ofp_data)
            html.append(f'<pre class="value">{ address }</pre>')

        subject = self.subject.format(**ofp_data)
        html.append('<p>Subject:</p>')
        html.append(f'<pre class="value">{ subject }</pre>')

        ofp_data['ofp_file'] = ofp_file
        body = rendering.render(self.template_name, ofp_data)
        html.append('<p>Email Body:</p>')
        html.append(f'<pre class="value">{ body }</pre>')

        html.append('<p>OFP XML File Contents:</p>')
        with open(ofp_file.archive_path, 'r') as f:
            file_contents = escape(f.read())
            html.append(f'<pre class="xml value">{file_contents}</pre>')

        html.append('</div>')
        return Markup(''.join(html))
