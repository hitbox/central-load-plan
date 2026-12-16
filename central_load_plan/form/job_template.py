from flask_wtf import FlaskForm
from wtforms import FieldList
from wtforms import FormField
from wtforms import IntegerField
from wtforms import BooleanField
from wtforms import SelectField
from wtforms import StringField
from wtforms import SubmitField
from wtforms import TextAreaField
from wtforms.validators import DataRequired
from wtforms.validators import ValidationError
from wtforms_sqlalchemy.fields import QuerySelectField

from central_load_plan.extension import db
from central_load_plan.models import JobTemplate
from central_load_plan.models import JobType
from central_load_plan.models import JobTypeEnum
from central_load_plan.models import OFPCondition

from .email import EmailAddressForm
from .widget import render_field_list

class RequiredJSONFields:

    def __init__(self, fieldnames):
        self.fieldnames = set(fieldnames)

    def __call__(self, form, field):
        missing_fields = self.fieldnames.difference(field.data.keys())
        if missing_fields:
            raise ValidationError(f'Missing required fields {missing_fields}')

email_required_json_fields = RequiredJSONFields(['From', 'Subject', 'To', 'template'])

write_file_required_json_fields = RequiredJSONFields(['template', 'output_format'])

def validate_job_template_parameters_for_job_type(form, field):
    if form.job_type_id.data == JobTypeEnum.SEND_EMAIL.instance().name:
        email_required_json_fields(form, field)
    elif form.job_type_id.data == JobTypeEnum.WRITE_FILE.instance().name:
        write_file_required_json_fields(form, field)

class JobTemplateTypeForm(FlaskForm):
    """
    Choose initial, required fields to create a JobTemplate concrete class.
    """

    name = StringField(
        validators = [DataRequired()],
    )

    job_type = QuerySelectField(
        label = 'Job Type',
        query_factory = lambda: db.session.scalars(db.select(JobType).order_by(JobType.name)),
        get_label = 'name',
        validators = [DataRequired()],
    )

    submit = SubmitField('Create new JobTemplate object')


class JobTemplateForm(FlaskForm):

    name = StringField(
        validators = [
            DataRequired(),
        ],
    )

    is_enabled = BooleanField(
        label = 'Enabled?',
        default = True,
    )

    ofp_condition = QuerySelectField(
        label = 'OFP Condition',
        query_factory = lambda: db.session.scalars(db.select(OFPCondition).order_by(OFPCondition.name)),
        get_label = 'name',
    )

    execution_position = IntegerField(
        render_kw = {
            'title': JobTemplate.execution_position.property.columns[0].comment,
        },
    )

    submit = SubmitField('Save/Update')

    delete = SubmitField('Delete')


class SendToTemplateAddressForm(JobTemplateForm):

    email = FormField(EmailAddressForm)


class SendToTemplateForm(JobTemplateForm):

    email = FormField(EmailAddressForm)

    template_name = StringField()


class EmailFromTemplateJobTemplateForm(JobTemplateForm):

    send_tos = FieldList(
        FormField(SendToTemplateForm, widget=render_field_list),
        widget = render_field_list,
    )


class FileFromTemplateJobTemplateForm(JobTemplateForm):
    pass


class JSONOutputJobTemplateForm(JobTemplateForm):

    output_path = TextAreaField(
        render_kw = {
            'cols': 80,
            'rows': 4,
        },
    )


class MoveFileJobTemplateForm(JobTemplateForm):

    destination_path = TextAreaField(
        render_kw = {
            'cols': 80,
            'rows': 4,
        },
    )
