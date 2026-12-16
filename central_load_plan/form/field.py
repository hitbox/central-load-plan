from wtforms import SelectField

class CoerceSelectField(SelectField):
    """
    SelectField supporting a mapping of submitted values to Python values;
    primarily to support a "(None)" selection item.
    """

    def __init__(self, *args, **kwargs):
        coerce_map = kwargs.pop('coerce_map', None)
        super().__init__(*args, **kwargs)
        if coerce_map is None:
            coerce_map = {}
        self.coerce_map = coerce_map

    def process_formdata(self, valuelist):
        if valuelist:
            valuelist = [self.coerce_map.get(value, value) for value in valuelist]
        super().process_formdata(valuelist)
