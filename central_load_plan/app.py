from flask import Flask
from flask import flash
from flask import redirect
from flask import render_template
from flask import url_for

from . import converter
from . import custom_globals
from . import custom_template_filter
from . import extension
from . import views
from .form import widget
from .middleware import PrefixMiddleware

CONFIG_PREFIX = 'CENTRAL_LOAD_PLAN'

def create_app():
    """
    Demo web apps for central_load_plan.
    """
    app = Flask(__name__)
    app.config.from_envvar(f'{CONFIG_PREFIX}_CONFIG')

    converter.init_app(app)
    extension.init_app(app)
    views.init_app(app)
    widget.init_app(app)

    custom_template_filter.init_app(app)
    custom_globals.init_app(app)

    @app.route('/')
    def index():
        """
        Redirect to admin root for app root.
        """
        return redirect(url_for('admin.root'))

    if app.debug:
        @app.route('/flash')
        def flash_messages():
            """
            Show all flash categories as messages.
            """
            flash('Success message', 'success')
            flash('Error message', 'error')
            flash('Warning message', 'warning')
            flash('Info message', 'info')
            return redirect(url_for('admin.root'))


    @app.cli.command('create-db')
    def create_db():
        """
        Create database schema from SQLAlchemy ORM.
        """
        extension.db.create_all()

    if 'PREFIX_URL' in app.config:
        # Prefix all urls for configuration
        prefix_url = app.config['PREFIX_URL']
        app.wsgi_app = PrefixMiddleware(app.wsgi_app, prefix=prefix_url)

    return app
