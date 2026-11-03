from app.extensions import db
from datetime import datetime

class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    story_id = db.Column(db.Integer, db.ForeignKey('stories.id'), nullable=False)

    user = db.relationship('User', backref=db.backref('comments', lazy=True))
    story = db.relationship('Story', backref=db.backref('comments', lazy=True, cascade='all, delete-orphan'))

class Interaction(db.Model):
    """Handles Likes and Dislikes"""
    __tablename__ = 'interactions'

    id = db.Column(db.Integer, primary_key=True)
    is_dislike = db.Column(db.Boolean, default=False)
    reason = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    story_id = db.Column(db.Integer, db.ForeignKey('stories.id'), nullable=False)

    user = db.relationship('User', backref=db.backref('interactions', lazy=True))
    story = db.relationship('Story', backref=db.backref('interactions', lazy=True, cascade='all, delete-orphan'))
    
    # Ensure a user can only have one interaction (like OR dislike) per story
    __table_args__ = (db.UniqueConstraint('user_id', 'story_id', name='_user_story_interaction_uc'),)
