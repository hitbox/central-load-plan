from .primary_key import get_pk_dict

def init_app(app):
    """
    Add template filters to flask app.
    """
    app.jinja_env.globals['get_pk_dict'] = get_pk_dict
