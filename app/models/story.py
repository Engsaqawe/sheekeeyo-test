from app.extensions import db
from datetime import datetime, timedelta
from sqlalchemy import event, text
from markupsafe import Markup

class Story(db.Model):
    __tablename__ = 'stories'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, index=True)
    title_som = db.Column(db.String(200), nullable=False)
    title_eng = db.Column(db.String(200), nullable=False)
    excerpt_som = db.Column(db.Text)
    excerpt_eng = db.Column(db.Text)
    content_som = db.Column(db.Text, nullable=False)
    content_eng = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(300))  # filename or URL
    status = db.Column(db.String(20), default='draft')  # draft / published
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    published_at = db.Column(db.DateTime, nullable=True)
    views = db.Column(db.Integer, default=0)
    downloads = db.Column(db.Integer, default=0)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    submitter_name = db.Column(db.String(100), nullable=True)
    submitter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    submitter_email = db.Column(db.String(120), nullable=True)
    submitter_title = db.Column(db.String(160), nullable=True)
    submitter_image = db.Column(db.String(100), nullable=True)
    submitted_at = db.Column(db.DateTime, nullable=True)
    approved_notified_at = db.Column(db.DateTime, nullable=True)

    @property
    def image_url(self):
        from app.category_images import category_image_url, optimized_image_url
        if self.image:
            if self.image.startswith(('http://', 'https://')):
                return self.image
            return optimized_image_url('uploads/' + self.image)
        return category_image_url(self.category)

    @property
    def posted_date(self):
        date = self.published_at or self.approved_notified_at or self.created_at
        return (date + timedelta(hours=3)).strftime('%m/%d/%Y') if date else ''

    def __repr__(self):
        return f'<Story {self.title_eng}>'

    def opening(self, language='som'):
        content = self.content_eng if language == 'eng' else self.content_som
        text_content = ' '.join(str(Markup(content or self.content_som or '').striptags()).split())
        return text_content[:180].rstrip() + ('...' if len(text_content) > 180 else '')


@event.listens_for(Story, 'before_insert')
@event.listens_for(Story, 'before_update')
def assign_story_slug(mapper, connection, story):
    if story.slug:
        if not (story.id and story.slug.startswith('qiso-') and story.category_id and story.status == 'published'):
            return
        previous = connection.execute(text('SELECT status, published_at FROM stories WHERE id=:id'),
                                      {'id': story.id}).first()
        if not previous or previous.status != 'draft' or previous.published_at is not None:
            return
    from app.story_links import make_story_slug
    category = story.category.name_som if story.category else None
    if not category and story.category_id:
        category = connection.execute(text('SELECT name_som FROM categories WHERE id=:id'),
                                      {'id': story.category_id}).scalar()
    story.slug = make_story_slug(category)
