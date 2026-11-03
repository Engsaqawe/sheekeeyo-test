from datetime import datetime

from app.extensions import db


class ContactMessage(db.Model):
    __tablename__ = 'contact_messages'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime)
    reply_content = db.Column(db.Text)
    replied_at = db.Column(db.DateTime)
    user = db.relationship('User', backref=db.backref('contact_messages', lazy=True))
