from flask_wtf import FlaskForm
from wtforms import FieldList
from wtforms import StringField
from wtforms import SubmitField
from wtforms_sqlalchemy.fields import QuerySelectField

from central_load_plan.models import Email
from central_load_plan.models import OFPCondition

from .widget import DynamicListWidget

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

    notes = FieldList(
        StringField(),
        widget = DynamicListWidget(
            # need html template when list can be empty
            template = '<input type="text" name="notes-0" id="notes-0">',
        ),
    )

    update = SubmitField()
