import uuid

import sqlalchemy as sa

from markupsafe import Markup
from sqlalchemy.ext.associationproxy import association_proxy

from central_load_plan.extension import db

from ..job import SendTo

class SendToTemplate(db.Model):
    """
    A template describing the email to send to and an optional condition
    against OFP data. This class is how we get extra, finer per-email control
    over what emails go out for an OFP condition against, say,
    EmailFromTemplateJobTemplate objects.
    """

    __tablename__ = 'send_to_template'

    __ui_description__ = Markup("""
    <h3>SendToTemplate</h3>
    <p>Defines an email recipient and, optionally, a condition that controls when
    that recipient receives the email.</p>

    <p>The email template determines when an email is sent. This setting provides
    additional control over who receives it.</p>

    <p>Without a condition, the recipient always receives the email. With a
    condition, the recipient receives it only when the condition matches the
    flight plan.</p>
    """)

    __job_class__ = SendTo

    id = db.Column(
        db.Uuid,
        primary_key = True,
        default = uuid.uuid4,
    )

    name = sa.Column(sa.String, unique=True, nullable=False)

    notes_objects = db.orm.relationship(
        'SendToTemplateNote',
        back_populates = 'send_to_template',
        cascade = 'all, delete-orphan',
    )

    notes = association_proxy(
        'notes_objects',
        'text',
        creator = lambda text: SendToTemplateNote(
            text = text,
        ),
    )

    @property
    def notes_as_html_list(self):
        if self.notes:
            html = ['<ul>']
            for note in self.notes:
                html.append(f'<li>{ note }</li>')
            return Markup(''.join(html))

    # OFP Condition to add related email to final send to list.
    ofp_condition_id = sa.Column(
        sa.ForeignKey('ofp_condition.id'),
    )

    ofp_condition = sa.orm.relationship(
        'OFPCondition',
        back_populates = 'send_to_templates',
    )

    ofp_condition_name = association_proxy(
        'ofp_condition',
        'name',
    )

    # Email to append to list if OFPCondition is met.
    email_id = sa.Column(sa.Uuid, sa.ForeignKey('email.id'))

    email = sa.orm.relationship(
        'Email',
        back_populates = 'send_to_templates',
    )

    email_from_template_associations = db.orm.relationship(
        'SendToTemplateAssociation',
        back_populates = 'send_to_template',
        cascade = 'all, delete-orphan',
    )

    @property
    def ofp_condition_as_html(self):
        if self.ofp_condition is None:
            return 'No condition--always send'
        else:
            return self.ofp_condition.condition_as_html

    @property
    def address_html_with_condition(self):
        """
        Produce an HTML, short brief of what emails get sent under what
        conditions.
        """
        html = []
        if self.ofp_condition:
            html.append(
                f'Send to <address>{self.email.address}</address> when'
                f' {self.ofp_condition.condition_as_html}')
        else:
            html.append(f'Always send to <address>{self.email.address}</address>')

        return Markup(''.join(html))

    def make_job(self):
        return self.__job_class__(
            email = self.email,
        )

    @classmethod
    def query_factory(cls):
        return db.session.scalars(db.select(SendToTemplate)).all()


class SendToTemplateNote(db.Model):
    """
    Stores contextual notes about a SendToTemplate, including its history,
    modifications, and the reasoning behind decisions that might otherwise be
    difficult to understand later.
    """

    __tablename__ = 'send_to_template_note'

    id = db.Column(
        db.Uuid,
        primary_key = True,
        default = uuid.uuid4,
    )

    send_to_template_id = db.Column(
        db.Uuid,
        db.ForeignKey('send_to_template.id'),
        nullable = False,
    )

    send_to_template = db.orm.relationship(
        'SendToTemplate',
        back_populates = 'notes_objects',
    )
    
    text = db.Column(
        db.String,
        nullable = False,
    )
