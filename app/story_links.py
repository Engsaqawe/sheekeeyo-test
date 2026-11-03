import re
import secrets
import unicodedata

from sqlalchemy import inspect, text

from app.extensions import db


def make_story_slug(category_name=None):
    name = unicodedata.normalize('NFKD', category_name or 'qiso').encode('ascii', 'ignore').decode('ascii')
    prefix = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:60].rstrip('-') or 'qiso'
    return f'{prefix}-{secrets.token_hex(5)}'


def ensure_story_links():
    inspector = inspect(db.engine)
    if not inspector.has_table('stories'):
        return
    with db.engine.begin() as connection:
        stories = connection.execute(text(
            "SELECT s.id, c.name_som FROM stories s LEFT JOIN categories c ON c.id=s.category_id "
            "WHERE s.slug IS NULL OR s.slug=''"
        )).all()
        for story_id, category_name in stories:
            connection.execute(text('UPDATE stories SET slug=:slug WHERE id=:id'),
                               {'slug': make_story_slug(category_name), 'id': story_id})
    indexes = inspector.get_indexes('stories') + inspector.get_unique_constraints('stories')
    if not any(index.get('unique', True) and index['column_names'] == ['slug'] for index in indexes):
        with db.engine.begin() as connection:
            connection.execute(text('CREATE UNIQUE INDEX ix_stories_slug ON stories (slug)'))
