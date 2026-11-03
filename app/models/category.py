from app.extensions import db
import re
import unicodedata
from flask import current_app, g


def public_categories():
    # Share this request's list between routing, page content, and the footer.
    if '_public_categories' not in g:
        g._public_categories = Category.query.all()
    return g._public_categories

class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name_som = db.Column(db.String(50), unique=True, nullable=False)
    name_eng = db.Column(db.String(50), unique=True, nullable=False)
    stories = db.relationship('Story', backref='category', lazy=True)

    @property
    def slug(self):
        name = unicodedata.normalize('NFKD', self.name_som or '').encode('ascii', 'ignore').decode('ascii')
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'qayb'
        reserved = {rule.rule.strip('/').split('/')[0] for rule in current_app.url_map.iter_rules()
                    if not rule.rule.startswith('/<')}
        return 'category-' + slug if slug in reserved else slug

    def __repr__(self):
        return f'<Category {self.name}>'
