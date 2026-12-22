import uuid

from markupsafe import Markup

from central_load_plan.extension import db

from .polybase import JobTemplate

class Subject(db.Model):
    """
    Reusable object containing the Python format string for email subjects.
    """

    __tablename__ = 'subject'

    id = db.Column(
        db.Uuid,
        primary_key = True,
        default = uuid.uuid4,
    )

    name = db.Column(
        db.String,
        nullable = True,
        comment = 'Short name for subject object',
    )

    template = db.Column(
        db.String,
        nullable=False,
        comment = 'Python format string given scraped OFP data for email subject',
    )

    email_from_template_job_templates = db.orm.relationship(
        'EmailFromTemplateJobTemplate',
        back_populates = 'subject'
    )

    email_from_template_job = db.orm.relationship(
        'EmailFromTemplateJob',
        back_populates = 'subject',
    )

    @classmethod
    def query_factory(cls):
        return db.session.scalars(db.select(cls).order_by(cls.template)).all()

    @property
    def template_as_html(self):
        return Markup(f'<pre class="shorten">{self.template}</pre>')

    @property
    def name_or_template(self):
        if self.name is not None:
            return self.name
        return self.template
