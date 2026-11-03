import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, session, current_app
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models.user import User
from app.models.story import Story
from app.models.category import Category
from app.models.interaction import Comment, Interaction
from app.models.visitor import Visitor
from app.models.contact_message import ContactMessage
from app.models.audit_log import AuditLog
from app.audit import record_admin_action
from app.visitor_tracking import visitor_today
from .forms import LoginForm, StoryForm, CategoryForm
from .utils import admin_required, save_image
from app.notifications import notify_writer_story_published, send_email
from datetime import datetime, timedelta
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

admin_bp = Blueprint('admin', __name__, template_folder='templates')


@admin_bp.route('/audit-logs')
@login_required
@admin_required
def audit_logs():
    query = AuditLog.query
    action = request.args.get('action', '')
    if action:
        query = query.filter_by(action=action)
    logs = db.paginate(query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()),
                       page=request.args.get('page', 1, type=int), per_page=25, error_out=False)
    actions = [row[0] for row in db.session.query(AuditLog.action).distinct().order_by(AuditLog.action)]
    return render_template('audit_logs.html', logs=logs, actions=actions, selected_action=action,
                           somalia_offset=timedelta(hours=3))


def filtered_story_query():
    categories = Category.query.order_by(Category.name_som, Category.id).all()
    category_id = request.args.get('category', session.get('admin_story_category', 0), type=int)
    category_id = category_id if category_id in {item.id for item in categories} else 0
    sort = request.args.get('sort', session.get('admin_story_sort', 'newest'))
    sort = sort if sort in ('newest', 'oldest') else 'newest'
    session['admin_story_category'] = category_id
    session['admin_story_sort'] = sort
    query = Story.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    order = (Story.created_at.asc(), Story.id.asc()) if sort == 'oldest' else (Story.created_at.desc(), Story.id.desc())
    return query.order_by(*order), {'categories': categories, 'selected_category': category_id, 'selected_sort': sort}


@admin_bp.route('/categories', methods=['POST'])
@login_required
@admin_required
def add_category():
    form = CategoryForm()
    if not form.validate_on_submit():
        return jsonify(success=False, errors=form.errors), 400
    duplicate = Category.query.filter(db.or_(
        db.func.lower(Category.name_som) == form.name_som.data.lower(),
        db.func.lower(Category.name_eng) == form.name_eng.data.lower())).first()
    if duplicate:
        return jsonify(success=False, message='A category with this name already exists.'), 400
    category = Category(name_som=form.name_som.data, name_eng=form.name_eng.data)
    if (any(existing.slug == category.slug for existing in Category.query.all())
            or Story.query.filter_by(slug=category.slug).first()):
        return jsonify(success=False, message='A category with this URL name already exists.'), 400
    db.session.add(category)
    try:
        db.session.flush()
        record_admin_action('category.created', 'category', category.id, 'Added a category')
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(success=False, message='A category with this name already exists.'), 400
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(success=False, message='Could not save the category. Please try again.'), 500
    return jsonify(success=True, id=category.id), 201


@admin_bp.route('/stories/<int:story_id>/preview')
@login_required
@admin_required
def story_preview(story_id):
    story = Story.query.get_or_404(story_id)
    return jsonify(content_som=story.content_som, content_eng=story.content_eng,
                   author=story.submitter_name or 'Admin',
                   category=story.category.name_som if story.category else 'None',
                   status=story.status, date=story.created_at.strftime('%d/%m/%Y'),
                   edit_url=url_for('admin.edit_story', story_id=story.id),
                   delete_url=url_for('admin.delete_story', story_id=story.id))


@admin_bp.route('/feedback')
@login_required
@admin_required
def feedback():
    query = Interaction.query.filter(Interaction.is_dislike.is_(True),
                                     Interaction.reason.isnot(None), Interaction.reason != '')
    page = db.paginate(query.order_by(Interaction.created_at.desc(), Interaction.id.desc()),
                       page=request.args.get('page', 1, type=int), per_page=20, error_out=False)
    return render_template('feedback.html', feedback=page, somalia_offset=timedelta(hours=3))


@admin_bp.route('/messages')
@login_required
@admin_required
def messages():
    page = db.paginate(ContactMessage.query.order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc()),
                       page=request.args.get('page', 1, type=int), per_page=20, error_out=False)
    return render_template('messages.html', messages=page)


def unread_message_data():
    unread = ContactMessage.query.filter(ContactMessage.read_at.is_(None))
    return {'count': unread.count(), 'items': [
        {'id': item.id, 'name': item.user.full_name, 'preview': item.content[:80]}
        for item in unread.order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc()).limit(5)]}


