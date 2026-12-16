import uuid

import sqlalchemy as sa

from markupsafe import escape
from markupsafe import Markup

from central_load_plan.extension import db

class AircraftRegistration(db.Model):
    """
    Aircraft registration code.
    """

    __tablename__ = 'aircraft_registration'

    id = sa.Column(sa.Uuid, primary_key=True, default=uuid.uuid4)

    registration_number = sa.Column(
        sa.String,
        unique = True,
        nullable = False,
    )

    def render_as_html(self):
        return Markup(f'<pre>{self.registration_number}</pre>')
