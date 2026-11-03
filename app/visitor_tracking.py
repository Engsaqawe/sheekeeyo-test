from datetime import datetime, timedelta, timezone
from uuid import uuid4

from flask import request
from flask_login import current_user
from itsdangerous import BadSignature, URLSafeSerializer
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.extensions import db
from app.models.visitor import Visitor


COOKIE_NAME = 'sheekeeye_visitor'
SOMALIA_TIME = timezone(timedelta(hours=3))


def visitor_today():
    return datetime.now(SOMALIA_TIME).date()


def register_visitor_tracking(app):
    serializer = URLSafeSerializer(app.config['SECRET_KEY'], salt='visitor-tracking')

    @app.after_request
    def record_visitor(response):
        if (request.method != 'GET' or request.blueprint != 'public'
                or response.status_code != 200 or response.mimetype != 'text/html'
                or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
                or (current_user.is_authenticated and current_user.is_admin)):
            return response

        agent = request.user_agent.string.lower()
        if any(marker in agent for marker in ('bot', 'crawler', 'spider')):
            return response

        visitor_id = None
        token = request.cookies.get(COOKIE_NAME)
        if token:
            try:
                candidate = serializer.loads(token)
                if (isinstance(candidate, str) and len(candidate) == 32
                        and all(char in '0123456789abcdef' for char in candidate)):
                    visitor_id = candidate
            except BadSignature:
                pass
        visitor_id = visitor_id or uuid4().hex
        today = visitor_today()
        try:
            visitor = db.session.get(Visitor, visitor_id)
            if visitor is None:
                db.session.add(Visitor(id=visitor_id, last_visit_on=today))
                try:
                    db.session.commit()
                except IntegrityError:
                    # Another page request may have registered this browser first.
                    db.session.rollback()
                    Visitor.query.filter_by(id=visitor_id).filter(
                        Visitor.last_visit_on < today).update({'last_visit_on': today})
                    db.session.commit()
            elif visitor.last_visit_on < today:
                visitor.last_visit_on = today
                db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception('Unable to record visitor')
            return response

        response.set_cookie(COOKIE_NAME, serializer.dumps(visitor_id),
                            max_age=365 * 24 * 60 * 60, httponly=True,
                            secure=request.is_secure, samesite='Lax')
        return response
