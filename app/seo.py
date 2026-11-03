"""Search metadata and published-only sitemaps."""
from datetime import timezone
from math import ceil
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

from flask import Blueprint, Response, abort, current_app, request, url_for
from markupsafe import Markup

from app.models.category import public_categories
from app.models.story import Story

seo_bp = Blueprint('seo', __name__)
SITEMAP_SIZE = 1000
SITEMAP_NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
ET.register_namespace('', SITEMAP_NS)
PUBLIC_PAGES = ('public.home', 'public.about', 'public.privacy_policy', 'public.terms')
PRIVATE_PAGES = ('public.search', 'public.login', 'public.register',
                 'public.logout', 'public.submit_story', 'public.collection_stories')

STORY_PHRASES = {
    'love': 'Sheeko Jacayl', 'jacayl': 'Sheeko Jacayl',
    'education': 'Sheeko Waxbarasho', 'waxbarasho': 'Sheeko Waxbarasho',
    'dilema': 'Sheeko Xikmad Leh', 'xikmad': 'Sheeko Xikmad Leh',
    'funny': 'Sheeko Qosol Leh', 'qosol': 'Sheeko Qosol Leh',
    'diini': 'Sheeko Diini ah', 'religious': 'Sheeko Diini ah',
    'legendary': 'Sheeko Caan ah', 'legend': 'Sheeko Caan ah',
    'technology': 'Sheeko Teknoolojiyad', 'teknoolojiyad': 'Sheeko Teknoolojiyad',
    'tech': 'Sheeko Teknoolojiyad',
    'maahmaahyo': 'Maahmaahyo Soomaali', 'proverbs': 'Maahmaahyo Soomaali',
    'qiso': 'Qiso Soomaali ah', 'qisooyin': 'Qisooyin Soomaali ah',
}
CATEGORY_PHRASES = {
    'love': 'Sheeko Jacayl - Qisooyin Jacayl Soomaali ah',
    'jacayl': 'Sheeko Jacayl - Qisooyin Jacayl Soomaali ah',
    'xikmad': 'Xikmad - Sheekooyin Xikmad Leh',
    'dilema': 'Xikmad - Sheekooyin Xikmad Leh',
    'diini': 'Sheekooyin Diini ah - Qisooyin Soomaali ah',
    'funny': 'Sheekooyin Qosol Leh - Qisooyin Soomaali ah',
    'qosol': 'Sheekooyin Qosol Leh - Qisooyin Soomaali ah',
    'qiso': 'Qisooyin Soomaali ah - Sheekooyin Xiiso Leh',
    'qisooyin': 'Qisooyin Soomaali ah - Sheekooyin Xiiso Leh',
    'maahmaahyo': 'Maahmaahyo Soomaali - Xikmad iyo Oraahyo',
    'proverbs': 'Maahmaahyo Soomaali - Xikmad iyo Oraahyo',
    'education': 'Sheekooyin Waxbarasho', 'waxbarasho': 'Sheekooyin Waxbarasho',
    'technology': 'Sheekooyin Teknoolojiyad', 'teknoolojiyad': 'Sheekooyin Teknoolojiyad',
    'tech': 'Sheekooyin Teknoolojiyad',
}


def absolute_url(path):
    return urljoin(current_app.config['SITE_URL'].rstrip('/') + '/', path)


def short_text(value, limit):
    value = ' '.join(str(Markup(value or '').striptags()).split())
    if len(value) <= limit:
        return value
    return value[:limit - 3].rsplit(' ', 1)[0].rstrip() + '...'


