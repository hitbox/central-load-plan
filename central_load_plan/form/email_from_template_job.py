from flask_wtf import FlaskForm
from wtforms import BooleanField
from wtforms import FieldList
from wtforms import FormField
from wtforms import PasswordField
from wtforms import SelectField
from wtforms import StringField
from wtforms import SubmitField
from wtforms.validators import DataRequired
from wtforms_sqlalchemy.fields import QuerySelectField

from central_load_plan.rendering import all_template_names
from central_load_plan.extension import db
from central_load_plan.models import OFPCondition
from central_load_plan.models import SendToTemplate
from central_load_plan.models import Subject

from .job_template import JobTemplateForm
from .job_template import SendToTemplateAddressForm
from .job_template import render_field_list
from .widget import DynamicListWidget

def ofp_conditions():
    return db.session.scalars(db.select(OFPCondition)).all()

class EditEmailFromTemplateJobTemplateForm(JobTemplateForm):
    """
    Edit EmailFromTemplateJobTemplate object.
    """

    ofp_condition = QuerySelectField(
        query_factory = OFPCondition.query_factory,
        get_label = 'name',
        allow_blank = True,
    )

    template_name = SelectField(
        validators = [DataRequired()],
    )

    subject = QuerySelectField(
        query_factory = Subject.query_factory,
        get_label = 'name_or_template',
        validators = [DataRequired()],
    )

    send_tos = FieldList(
        QuerySelectField(
            query_factory = SendToTemplate.query_factory,
            get_label = 'name',
        ),
        min_entries = 1,
        widget = DynamicListWidget(
            template = '',
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.template_name.choices = [(name, name) for name in all_template_names()]
