from flask import Blueprint, render_template, abort, jsonify, request, flash, redirect, url_for, current_app
from app.extensions import db
from app.models.story import Story
from app.models.category import Category, public_categories
from app.models.user import User
from app.models.interaction import Interaction
from flask_login import login_user, logout_user, current_user, login_required
import random
from sqlalchemy import or_
from sqlalchemy.orm import joinedload, selectinload
from app.models.interaction import Comment
from datetime import datetime
from app.notifications import notify_admin_story_submitted, notify_writer_story_submitted

public_bp = Blueprint('public', __name__, template_folder='templates')

def _card_query():
    # Fetch relationships in batches instead of issuing queries for each card.
    return Story.query.options(
        joinedload(Story.category),
        selectinload(Story.interactions),
        selectinload(Story.comments).load_only(Comment.id, Comment.story_id))

def _get_featured_stories():
    likes = db.session.query(
        Interaction.story_id,
        db.func.count(Interaction.id).label('likes_count')
    ).filter(Interaction.is_dislike.is_(False)).group_by(Interaction.story_id).subquery()
    return _card_query().outerjoin(likes, Story.id == likes.c.story_id).filter(
        Story.status == 'published'
    ).order_by(
        db.func.coalesce(likes.c.likes_count, 0).desc(),
        db.func.coalesce(Story.views, 0).desc(),
        Story.created_at.desc(), Story.id.desc()
    ).limit(3).all()

def _get_platform_stats():
    """Helper to fetch platform statistics for the home page."""
    total_users = User.query.filter_by(is_admin=False).count()
    total_views = db.session.query(db.func.sum(Story.views)).scalar() or 0
    total_downloads = db.session.query(db.func.sum(Story.downloads)).scalar() or 0
    total_stories = Story.query.filter_by(status='published').count()
    
    return {
        'users': total_users,
        'views': total_views,
        'downloads': total_downloads,
        'stories': total_stories
    }

@public_bp.route('/')
def home():
    # Fetch all published stories and randomize them
    stories = _card_query().filter_by(status='published').order_by(Story.created_at.desc()).all()
    categories = public_categories()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render_template('_story_results.html', stories=stories, categories=categories)
    
    # Platform Stats using helper
    stats = _get_platform_stats()
    
    # Latest Comments for "What Visitors Say"
    from app.models.interaction import Comment
    latest_comments = Comment.query.options(joinedload(Comment.user)).order_by(Comment.created_at.desc()).limit(3).all()
    
    return render_template('home.html', 
                           stories=stories, 
                           featured_stories=_get_featured_stories(),
                           categories=categories,
                           stats=stats,
                           latest_comments=latest_comments)

@public_bp.route('/story/<int:story_id>')
def legacy_story_detail(story_id):
    story = Story.query.filter_by(id=story_id, status='published').first_or_404()
    location = url_for('public.story_detail', slug=story.slug)
    if request.query_string:
        location += '?' + request.query_string.decode('utf-8', errors='replace')
    return redirect(location, code=301)


# Category links share the root URL namespace with story links.
@public_bp.route('/<slug>', endpoint='category_page', build_only=True)
@public_bp.route('/<slug>')
def story_detail(slug):
    category = next((category for category in public_categories() if category.slug == slug), None)
    if category:
        return render_category(category)
    story = Story.query.with_entities(Story.id).filter_by(slug=slug, status='published').first_or_404()
    # Increment views
    # Atomic SQL avoids a lost view when readers open the same story together.
    db.session.execute(db.update(Story).where(Story.id == story.id).values(
        views=db.func.coalesce(Story.views, 0) + 1))
    db.session.commit()
    story = Story.query.options(
        joinedload(Story.category), selectinload(Story.interactions),
        selectinload(Story.comments).joinedload(Comment.user)
    ).filter_by(slug=slug, status='published').first_or_404()
    # Get 3 random published stories (excluding current)
    other_stories = Story.query.options(joinedload(Story.category)).filter(Story.status=='published', Story.id != story.id).order_by(Story.created_at.desc()).limit(3).all()
    return render_template('story_detail.html', story=story, related=other_stories)


