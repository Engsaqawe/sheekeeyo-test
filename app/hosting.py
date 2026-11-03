import os

import click
from sqlalchemy import inspect, text

from .extensions import db


def register_hosting_commands(app):
    @app.cli.command('init-database')
    def init_database():
        """Create missing tables and update the schema without deleting records."""
        from .models.reader_challenge import ReaderChallenge
        db.create_all()
        app.extensions['ensure_site_schema']()
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        click.echo('Database initialized. Existing records were preserved.')

    @app.cli.command('create-admin')
    @click.option('--username', prompt=True)
    @click.option('--email', prompt=True)
    @click.option('--name', prompt=True)
    @click.option('--password', prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(username, email, name, password):
        from .audit import record_admin_action
        from .models.user import User
        username, email, name = username.strip(), email.strip().lower(), name.strip()
        if not username or len(username) > 80 or not name or len(name) > 100:
            raise click.ClickException('Enter a username up to 80 characters and name up to 100 characters.')
        if '@' not in email or len(email) > 120 or len(password) < 12:
            raise click.ClickException('Enter a valid email and password of at least 12 characters.')
        if User.query.filter(db.or_(User.username == username, User.email == email)).first():
            raise click.ClickException('This username or email already exists. No account was changed.')
        user = User(username=username, email=email, full_name=name, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        record_admin_action('admin.created', 'admin', user.id, 'Created an admin account', actor=user)
        db.session.commit()
        click.echo('Admin account created.')

    @app.cli.command('hosting-check')
    def hosting_check():
        if app.config.get('APP_ENV') != 'production':
            raise click.ClickException('Set APP_ENV=production before running this check.')
        try:
            db.session.execute(text('SELECT 1'))
            tables = set(inspect(db.engine).get_table_names())
        except Exception:
            raise click.ClickException('Database connection failed. Check the private MySQL settings.') from None
        required = {'users', 'categories', 'stories', 'comments', 'interactions', 'visitors',
                    'reader_challenges', 'contact_messages', 'audit_logs'}
        if required - tables:
            raise click.ClickException('Missing database tables. Run init-database first.')
        if not os.path.isdir(app.config['UPLOAD_FOLDER']) or not os.access(app.config['UPLOAD_FOLDER'], os.W_OK):
            raise click.ClickException('The uploads folder must exist and be writable.')
        for key in ('SMTP_HOST', 'SMTP_USERNAME', 'SMTP_PASSWORD', 'SMTP_FROM_EMAIL'):
            value = app.config.get(key)
            if not value or str(value).startswith('REPLACE_'):
                raise click.ClickException('Configure the private email settings before hosting.')
        click.echo('Production configuration and database checks passed. Test actual email delivery separately.')
