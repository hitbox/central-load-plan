import operator as py_operator
import uuid

from operator import attrgetter

import sqlalchemy as sa

from english import english_list
from flask_login import UserMixin
from markupsafe import Markup
from sqlalchemy.ext.associationproxy import AssociationProxy
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.ext.orderinglist import ordering_list

from central_load_plan.extension import db
from .mixin import ModelMixin

from .ofp_file import OFPFile

def get_column_type(model, name):
    """
    Get column type attribute from model by name. Drilling for associatonproxy
    attributes too.
    """
    mapper = sa.inspect(model)

    if name in mapper.columns:
        return mapper.columns[name].type

    attr = getattr(model, name, None)

    if isinstance(attr, AssociationProxy):
        rel = mapper.relationships[attr.target_collection]
        return rel.mapper.columns[attr.value_attr].type

    # InstrumentedAttribute/ColumnProperty
    prop = getattr(attr, 'property', None)
    if isinstance(prop, db.ColumnProperty):
        return prop.columns[0].type

    return None

class OFPConditionMember(db.Model):
    """
    Associate an OFPCondition object with a parent.
    """

    __tablename__ = 'ofp_condition_member'

    parent_id = sa.Column(
        sa.Uuid,
        # Delete OFPCondition object's membership in this table if it is
        # deleted in its own table.
        sa.ForeignKey('ofp_condition.id', ondelete='CASCADE'),
        primary_key = True,
        comment = 'Group OFPCondition objects together.',
    )

    child_id = sa.Column(
        sa.Uuid,
        sa.ForeignKey('ofp_condition.id', ondelete='RESTRICT'),
        primary_key = True,
        comment = 'OFPCondition object grouped under a parent.',
    )

    position = sa.Column(
        sa.Integer,
        nullable = False,
        default = 0,
        comment = 'Explicit ordering field for members of group.',
    )

    parent = sa.orm.relationship(
        'OFPCondition',
        foreign_keys = [parent_id],
        back_populates = 'member_links',
        doc = 'Parent of a group of conditions.',
    )

    child = sa.orm.relationship(
        'OFPCondition',
        foreign_keys = [child_id],
        back_populates = 'parent_links',
        doc = 'A condition in the parent group.',
    )