def message_data(message):
    return {'id': message.id, 'name': message.user.full_name, 'email': message.email,
            'content': message.content, 'read': message.read_at is not None,
            'date': message.created_at.strftime('%d/%m/%Y %H:%M UTC'),
            'reply': message.reply_content or '',
            'replied_at': message.replied_at.strftime('%d/%m/%Y %H:%M UTC') if message.replied_at else ''}


@admin_bp.route('/messages/notifications')
@login_required
@admin_required
def message_notifications():
    return jsonify(unread_message_data())


@admin_bp.route('/messages/<int:message_id>')
@login_required
@admin_required
def message_detail(message_id):
    return jsonify(message_data(ContactMessage.query.get_or_404(message_id)))


@admin_bp.route('/messages/<int:message_id>/read', methods=['POST'])
@login_required
@admin_required
def mark_message_read(message_id):
    message = ContactMessage.query.get_or_404(message_id)
    if message.read_at is None:
        message.read_at = datetime.utcnow()
        record_admin_action('message.read', 'message', message.id, 'Marked a contact message as read')
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(success=False, message='Could not mark this message as read. Please try again.'), 500
    return jsonify(success=True, item=message_data(message), notifications=unread_message_data())


@admin_bp.route('/messages/<int:message_id>/reply', methods=['POST'])
@login_required
@admin_required
def reply_to_message(message_id):
    message = ContactMessage.query.get_or_404(message_id)
    reply = request.form.get('reply', '').strip()
    if not reply or len(reply) > 2000:
        return jsonify(success=False, message='Enter a reply of up to 2,000 characters.'), 400
    body = f'Salaan {message.user.full_name},\n\n{reply}\n\nSheekeeye.com\n\nFarriintaadii:\n{message.content}'
    if not send_email(message.email, 'Jawaabta farriintaada Sheekeeye.com', body):
        return jsonify(success=False, message='Email could not be sent. Your reply is still here; please try again.'), 503
    message.reply_content = reply
    message.replied_at = datetime.utcnow()
    message.read_at = message.read_at or message.replied_at
    record_admin_action('message.replied', 'message', message.id, 'Sent a reply to a contact message')
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(success=False, email_sent=True,
                       message='Email was sent, but reply history could not be saved. Do not resend.'), 500
    return jsonify(success=True, item=message_data(message), notifications=unread_message_data())

