import os
import time
import uuid
import logging

from datetime import timedelta
from datetime import datetime
from datetime import timezone

import sqlalchemy as sa

from markupsafe import escape
from markupsafe import Markup
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.orm import Session

from central_load_plan.engine import get_lsyrept_engine
from central_load_plan.extension import db
from central_load_plan.models.lsyrept import crew_members_from_ofp
from central_load_plan.parsers import FlightPlanParser

logger = logging.getLogger(__name__)

class OFPFile(db.Model):
    """
    OFP XML file scraped for data.
    """

    __tablename__ = 'ofp_file'

    __table_args__ = (
        # (original_path, mtime) index for existence check.
        sa.Index(
            'ix_ofp_file_original_path_mtime',
            'original_path',
            'mtime',
            unique = False,
        ),
    )

    id = sa.Column(sa.Uuid, primary_key=True, default=uuid.uuid4)

    original_path = sa.Column(
        sa.String,
        nullable = True,
        index = True,
        comment = 'Ingested path. Will often duplicate',
    )

    size = sa.Column(
        sa.Integer,
        nullable = False,
        comment = 'os.path.getsize value',
    )

    mtime = sa.Column(
        sa.DateTime(timezone=True),
        nullable = False,
        comment = 'os.path.getmtime value as datetime',
    )

    archive_path = sa.Column(
        sa.String,
        nullable = True,
        unique = True,
        info = {
            'help': 'Existing path.',
        },
        comment =
            'Path file was moved to for archiving. Field remains null until'
            ' work for the file is finished.',
    )

    @property
    def display_path(self):
        if self.archive_path is not None:
            return self.archive_path
        else:
            return self.original_path

    flight_plan_id = sa.Column(
        sa.String,
        nullable = False,
    )

    leg_departure_date_utc = sa.Column(
        sa.DateTime(timezone=True),
        nullable = False,
    )

    @property
    def leg_departure_date_utc_for_real(self):
        if self.leg_departure_date_utc:
            return self.leg_departure_date_utc.astimezone(timezone.utc)

    flight_origin_date = sa.Column(sa.Date)

    version_number = sa.Column(sa.String)

    flight_number = sa.Column(sa.String)

    flight_identifier = sa.Column(sa.String)

    @property
    def flight_identifier_first_three(self):
        if self.flight_identifier:
            return self.flight_identifier[:3]

    airline_id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('airline.id')
    )

    airline_object = sa.orm.relationship(
        'Airline',
    )

    airline_iata_code = association_proxy(
        'airline_object',
        'iata_code',
    )

    origin_airport_id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('airport.id'),
        nullable = False,
    )

    origin_airport = sa.orm.relationship(
        'Airport',
        foreign_keys = [origin_airport_id],
    )

    origin_iata = association_proxy(
        'origin_airport',
        'iata_code',
    )

    origin_icao = association_proxy(
        'origin_airport',
        'icao_code',
    )

    destination_airport_id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('airport.id'),
        nullable = False,
    )

    destination_airport = sa.orm.relationship(
        'Airport',
        foreign_keys = [destination_airport_id],
    )

    destination_iata = association_proxy(
        'destination_airport',
        'iata_code',
    )

    destination_icao = association_proxy(
        'destination_airport',
        'icao_code',
    )

    aircraft_registration_id = sa.Column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey('aircraft_registration.id'),
        nullable = False,
    )

    aircraft_registration = sa.orm.relationship(
        'AircraftRegistration',
    )

    aircraft_registration_number = association_proxy(
        'aircraft_registration',
        'registration_number',
    )

    estimated_block_time = sa.Column(sa.Time)

    estimated_time_enroute = sa.Column(sa.Time)

    scheduled_departure_time = sa.Column(sa.DateTime(timezone=True))

    @property
    def scheduled_departure_time_utc(self):
        if self.scheduled_departure_time:
            return self.scheduled_departure_time.astimezone(timezone.utc)

    estimated_departure_time = sa.Column(sa.DateTime(timezone=True))

    @property
    def estimated_departure_time_utc(self):
        if self.estimated_departure_time:
            return self.estimated_departure_time.astimezone(timezone.utc)

    planned_payload = sa.Column(sa.Integer)

    planned_payload_unit = sa.Column(sa.String)

    ramp_fuel = sa.Column(sa.Integer)

    ramp_fuel_unit = sa.Column(sa.String)

    fuel_burn = sa.Column(sa.Integer)

    fuel_burn_unit = sa.Column(sa.String)

    taxi_fuel = sa.Column(sa.Integer)

    taxi_fuel_unit = sa.Column(sa.String)

    takeoff_fuel = sa.Column(sa.Integer)

    takeoff_fuel_unit = sa.Column(sa.String)

    landing_fuel = sa.Column(sa.Integer)

    landing_fuel_unit = sa.Column(sa.String)

    ballast_fuel = sa.Column(sa.Integer)

    ballast_fuel_unit = sa.Column(sa.String)

    mzfw = sa.Column(sa.Integer)

    mzfw_unit = sa.Column(sa.String)

    mtow = sa.Column(sa.Integer)

    mtow_unit = sa.Column(sa.String)

    mldg = sa.Column(sa.Integer)

    mldg_unit = sa.Column(sa.String)

    @property
    def max_payload(self):
        calcs = [
            self.mtow - self.takeoff_fuel - self.dow,
            self.mldg - self.landing_fuel - self.dow,
            self.mzfw - self.dow,
        ]
        return min(calcs)

    dow = sa.Column(sa.Integer)

    dow_unit = sa.Column(sa.String)

    aircraft_equipment_status_list = sa.orm.relationship(
        'AircraftEquipmentStatus',
        back_populates = 'ofp_files',
    )

    crewmembers = sa.orm.relationship(
        'CrewMember',
        back_populates = 'ofp_files',
        order_by = 'CrewMember.seat_order',
    )

    jobs = sa.orm.relationship(
        'Job',
        back_populates = 'ofp_file',
        order_by = 'Job.execution_position',
    )

    @property
    def flight_origin_date_mdy(self):
        return self.flight_origin_date.strftime('%d%b%y')

    @property
    def estimated_arrival_time(self):
        return self.estimated_departure_time_utc + timedelta(
            hours = self.estimated_block_time.hour,
            minutes = self.estimated_block_time.minute,
        )

    @property
    def flight_identifier_first_three(self):
        return self.flight_identifier[:3]

    @property
    def unit_for_reporting(self):
        return f'{self.planned_payload_unit.upper()}S'

    @property
    def runtime(self):
        return datetime.now()

    __dict_keys__ = [
        'aircraft_equipment_status_list',
        'aircraft_registration',
        'airline_iata_code',
        'archive_path',
        'ballast_fuel',
        'ballast_fuel_unit',
        'crewmembers',
        'destination_iata',
        'dow',
        'dow_unit',
        'estimated_arrival_time',
        'estimated_block_time',
        'estimated_departure_time',
        'estimated_departure_time_utc',
        'estimated_time_enroute',
        'flight_identifier',
        'flight_identifier_first_three',
        'flight_number',
        'flight_origin_date',
        'flight_plan_id',
        'fuel_burn',
        'fuel_burn_unit',
        'id',
        'runtime',
        'landing_fuel',
        'landing_fuel_unit',
        'leg_departure_date_utc',
        'leg_departure_date_utc_for_real',
        'max_payload',
        'mldg',
        'mldg_unit',
        'mtow',
        'mtow_unit',
        'mzfw',
        'mzfw_unit',
        'origin_iata',
        'origin_icao',
        'original_path',
        'planned_payload',
        'planned_payload_unit',
        'ramp_fuel',
        'ramp_fuel_unit',
        'scheduled_departure_time',
        'scheduled_departure_time_utc',
        'takeoff_fuel',
        'takeoff_fuel_unit',
        'taxi_fuel',
        'taxi_fuel_unit',
        'unit_for_reporting',
        'version_number',
    ]

    def update_from_archive_path(self, session, path):
        """
        Scrape and deserialize the XML data again, and update this object.
        """
        from central_load_plan.schema import OperationalFlightPlanSchema

        if os.path.isfile(path) and os.path.getsize(path) > 0:
            # Is non-empty file.
            # Parse
            flight_plan_parser = FlightPlanParser()
            ofp_strings = flight_plan_parser.parse_path(path)

            # Deserialize
            ofp_schema = OperationalFlightPlanSchema()
            ofp_file = ofp_schema.load(ofp_strings, transient=True)

            ignore = set([
                'id',
                'archive_path',
                'crewmembers',
                'aircraft_equipment_status_list',
            ])
            for key in self.__dict_keys__:
                if key not in ignore:
                    try:
                        setattr(self, key, getattr(ofp_file, key))
                    except AttributeError:
                        # ignore properties without setters
                        pass

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__dict_keys__}

    def as_dict_with_crew(self):
        ofp_data = self.as_dict()

        engine = get_lsyrept_engine(self.airline_iata_code)
        logger.info('engine = %r', engine)
        with Session(engine) as session:
            crewmembers_result = crew_members_from_ofp(session, self)
            ofp_data['crewmembers'] = crewmembers_result['crew_members']

        return ofp_data

    @property
    def has_crew(self):
        ofp_data = self.as_dict_with_crew()
        return bool(ofp_data['crewmembers'])

    def render_as_definition_list_html(self):
        items = []

        for key in self.__dict_keys__:
            value = getattr(self, key)

            if value is None:
                continue

            if hasattr(value, 'render_as_html'):
                value = value.render_as_html()

            items.append(
                Markup(
                    f'<dt>{escape(key)}</dt><dd>{escape(value)}</dd>'
                )
            )

        return Markup(f'<dl class="ofp-file-data">{"".join(items)}</dl>')
