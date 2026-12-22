import sqlalchemy as sa

from flask_wtf import FlaskForm
from wtforms import FieldList
from wtforms import Form
from wtforms import FormField
from wtforms import RadioField
from wtforms import SelectField
from wtforms import StringField
from wtforms import SubmitField
from wtforms import TimeField
from wtforms.validators import DataRequired
from wtforms.validators import ValidationError
from wtforms_sqlalchemy.fields import QuerySelectField

from central_load_plan.extension import db
from central_load_plan.models import JobTemplate
from central_load_plan.models import JobType
from central_load_plan.models import JobTypeEnum
from central_load_plan.models import OFPCondition
from central_load_plan.models import OFPConditionValue
from central_load_plan.models import OFPFile
from central_load_plan.field import JSONField

from .widget import DynamicListWidget

from .constant import NONE_VALUE

def coerce_string_to_none(value):
    value = str(value)
    if value == NONE_VALUE:
        return None
    else:
        return value

def validate_values_for_operator(form, values_field):
    if form.operator.data != 'contains':
        if len(values_field.data) > 1:
            raise ValidationError(f'Only only value for {form.operator.data} allowed')

def ofp_key_select_field(**kwargs):
    choices = [(NONE_VALUE, '(None)')] + [(key, key) for key in OFPCondition.valid_ofp_key_values()]
    kwargs.setdefault('choices', choices)
    kwargs.setdefault('default', '')
    kwargs.setdefault('coerce', coerce_string_to_none)
    return SelectField(**kwargs)

def operator_select_field(**kwargs):
    choices = [(NONE_VALUE, '(None)')]
    choices.extend((key, val.title()) for key, val in OFPCondition.__operators_choices__)
    kwargs.setdefault('choices', choices)
    kwargs.setdefault('default', '')
    kwargs.setdefault('coerce', coerce_string_to_none)
    return SelectField(**kwargs)

def values_field_list(**kwargs):
    kwargs.setdefault('unbound_field', FormField(OFPConditionValueFieldForm))
    kwargs.setdefault('min_entries', 1)
    kwargs.setdefault('widget', DynamicListWidget(template=None))
    return FieldList(**kwargs)

def combinator_select_field(**kwargs):
    choices = [(NONE_VALUE, '(None)')] + [(key, key.title()) for key, funcs in OFPCondition.__combinators__.items()]
    kwargs.setdefault('choices', choices)
    kwargs.setdefault('coerce', coerce_string_to_none)
    return SelectField(**kwargs)

class OFPConditionValueFieldForm(FlaskForm):

    value = StringField()


class OFPConditionForm(FlaskForm):

    name = StringField()

    blurb = StringField()

    # Leaf fields
    ofp_key = ofp_key_select_field()

    operator = operator_select_field()

    # Group Fields
    combinator = combinator_select_field()

    # Leaf field
    bare_values = FieldList(
        label = 'values',
        unbound_field = StringField(),
        min_entries =1,
        widget = DynamicListWidget(template=None),
    )

    submit = SubmitField('Update')

    delete = SubmitField('Delete')

    #def populate_obj(self, obj):
    #    # populate from normal fields
    #    for field_name in ['name', 'blurb', 'ofp_key', 'operator', 'combinator']:
    #        if hasattr(self, field_name):
    #            setattr(obj, field_name, getattr(self, field_name).data)

    #    # nested FieldList -> OFPConditionValue
    #    if hasattr(self, 'values'):
    #        # Clear existing related objects
    #        obj.values.clear()

    #        for i, value_form in enumerate(self.values):
    #            # Either update existing object if editing or create new
    #            val_obj = OFPConditionValue(value=value_form.value.data, position=i)
    #            obj.values.append(val_obj)


class OFPConditionMemberForm(FlaskForm):

    parent = QuerySelectField(
        query_factory = OFPCondition.query_factory,
        get_label = 'name',
        allow_blank = False,
    )

    child = QuerySelectField(
        query_factory = OFPCondition.query_factory,
        get_label = 'name',
        allow_blank = False,
    )

    submit = SubmitField('Update')

    delete = SubmitField('Delete')


def ofp_condition_name_is_unique(form, field):
    if not form.delete.data:
        query = (
            db.select(OFPCondition)
            .where(OFPCondition.name == field.data)
        )
        exists = db.session.scalars(query).one_or_none()
        if exists:
            raise ValidationError(f'Name already exists')
