from datetime import datetime

from app.extensions import db


class Visitor(db.Model):
    __tablename__ = 'visitors'

    id = db.Column(db.String(32), primary_key=True)
    first_seen_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_visit_on = db.Column(db.Date, nullable=False, index=True)
