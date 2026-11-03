from flask_login import current_user

from app.extensions import db
from app.models.audit_log import AuditLog


def record_admin_action(action, target_type, target_id=None, summary='', actor=None):
    actor = actor if actor is not None else current_user
    authenticated = bool(actor.is_authenticated)
    entry = AuditLog(actor_id=actor.id if authenticated else None,
                     actor_name=(actor.username or actor.full_name)[:100] if authenticated else 'Anonymous',
                     action=action, target_type=target_type,
                     target_id=str(target_id) if target_id is not None else None,
                     summary=summary[:255])
    db.session.add(entry)
    return entry