def page_metadata(story=None, category=None):
    home = absolute_url(url_for('public.home'))
    canonical = absolute_url(request.path)
    title = 'Sheekooyin Soomaali ah | Sheekeeye.com'
    description = ('Sheekeeye.com waa hoyga sheekooyinka Soomaaliyeed. '
                   'Akhriso sheekooyin jacayl, sheekooyin xikmad leh, qisooyin diini ah, '
                   'sheekooyin qosol leh, maahmaahyo iyo qisooyin xiiso leh.')
    indexable = request.endpoint in PUBLIC_PAGES
    graph, image, kind = [], '', 'website'
    website = {'@type': 'WebSite', '@id': home + '#website', 'url': home,
               'name': 'Sheekeeye.com', 'alternateName': 'Sheekeeye', 'inLanguage': 'so',
               'description': description, 'creator': {'@id': home + '#developer'}}
    developer = {'@type': 'Person', '@id': home + '#developer', 'name': 'Nuur Cali Saqawe',
                 'alternateName': ['Eng Saqawe', 'engsaqawe'], 'url': 'https://engsaqawe.com/',
                 'sameAs': ['https://github.com/Engsaqawe', 'https://www.youtube.com/@Engsaqawe',
                            'https://www.linkedin.com/in/engsaqawe']}
    if request.endpoint == 'public.story_detail' and story is not None and story.status == 'published':
        canonical = absolute_url(url_for('public.story_detail', slug=story.slug))
        category_name = (story.category.name_som or '').strip() if story.category else ''
        phrase = STORY_PHRASES.get(category_name.casefold(),
                                   f'Sheekooyin {category_name}' if category_name else 'Sheeko Soomaali ah')
        opening = short_text(story.content_som or story.content_eng, 70)
        headline = f'{phrase} - {opening}' if opening else phrase
        # Shorten the context without cutting off the site name.
        title = short_text(headline, 60) + ' | Sheekeeye.com'
        description = short_text(f'Akhriso {phrase.lower()} Sheekeeye.com. {opening}', 160)
        image = absolute_url(story.image_url) if story.image_url else ''
        kind, indexable = 'article', True
        article = {'@type': 'Article', '@id': canonical + '#story', 'url': canonical,
                   'mainEntityOfPage': {'@type': 'WebPage', '@id': canonical},
                   'headline': short_text(headline, 110),
                   'description': description, 'inLanguage': 'so',
                   'isPartOf': {'@id': home + '#website'},
                   'publisher': {'@type': 'Organization', 'name': 'Sheekeeye.com', 'url': home}}
        if story.submitter_name:
            article['author'] = {'@type': 'Person', 'name': story.submitter_name}
        published = story.published_at or story.approved_notified_at or story.created_at
        if published:
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
            article['datePublished'] = published.isoformat()
        updated = getattr(story, 'updated_at', None)
        if updated:
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            article['dateModified'] = updated.isoformat()
        if image:
            article['image'] = image
        if story.category:
            article['articleSection'] = story.category.name_som
        breadcrumbs = [{'@type': 'ListItem', 'position': 1, 'name': 'Sheekeeye.com', 'item': home}]
        if story.category:
            breadcrumbs.append({'@type': 'ListItem', 'position': 2, 'name': category_name,
                                'item': absolute_url(url_for('public.category_page', slug=story.category.slug))})
        breadcrumbs.append({'@type': 'ListItem', 'position': len(breadcrumbs) + 1,
                            'name': short_text(headline, 110), 'item': canonical})
        graph = [article, {'@type': 'BreadcrumbList', '@id': canonical + '#breadcrumb',
                           'itemListElement': breadcrumbs}, website, developer]
    elif category is not None:
        canonical = absolute_url(url_for('public.category_page', slug=category.slug))
        category_name = (category.name_som or category.name_eng or 'Soomaali ah').strip()
        title = CATEGORY_PHRASES.get(category_name.casefold(), f'Sheekooyin {category_name}') + ' | Sheekeeye.com'
        description = short_text(
            f'Ka akhriso Sheekeeye.com {category_name.lower()} iyo sheekooyin Soomaali ah '
            f'oo xiiso leh. Soo hel qisooyin cusub oo ku saabsan {category_name.lower()}.', 160)
        indexable = True
    elif request.endpoint == 'public.about':
        title = 'Sheekeeye.com iyo Nuur Cali Saqawe (Eng Saqawe)'
        description = ('Baro Sheekeeye.com, madasha sheekooyinka Soomaaliga, '
                       'iyo horumariyeheeda Nuur Cali Saqawe, oo loo yaqaan Eng Saqawe.')
        graph = [website, developer]
    elif request.endpoint == 'public.privacy_policy':
        title = 'Siyaasadda asturnaanta | Sheekeeye.com'
        description = 'Sida Sheekeeye.com u isticmaasho una ilaaliso xogta akhristayaasha.'
    elif request.endpoint == 'public.terms':
        title = 'Shuruudaha isticmaalka | Sheekeeye.com'
        description = 'Akhri shuruudaha isticmaalka iyo wadaagista sheekooyinka ee Sheekeeye.com.'
    elif request.endpoint == 'public.home':
        canonical = home
        title = 'Sheekeeye.com - Hoyga Sheekooyinka Soomaaliyeed'
        graph = [website, developer]
    return {'title': title, 'description': description, 'canonical': canonical,
            'robots': 'index, follow, max-image-preview:large' if indexable else 'noindex, follow',
            'type': kind, 'image': image, 'schema': {'@context': 'https://schema.org', '@graph': graph}}


