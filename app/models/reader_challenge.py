from datetime import datetime

from app.extensions import db


class ReaderChallenge(db.Model):
    __tablename__ = 'reader_challenges'

    id = db.Column(db.String(32), primary_key=True)
    email = db.Column(db.String(120), nullable=False, index=True)
    full_name = db.Column(db.String(100))
    code_hash = db.Column(db.String(256), nullable=False)
    ip_hash = db.Column(db.String(64), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    used = db.Column(db.Boolean, nullable=False, default=False)
