from central_load_plan.extension import db

class SendToTemplateAssociation(db.Model):
    """
    Association between an EmailFromTemplateJobTemplate and a reusable
    SendToTemplate. Allows the same SendToTemplate to be shared by multiple
    email job templates.
    """   

    __tablename__ = 'send_to_template_association'

    send_to_template_id = db.Column(
        db.Uuid,
        db.ForeignKey('send_to_template.id'),
        primary_key = True,
    )

    send_to_template = db.orm.relationship(
        'SendToTemplate',
        back_populates = 'email_from_template_associations',
    )

    email_from_template_job_template_id = db.Column(
        db.Uuid,
        db.ForeignKey('job_template_email_from_template.id'),
        primary_key = True,
    )

    email_from_template_job_template = db.orm.relationship(
        'EmailFromTemplateJobTemplate',
        back_populates = 'send_to_associations',
    )
