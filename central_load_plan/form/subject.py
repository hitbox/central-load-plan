from flask_wtf import FlaskForm
from wtforms import PasswordField
from wtforms import StringField
from wtforms import SubmitField
from wtforms.validators import DataRequired

class EditSubjectForm(FlaskForm):
    """
    Edit Subject database objects.
    """

    name = StringField()

    template = StringField(
        validators = [DataRequired()]
    )

    update = SubmitField()
    delete = SubmitField()