@admin_bp.context_processor
def pending_story_notifications():
    if not current_user.is_authenticated or not current_user.is_admin:
        return {'pending_count': 0, 'pending_notifications': [], 'unread_messages': {'count': 0, 'items': []}}
    pending = Story.query.filter_by(status='draft')
    return {'pending_count': pending.count(),
            'pending_notifications': pending.order_by(Story.created_at.desc(), Story.id.desc()).limit(5).all(),
            'unread_messages': unread_message_data()}

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for('admin.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.is_admin and user.check_password(form.password.data):
            login_user(user)
            record_admin_action('admin.login', 'admin', user.id, 'Signed in to the admin panel', actor=user)
            db.session.commit()
            return redirect(url_for('admin.dashboard'))
        else:
            record_admin_action('admin.login_failed', 'admin', summary='Unsuccessful admin sign-in')
            db.session.commit()
            flash('Invalid username or password', 'error')
    return render_template('admin_login.html', form=form)

@admin_bp.route('/logout')
@login_required
def logout():
    if current_user.is_admin:
        record_admin_action('admin.logout', 'admin', current_user.id, 'Signed out of the admin panel')
        db.session.commit()
    logout_user()
    return redirect(url_for('admin.login'))

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    story_query, filters = filtered_story_query()
    total_stories = story_query.count()
    total_categories = Category.query.count()
    total_views = db.session.query(db.func.sum(Story.views)).scalar() or 0
    total_users = User.query.count()
    total_visitors = Visitor.query.count()
    today_visitors = Visitor.query.filter_by(last_visit_on=visitor_today()).count()
    total_interactions = Interaction.query.count()
    recent_stories = story_query.limit(5).all()
    return render_template('dashboard.html',
                           total_stories=total_stories,
                           total_categories=total_categories,
                           total_views=total_views,
                           total_users=total_users,
                           total_visitors=total_visitors,
                           today_visitors=today_visitors,
                           total_interactions=total_interactions,
                           recent_stories=recent_stories, **filters)

@admin_bp.route('/add-story', methods=['GET', 'POST'])
@login_required
@admin_required
def add_story():
    form = StoryForm()
    form.category_id.choices = [(c.id, f"{c.name_som} / {c.name_eng}") for c in Category.query.all()]
    if form.validate_on_submit():
        from app.author_images import save_author_image
        try:
            author_image = save_author_image(form.author_image.data)
        except (ValueError, OSError) as error:
            return jsonify(success=False, message=str(error)), 400
        # Handle image upload
        image_filename = None
        if form.image.data:
            image_filename = save_image(form.image.data)
        story = Story(
            title_som=' '.join(form.content_som.data.split())[:180],
            title_eng=' '.join(form.content_eng.data.split())[:180],
            published_at=datetime.utcnow() if form.status.data == 'published' else None,
            submitter_name=form.submitter_name.data or None,
            submitter_title=form.submitter_title.data or None,
            submitter_image=author_image,
            content_som=form.content_som.data,
            content_eng=form.content_eng.data,
            image=image_filename,
            status=form.status.data,
            category_id=form.category_id.data
        )
        db.session.add(story)
        db.session.flush()
        record_admin_action('story.created', 'story', story.id, 'Added a story: ' + story.status)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Story added successfully!'})
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': False, 'errors': form.errors}), 400
    return render_template('add_story.html', form=form)

@admin_bp.route('/manage-stories')
@login_required
@admin_required
def manage_stories():
    page = request.args.get('page', 1, type=int)
    query, filters = filtered_story_query()
    stories = query.paginate(page=page, per_page=10, error_out=False)
    return render_template('manage_stories.html', stories=stories, category_form=CategoryForm(), **filters)

@admin_bp.route('/pending-stories')
@login_required
@admin_required
def pending_stories():
    page = request.args.get('page', 1, type=int)
    query, filters = filtered_story_query()
    stories = query.filter_by(status='draft').paginate(page=page, per_page=10, error_out=False)
    return render_template('manage_stories.html', stories=stories, pending=True, category_form=CategoryForm(), **filters)

@admin_bp.route('/edit-story/<int:story_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_story(story_id):
    story = Story.query.get_or_404(story_id)
    form = StoryForm(obj=story)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    form.category_id.choices = [(c.id, f"{c.name_som} / {c.name_eng}") for c in Category.query.all()]
    if form.validate_on_submit():
        try:
            from app.author_images import save_author_image
            author_image = save_author_image(form.author_image.data) or story.submitter_image
            upload = form.image.data
            image_filename = save_image(upload) if isinstance(upload, FileStorage) and upload.filename else story.image
        except (OSError, ValueError):
            current_app.logger.exception('Unable to save story thumbnail')
            if is_ajax:
                return jsonify({'success': False, 'message': 'Unable to save the thumbnail. Please try again.'}), 500
            flash('Unable to save the thumbnail. Please try again.', 'error')
            return render_template('edit_story.html', form=form, story=story), 500
        previous_status = story.status
        if previous_status != 'published' and form.status.data == 'published' and not story.published_at:
            story.published_at = datetime.utcnow()
        if 'submitter_name' in request.form:
            story.submitter_name = form.submitter_name.data or None
        if 'submitter_title' in request.form:
            story.submitter_title = form.submitter_title.data or None
        story.submitter_image = author_image
        story.content_som = form.content_som.data
        story.content_eng = form.content_eng.data
        story.status = form.status.data
        story.category_id = form.category_id.data
        story.image = image_filename
        try:
            record_admin_action('story.updated', 'story', story.id,
                                'Updated a story: ' + previous_status + ' -> ' + story.status)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception('Unable to update story')
            if is_ajax:
                return jsonify({'success': False, 'message': 'Unable to save the story. Please try again.'}), 500
            flash('Unable to save the story. Please try again.', 'error')
            return render_template('edit_story.html', form=form, story=story), 500
        if previous_status != 'published' and story.status == 'published' and story.submitter_email and not story.approved_notified_at:
            story_url = url_for('public.story_detail', slug=story.slug, _external=True)
            if notify_writer_story_published(story, story_url):
                story.approved_notified_at = datetime.utcnow()
                db.session.commit()
        if is_ajax:
            return jsonify({'success': True, 'message': 'Story updated!'})
        flash('Story updated!', 'success')
        return redirect(url_for('admin.manage_stories'))
    if request.method == 'POST' and is_ajax:
        return jsonify({'success': False, 'errors': form.errors}), 400
    return render_template('edit_story.html', form=form, story=story)

@admin_bp.route('/delete-story/<int:story_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_story(story_id):
    story = Story.query.get_or_404(story_id)
    try:
        record_admin_action('story.deleted', 'story', story.id, 'Deleted a story: ' + story.status)
        db.session.delete(story)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception('Unable to delete story')
        return jsonify(success=False, message='Unable to delete the story. Please try again.'), 500
    return jsonify({'success': True, 'message': 'Story deleted.'})

@admin_bp.route('/manage-users')
@login_required
@admin_required
def manage_users():
    users = User.query.order_by(User.id.desc()).all()
    return render_template('users.html', users=users)

@admin_bp.route('/interactions')
@login_required
@admin_required
def interactions():
    comments = Comment.query.order_by(Comment.created_at.desc()).all()
    interactions = Interaction.query.order_by(Interaction.created_at.desc()).all()
    return render_template('interactions.html', comments=comments, interactions=interactions)