@public_bp.route('/submit-story', methods=['GET', 'POST'])
def submit_story():
    if not current_user.is_authenticated:
        if request.method == 'POST':
            return jsonify(success=False, login_required=True), 401
        return render_template('submit_story.html', submitted=False)
    if request.method == 'POST':
        first_name = request.form.get('author_name', current_user.full_name).strip()
        email = current_user.email
        body = request.form.get('story_body', '').strip()
        author_title = request.form.get('author_title', '').strip()

        if not first_name or len(first_name) > 30:
            return jsonify(success=False, message="Geli magaca qoraaga; ugu badnaan 30 xaraf."), 400
        if not body:
            return jsonify(success=False, message="Geli qoraalka sheekadaada."), 400
        if len(author_title) > 50:
            return jsonify(success=False, message="Darajada qoraaga ha ka badnaan 50 xaraf."), 400
        from app.author_images import save_author_image
        try:
            author_image = save_author_image(request.files.get('author_image'))
        except ValueError as error:
            return jsonify(success=False, message=str(error)), 400
        except OSError:
            current_app.logger.exception('Unable to save author picture')
            return jsonify(success=False, message="Sawirkaaga lama kaydin karin. Fadlan mar kale isku day."), 500

        story = Story(
            title_som=' '.join(body.split())[:180],
            title_eng=' '.join(body.split())[:180],
            excerpt_som=body[:180],
            excerpt_eng=body[:180],
            content_som=body,
            content_eng=body,
            status='draft',
            submitter_name=first_name,
            submitter_id=current_user.id,
            submitter_email=email,
            submitter_title=author_title or None,
            submitter_image=author_image,
            submitted_at=datetime.utcnow()
        )
        db.session.add(story)
        db.session.commit()

        admin_email = current_app.config.get('ADMIN_NOTIFICATION_EMAIL')
        if not admin_email:
            admin_user = User.query.filter_by(is_admin=True).first()
            admin_email = admin_user.email if admin_user else None
        notify_admin_story_submitted(story, admin_email)
        notify_writer_story_submitted(story)

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify(success=True, message="Mahadsanid. Sheekadaadu waxay ku jirtaa dib u eegis."), 201
        flash("Mahadsanid. Sheekadaadu waxay ku jirtaa dib u eegis.", 'success')
        return redirect(url_for('public.submit_story', submitted='1'))

    return render_template('submit_story.html', submitted=request.args.get('submitted') == '1')

@public_bp.route('/category/<int:category_id>')
def category_filter(category_id):
    category = Category.query.get_or_404(category_id)
    location = url_for('public.category_page', slug=category.slug)
    if request.query_string:
        location += '?' + request.query_string.decode('utf-8', errors='replace')
    return redirect(location, code=301)


def render_category(category):
    stories = _card_query().filter_by(category_id=category.id, status='published').order_by(Story.created_at.desc()).all()
    categories = public_categories()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render_template('_story_results.html', stories=stories, current_category=category, categories=categories)
    stats = _get_platform_stats()
    return render_template('home.html', stories=stories, featured_stories=_get_featured_stories(), current_category=category, categories=categories, stats=stats)

@public_bp.route('/search')
def search():
    query = request.args.get('q', '').strip()
    if query:
        fields = [Story.title_som, Story.title_eng, Story.excerpt_som,
                  Story.excerpt_eng, Story.content_som, Story.content_eng,
                  Category.name_som, Category.name_eng]
        matches = [field.ilike('%' + word.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%', escape='\\')
                   for word in query.split()[:20] for field in fields]
        stories = _card_query().outerjoin(Category).filter(or_(*matches), Story.status == 'published').order_by(Story.created_at.desc()).all()
    else:
        stories = []
    
    return render_template('search_results.html', stories=stories, query=query)

@public_bp.route('/random-story')
def random_story():
    # Use a method that works for both SQLite and MySQL
    # Count published stories
    count = Story.query.filter_by(status='published').count()
    if count == 0:
        return jsonify({'error': 'No stories found'}), 404
    
    # Get a random index
    random_idx = random.randint(0, count - 1)
    # Get the story at that index
    story = Story.query.filter_by(status='published').offset(random_idx).first()
    
    return jsonify({'id': story.id, 'url': url_for('public.story_detail', slug=story.slug)})


@public_bp.route('/api/stories')
def collection_stories():
    ids = [int(value) for value in request.args.get('ids', '').split(',')[:100] if value.isdigit()]
    stories = Story.query.options(joinedload(Story.category)).filter(Story.id.in_(ids), Story.status == 'published').all()
    return jsonify([{'id': str(story.id), 'preview_som': story.opening('som'),
                     'preview_eng': story.opening('eng'),
                     'url': url_for('public.story_detail', slug=story.slug),
                     'image': story.image_url}
                    for story in stories])

@public_bp.route('/about')
def about():
    return render_template('about.html')

@public_bp.route('/privacy-policy')
def privacy_policy():
    return render_template('privacy_policy.html')

@public_bp.route('/terms')
def terms():
    return render_template('terms.html')

@public_bp.route('/register')
def register():
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    return render_template('reader_access.html', reader_mode='create')

@public_bp.route('/login')
def login():
    if current_user.is_authenticated:
        return redirect(url_for('public.home'))
    return render_template('reader_access.html', reader_mode='login')

@public_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Waad ka baxday.", 'success')
    return redirect(url_for('public.home'))