class OFPCondition(db.Model):
    """
    Conditional expression to test against parsed and deserialized OFP XML file data.
    """

    __tablename__ = 'ofp_condition'

    __operators_choices__ = [
        ('eq', 'equals'),
        ('ne', 'not equals'),
        ('lt', 'less than'),
        ('le', 'less than or equal'),
        ('gt', 'greater than'),
        ('ge', 'greater than or equal'),
        ('contains', 'contains'),
        ('ilike', 'case-insensitive regex'),
    ]

    __valid_operators__ = {
        'eq': py_operator.eq,
        'ne': py_operator.ne,
        'lt': py_operator.lt,
        'le': py_operator.le,
        'gt': py_operator.gt,
        'ge': py_operator.ge,
        'contains': lambda col, val: col.contains(val),
        'ilike': lambda col, val: col.ilike(val),
    }

    __symbols__ = {
        'eq': '==',
        'ne': '!=',
        'lt': '<',
        'le': '<=',
        'gt': '>',
        'ge': '>=',
        'contains': 'in',
        'ilike': 'ilike',
    }

    id = sa.Column(sa.Uuid, primary_key=True, default=uuid.uuid4)

    name = sa.Column(sa.String, unique=True, nullable=False)

    blurb = sa.Column(
        sa.String,
        nullable = True,
        comment = 'Short description of the purpose of this condition.'
    )
    blurb.info.update({'help': blurb.comment})

    __table_args__ = (
        # Prevent defining a condition that is both a leaf and a group.
        sa.CheckConstraint(
            '(combinator is NULL and ofp_key IS NOT NULL AND operator IS NOT NULL)'
            ' or '
            '(combinator is NOT NULL and ofp_key IS NULL and operator IS NULL)',
            name = 'ck_ofp_condition_leaf_or_group',
            comment = 'A condition is either a leaf (ofp_key and operator) or a group (combinator).',
        ),
    )

    ofp_key = sa.Column(
        sa.String,
        nullable = True,
        comment =
            'An attribute of OFPFile. If null, this condition is participating'
            ' as a grouping of OFPCondition objects.',
    )

    operator = sa.Column(
        sa.String,
        nullable = True,
        comment =
            'Name of Python operator module function to use to compare ofp_key'
            ' against an OFPFile object.',
    )

    operator.info.update({'help': operator.comment})

    @sa.orm.validates('operator')
    def validate_operator(self, key, value):
        from central_load_plan.form.constant import NONE_VALUE
        if value is None or value is NONE_VALUE:
            return None
        if value not in self.__valid_operators__:
            raise ValueError(f'{value} not in {self.__valid_operators__}')
        return value

    __combinators__ = {
        'and': (all, sa.and_),
        'or': (any, sa.or_),
    }

    combinator = sa.Column(
        sa.String,
        nullable = True,
        comment = '"and" / "or" for group conditions. null for leaf conditions.',
    )

    combinator.info.update({'help': combinator.comment})

    @sa.orm.validates('combinator')
    def validate_combinator(self, key, value):
        if value is not None and value not in self.__combinators__:
            raise ValueError(f'{value} not in {list(self.__combinators__)}')
        return value

    values = sa.orm.relationship(
        'OFPConditionValue',
        back_populates = 'ofp_conditions',
        cascade = 'all, delete-orphan',
        order_by = 'OFPConditionValue.position',
        collection_class = ordering_list('position')
    )

    bare_values = association_proxy(
        'values',
        'value',
        creator = lambda value: OFPConditionValue(
            value = value,
        ),
    )

    member_links = sa.orm.relationship(
        'OFPConditionMember',
        back_populates = 'parent',
        foreign_keys = 'OFPConditionMember.parent_id',
        order_by = 'OFPConditionMember.position',
        cascade = 'all, delete-orphan', # avoid null parent link rows
        collection_class = ordering_list('position'),
        doc = 
            'Link rows to the member conditions of this group, ordered by'
            ' position. Empty for leaf condition.'
    )

    parent_links = sa.orm.relationship(
        'OFPConditionMember',
        back_populates = 'child',
        foreign_keys = 'OFPConditionMember.child_id',
        doc = 'Link rows for every group this condition is a member of.',
    )

    children = association_proxy(
        'member_links',
        'child',
        creator = lambda child: OFPConditionMember(child=child),
    )

    jobs = sa.orm.relationship(
        'JobTemplate',
        back_populates = 'ofp_condition',
    )

    send_to_templates = db.orm.relationship(
        'SendToTemplate',
        back_populates = 'ofp_condition',
    )

    @classmethod
    def valid_ofp_key_values(cls):
        mapper = sa.inspect(OFPFile)
        return list(dir(OFPFile))

    @sa.orm.validates('ofp_key')
    def validate_ofp_key(self, key, value):
        """
        ofp_key must be an attribute name of OFPFile
        """
        mapper = sa.inspect(OFPFile)
        if value is not None and value not in dir(OFPFile):
            raise ValueError(f'{value} is not an attribute of OFPFile')
        return value

    @classmethod
    def choices_for_select_field(cls, session, include_none=True):
        choices = [(obj.id, obj.name) for obj in session.scalars(sa.select(cls))]
        if include_none:
            item = ('', '(None)')
            choices.insert(0, item)
        return choices

    def _coerce_value(self, column, value):
        type_ = get_column_type(OFPFile, column.key)
        python_type = type_.python_type
        return python_type(value)

    def to_expression(self):
        """
        Create SQLAlchemy clause for SQL expression.
        """
        if self.combinator:
            py_func, sql_func = self.__combinators__[self.combinator]
            func_args = [child.to_expression() for child in self.children]
            return sql_func(*func_args)
        else:
            op = self.__valid_operators__[self.operator]

            values = [ofp_condition_value.to_expression() for ofp_condition_value in self.values]

            if self.operator != 'contains':
                values = values[0]

            attr = getattr(OFPFile, self.ofp_key)

            return op(attr, values)

    def to_expression_string(self):
        if self.combinator:
            return self.to_expression_combinator_string()
        else:
            return self.to_expression_leaf_string()

    def to_expression_combinator_string(self):
        funcname = f' {self.combinator} '
        return funcname.join(child.to_expression_string() for child in self.children)

    def to_expression_leaf_string(self):
        """
        Query criteria expression useful to find all matching OFPFile objects
        matching this condition.
        """
        op = self.__valid_operators__[self.operator]

        values = [ofp_condition_value.value for ofp_condition_value in self.values]

        if self.operator != 'contains':
            values = values[0]

        attr = getattr(OFPFile, self.ofp_key)

        return op(attr, values)

    def is_match_combinator(self, ofp_file):
        func, _ = self.__combinators__[self.combinator]
        return func(child.is_match(ofp_file) for child in self.children)

    def is_match_leaf(self, ofp_file):
        op = self.__valid_operators__[self.operator]

        ofp_file_column = getattr(ofp_file, self.ofp_key)

        values = [ofp_value.value for ofp_value in self.values]

        ofp_file_key_value = getattr(ofp_file, self.ofp_key)

        if self.operator == 'contains':
            # same as `b in a`
            return ofp_file_key_value in values
        else:
            return op(ofp_file_key_value, values[0])

    def is_match(self, ofp_file):
        """
        OFPCondition matches data scraped from OFP stored in OFPFile object.
        """
        if self.combinator:
            return self.is_match_combinator(ofp_file)
        else:
            return self.is_match_leaf(ofp_file)

    @classmethod
    def select_factory(cls):
        # original motivation is a class-specific pagination query for
        # QueryFormManager because it needs a query to apply criteria to.
        query = db.select(cls).order_by(cls.name)
        return query

    @classmethod
    def query_factory(cls):
        # for QuerySelectField where the terrible name actually means return
        # the results; not the query itself.
        return db.session.scalars(cls.select_factory()).all()

    @classmethod
    def get_or_create(cls, **kwargs):
        query = (
            db.session.scalars(db.select(cls))
            .filter_by(**kwargs)
        )
        instance = db.session.scalars(query).one_or_none()
        if instance is None:
            instance = cls(**kwargs)
            db.session.add(instance)
        return instance

    @property
    def condition_as_string(self):
        """
        Returns a human-readable string of the condition:
        e.g. "weight >= 1000" or "aircraft in [A320, B737]"
        """
        if self.combinator:
            return f'\n{self.combinator}\n'.join(child.condition_as_string for child in self.children)
        else:
            # Symbol for operator
            op_sym = self.__symbols__.get(self.operator, self.operator)

            # Get string representations of values
            value_strings = [str(v.value) for v in self.values]

            if self.operator == "contains":
                # For multi-value "contains"
                #val_str = "[" + ", ".join(value_strings) + "]"
                val_str  =  english_list(value_strings, ' or ')
            else:
                # Single-value operators
                if value_strings:
                    val_str = value_strings[0]
                else:
                    val_str = ""

            return f"{self.ofp_key} {op_sym} {val_str}"

    @property
    def send_tos_as_html(self):
        html = ['<ul class="value-list">']
        for send_to in sorted(self.send_to_templates, key=attgetter('address')):
            html.append(f'<li>{ send_to.email.address.as_html }</li>')
        html.append('</ul>')
        return Markup(''.join(html))

    @property
    def condition_as_html(self):
        if self.combinator:
            return self.condition_as_html_combinator()
        else:
            return self.condition_as_html_leaf()

    def condition_as_html_combinator(self):
        html = ['<ul class="expression combinator">']

        for i, child in enumerate(self.children):
            html.append(child.condition_as_html)
            if i < len(self.children) - 1:
                html.append(f'<span class="operator">{self.combinator}</span>')

        html.append('</ul>')

        return Markup(''.join(html))

    def condition_as_html_leaf(self):
        html = ['<span class="expression">']

        # OFPFile key to apply match
        html.append(f'<span class="key">{self.ofp_key}</span>')

        # Symbol for operator
        op_sym = self.__symbols__.get(self.operator, self.operator)
        html.append(f'<span class="operator">{op_sym}</span>')

        if self.values:
            if len(self.values) > 1:
                html.append('<ul class="value-list">')
                for ofp_conditon_value in sorted(self.values, key=attrgetter('value')):
                    html.append(f'<li class="data">{ ofp_conditon_value.value }</li>')
                html.append('</ul>')
            else:
                html.append(f'<span class="data">{ self.values[0].value }</span>')

        return Markup(''.join(html))


class OFPConditionValue(db.Model):

    __tablename__ = 'ofp_condition_value'

    id = sa.Column(sa.Uuid, primary_key=True, default=uuid.uuid4)

    value = sa.Column(sa.String, nullable=False)

    ofp_condition_id = sa.Column(sa.ForeignKey('ofp_condition.id'))

    ofp_conditions = sa.orm.relationship(
        'OFPCondition',
        back_populates = 'values'
    )

    position = sa.Column(sa.Integer, default=0)

    def to_expression(self):
        return self.value

    def typed_value(self, type_):
        return type_(self.value)

    def __repr__(self):
        return self.value
