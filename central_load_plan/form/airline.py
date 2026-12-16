from flask_wtf import FlaskForm
from wtforms import PasswordField
from wtforms import StringField
from wtforms import SubmitField

class AirlineForm(FlaskForm):
    """
    Edit Airline database object.
    """

    iata_code = StringField()

    icao_code = StringField()

    update = SubmitField()
    delete = SubmitField()
