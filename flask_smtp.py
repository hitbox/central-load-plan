import smtplib

from flask import current_app

from contextlib import ExitStack
from contextlib import nullcontext
from contextlib import redirect_stderr
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

class SMTP:

    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        # Default config
        app.config.setdefault('SMTP_SERVER', 'localhost')
        app.config.setdefault('SMTP_PORT', 25)
        app.config.setdefault('SMTP_USE_TLS', False)
        app.config.setdefault('SMTP_USE_SSL', False)
        app.config.setdefault('SMTP_USERNAME', None)
        app.config.setdefault('SMTP_PASSWORD', None)
        app.config.setdefault('SMTP_DEFAULT_SENDER', None)

        self.app = app

        # Attach the extension to the app
        app.extensions = getattr(app, 'extensions', {})
        app.extensions['smtp'] = self

    def get_server_class(self):
        if self.app.config['SMTP_USE_SSL']:
            return smtplib.SMTP_SSL
        else:
            return smtplib.SMTP

    def get_server_instance(self):
        server_class = self.get_server_class()
        server = server_class(
            self.app.config['SMTP_SERVER'],
            self.app.config['SMTP_PORT'],
            timeout = 10,
        )
        debug_level = int(self.app.config.get('SMTP_DEBUG_LEVEL', '0'))
        if debug_level:
            # Set SMTP debugging, smtp_context manager redirects to a file.
            server.set_debuglevel(debug_level)

        if self.app.config['SMTP_USE_TLS'] and not self.app.config['SMTP_USE_SSL']:
            server.starttls()
        username = self.app.config['SMTP_USERNAME']
        password = self.app.config['SMTP_PASSWORD']
        if username and password:
            server.login(username, password)
        return server

    def smtp_context(self):
        """
        Return context manager to redirect stderr to a file, if configured.
        """
        if self.app is None:
            raise RuntimeError("Extension not initialized with Flask app")

        debug_level = int(self.app.config.get('SMTP_DEBUG_LEVEL', '0'))
        debug_file = self.app.config.get('SMTP_DEBUG_LOG')

        stack = ExitStack()

        if debug_level:
            if not debug_file:
                raise ValueError(
                    'setting {SMTP_DEBUG_LEVEL=} requires SMTP_DEBUG_LOG set'
                    ' as path to logging file.')

            log = stack.enter_context(open(debug_file, 'a'))
            stack.enter_context(redirect_stderr(log))

        return stack

    def test_smtp_connection(self):
        server = None
        try:
            with self.smtp_context():
                server = self.get_server_instance()
        except Exception as e:
            raise RuntimeError(f"SMTP connection test failed: {e}")
        finally:
            if server is not None:
                server.quit()

    def _send_and_quit(self, server, msg):
        try:
            server.send_message(msg)
        finally:
            server.quit()

    def send_email(self, msg):
        with self.smtp_context():
            # Connect, send and quit SMTP server.
            server = self.get_server_instance()
            self._send_and_quit(server, msg)

        recipients = [str(addr) for addr in msg['To'].addresses]
        from_addr = str(msg['From'].addresses[0])
        current_app.logger.info('Sent email %s to %s, from %s', msg['Subject'], recipients, from_addr)