def xml_response(root):
    response = Response(ET.tostring(root, encoding='utf-8', xml_declaration=True),
                        mimetype='application/xml')
    response.headers['Cache-Control'] = 'public, max-age=300'
    return response


def add_location(root, tag, location):
    entry = ET.SubElement(root, f'{{{SITEMAP_NS}}}{tag}')
    ET.SubElement(entry, f'{{{SITEMAP_NS}}}loc').text = location


@seo_bp.route('/robots.txt')
def robots():
    # Leave pages crawlable so Google can see account/search noindex directives.
    return Response('User-agent: *\nAllow: /\n\nSitemap: ' +
                    absolute_url(url_for('seo.sitemap')) + '\n', mimetype='text/plain')


@seo_bp.route('/sitemap.xml')
def sitemap():
    root = ET.Element(f'{{{SITEMAP_NS}}}sitemapindex')
    add_location(root, 'sitemap', absolute_url(url_for('seo.pages_sitemap')))
    count = Story.query.filter_by(status='published').count()
    for page in range(1, ceil(count / SITEMAP_SIZE) + 1):
        add_location(root, 'sitemap', absolute_url(url_for('seo.stories_sitemap', page=page)))
    return xml_response(root)


@seo_bp.route('/sitemaps/pages.xml')
def pages_sitemap():
    root = ET.Element(f'{{{SITEMAP_NS}}}urlset')
    for endpoint in PUBLIC_PAGES:
        add_location(root, 'url', absolute_url(url_for(endpoint)))
    for category in public_categories():
        add_location(root, 'url', absolute_url(url_for('public.category_page', slug=category.slug)))
    return xml_response(root)


@seo_bp.route('/sitemaps/stories-<int:page>.xml')
def stories_sitemap(page):
    if page < 1:
        abort(404)
    stories = (Story.query.with_entities(Story.slug).filter_by(status='published')
               .order_by(Story.id).offset((page - 1) * SITEMAP_SIZE).limit(SITEMAP_SIZE).all())
    if not stories:
        abort(404)
    root = ET.Element(f'{{{SITEMAP_NS}}}urlset')
    for story in stories:
        if story.slug:
            add_location(root, 'url', absolute_url(url_for('public.story_detail', slug=story.slug)))
    return xml_response(root)


def register_seo(app):
    app.register_blueprint(seo_bp)
    app.jinja_env.globals['page_metadata'] = page_metadata

    @app.after_request
    def indexing_headers(response):
        if (response.status_code >= 400 or request.endpoint in PRIVATE_PAGES
                or request.blueprint in ('admin', 'reader_auth', 'interaction')):
            response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        return response
