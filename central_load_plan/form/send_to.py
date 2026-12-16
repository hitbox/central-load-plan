from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms import SubmitField
from wtforms_sqlalchemy.fields import QuerySelectField

from central_load_plan.models import Email
from central_load_plan.models import OFPCondition

class EditSendToTemplateForm(FlaskForm):

    name = StringField()

    ofp_condition = QuerySelectField(
        query_factory = OFPCondition.query_factory,
        get_label = 'name',
        allow_blank = True,
    )

    email = QuerySelectField(
        query_factory = Email.query_factory,
        get_label = 'name_or_address',
    )

    update = SubmitField()
