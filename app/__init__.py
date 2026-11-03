from flask import Flask
from flask_migrate import Migrate
from flask_login import LoginManager
from .config import Config
from .extensions import db, migrate, login_manager, csrf
import os
from datetime import datetime
from flask import render_template
from sqlalchemy import inspect, text

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if app.config.get('APP_ENV') == 'production':
        from urllib.parse import urlparse
        from sqlalchemy.engine import make_url
        secret = app.config['SECRET_KEY']
        if not secret or len(secret) < 32 or secret == 'dev-secret-key' or secret.startswith('REPLACE_'):
            raise RuntimeError('Set a unique SECRET_KEY of at least 32 characters before production startup.')
        if make_url(app.config['SQLALCHEMY_DATABASE_URI']).get_backend_name() != 'mysql':
            raise RuntimeError('Production requires a configured MySQL DATABASE_URL.')
        site = urlparse(app.config['SITE_URL'])
        if site.scheme != 'https' or not site.hostname or site.hostname in ('localhost', '127.0.0.1'):
            raise RuntimeError('Set SITE_URL to the public HTTPS domain before production startup.')
        app.config.update(DEBUG=False, SESSION_COOKIE_SECURE=True, REMEMBER_COOKIE_SECURE=True)

    @app.context_processor
    def reader_copy():
        from .reader_messages import MESSAGES
        return {'reader_messages': MESSAGES}

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = 'public.login'
    login_manager.login_message = None

    @app.context_processor
    def footer_context():
        from .models.category import public_categories
        from .category_images import optimized_image_url
        return {'current_year': datetime.now().year, 'footer_categories': public_categories(),
                'developer_image_url': optimized_image_url('uploads/me.png'),
                'category_icons': {'Jacayl': 'fa-heart', 'Waxbarasho': 'fa-graduation-cap',
                                   'Halyeeyo': 'fa-crown', 'Qosol': 'fa-laugh-squint',
                                   'Mushkilad': 'fa-question-circle', 'Qisooyin': 'fa-scroll',
                                   'Maahmaahyo': 'fa-comments', 'Diini': 'fa-mosque',
                                   'Xikmad': 'fa-lightbulb'}}

    def ensure_submission_columns():
        inspector = inspect(db.engine)
        if not inspector.has_table('stories'):
            return

        existing_columns = {column['name'] for column in inspector.get_columns('stories')}
        dialect = db.engine.dialect.name
        date_type = 'DATETIME' if dialect == 'mysql' else 'DATETIME'
        column_sql = {
            'slug': 'VARCHAR(120)',
            'submitter_name': 'VARCHAR(100)',
            'submitter_email': 'VARCHAR(120)',
            'submitter_title': 'VARCHAR(160)',
            'submitter_image': 'VARCHAR(100)',
            'submitted_at': date_type,
            'approved_notified_at': date_type,
            'published_at': date_type,
        }
        missing = [name for name in column_sql if name not in existing_columns]
        if not missing:
            return

        with db.engine.begin() as connection:
            for column in missing:
                connection.execute(text(f'ALTER TABLE stories ADD COLUMN {column} {column_sql[column]}'))

    schema_checked = {'done': False}

    @app.before_request
    def run_lightweight_schema_updates():
        if schema_checked['done']:
            return
        from .models.visitor import Visitor
        Visitor.__table__.create(bind=db.engine, checkfirst=True)
        from .models.audit_log import AuditLog
        AuditLog.__table__.create(bind=db.engine, checkfirst=True)
        from .models.reader_challenge import ReaderChallenge
        ReaderChallenge.__table__.create(bind=db.engine, checkfirst=True)
        from .models.contact_message import ContactMessage
        ContactMessage.__table__.create(bind=db.engine, checkfirst=True)
        message_columns = {column['name'] for column in inspect(db.engine).get_columns('contact_messages')}
        with db.engine.begin() as connection:
            for column, sql_type in {'read_at': 'DATETIME', 'reply_content': 'TEXT', 'replied_at': 'DATETIME'}.items():
                if column not in message_columns:
                    connection.execute(text(f'ALTER TABLE contact_messages ADD COLUMN {column} {sql_type}'))
        inspector = inspect(db.engine)
        if inspector.has_table('interactions') and 'reason' not in {
                column['name'] for column in inspector.get_columns('interactions')}:
            with db.engine.begin() as connection:
                connection.execute(text('ALTER TABLE interactions ADD COLUMN reason VARCHAR(1000)'))
        ensure_submission_columns()
        from .story_links import ensure_story_links
        ensure_story_links()
        from .reader_schema import ensure_reader_schema
        ensure_reader_schema()
        schema_checked['done'] = True

    app.extensions['ensure_site_schema'] = run_lightweight_schema_updates

    @login_manager.user_loader
    def load_user(user_id):
        from .models.user import User
        return User.query.get(int(user_id))

    # Register blueprints
    from .public.routes import public_bp
    from .public.interaction_routes import interaction_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(interaction_bp)
    from .public.reader_auth import reader_auth_bp
    app.register_blueprint(reader_auth_bp)

    # Admin blueprint with hidden URL prefix
    from .admin.routes import admin_bp
    admin_url_prefix = os.environ.get('ADMIN_URL', '/control-panel-8392')
    app.register_blueprint(admin_bp, url_prefix=admin_url_prefix)

    from .visitor_tracking import register_visitor_tracking
    register_visitor_tracking(app)

    from .hosting import register_hosting_commands
    register_hosting_commands(app)

    from .seo import register_seo
    register_seo(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import request, jsonify, redirect, url_for
        if request.blueprint == 'interaction' or (request.blueprint == 'admin' and request.headers.get('X-Requested-With') == 'XMLHttpRequest'):
            return jsonify(success=False, login_required=True), 401
        endpoint = 'admin.login' if request.blueprint == 'admin' else 'public.login'
        return redirect(url_for(endpoint))

    # Error Handlers
    from flask_wtf.csrf import CSRFError

    @app.errorhandler(CSRFError)
    def expired_form(e):
        from flask import jsonify
        from .reader_messages import reader_message
        return jsonify(success=False, message=reader_message('D03')), 400

    @app.errorhandler(413)
    def upload_too_large(e):
        from flask import jsonify
        return jsonify(success=False, message="Faylka aad soo dirtay aad ayuu u weyn yahay. Dooro sawir ka yar 16 MB."), 413

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template('500.html'), 500

    return app
