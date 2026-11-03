from flask import Blueprint, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models.interaction import Interaction, Comment
from app.models.story import Story
from app.models.contact_message import ContactMessage
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime

interaction_bp = Blueprint('interaction', __name__)


def reaction_counts(story_id):
    counts = dict(db.session.query(Interaction.is_dislike, db.func.count(Interaction.id))
                  .filter(Interaction.story_id == story_id)
                  .group_by(Interaction.is_dislike).all())
    return counts.get(False, 0), counts.get(True, 0)

@interaction_bp.route('/like/<int:story_id>', methods=['POST'])
@login_required
def like_story(story_id):
    Story.query.with_entities(Story.id).filter_by(id=story_id).first_or_404()
    existing = Interaction.query.filter_by(user_id=current_user.id, story_id=story_id).first()
    
    if existing:
        if not existing.is_dislike:
            # Already liked, so unlike
            db.session.delete(existing)
            message = "Waad ka noqotay jeclaanshaha sheekadan."
            liked = False
        else:
            # Change dislike to like
            existing.is_dislike = False
            existing.reason = None
            message = "Waxaad diidmada u beddeshay jeclaansho."
            liked = True
    else:
        # New like
        interaction = Interaction(user_id=current_user.id, story_id=story_id, is_dislike=False)
        db.session.add(interaction)
        message = "Waad jeclaatay sheekadan."
        liked = True
    
    db.session.commit()
    
    # Calculate counts
    likes, dislikes = reaction_counts(story_id)
    
    return jsonify({
        'success': True, 
        'message': message, 
        'liked': liked,
        'likes_count': likes,
        'dislikes_count': dislikes
    })

@interaction_bp.route('/dislike/<int:story_id>', methods=['POST'])
@login_required
def dislike_story(story_id):
    Story.query.with_entities(Story.id).filter_by(id=story_id).first_or_404()
    reason = request.form.get('reason', '').strip()
    if len(reason) > 1000:
        return jsonify(success=False, message="Sababtaadu ha ka badnaan 1,000 xaraf."), 400
    existing = Interaction.query.filter_by(user_id=current_user.id, story_id=story_id).first()
    
    if existing:
        if existing.is_dislike:
            # Already disliked, so remove
            db.session.delete(existing)
            message = "Waad ka noqotay diidmada sheekadan."
            disliked = False
        else:
            # Change like to dislike
            existing.is_dislike = True
            existing.reason = reason or None
            existing.created_at = datetime.utcnow()
            message = "Waxaad jeclaanshaha u beddeshay diidmo."
            disliked = True
    else:
        # New dislike
        interaction = Interaction(user_id=current_user.id, story_id=story_id, is_dislike=True, reason=reason or None)
        db.session.add(interaction)
        message = "Waad diidday sheekadan."
        disliked = True
    
    db.session.commit()
    
    # Calculate counts
    likes, dislikes = reaction_counts(story_id)
    
    return jsonify({
        'success': True, 
        'message': message, 
        'disliked': disliked,
        'likes_count': likes,
        'dislikes_count': dislikes
    })

@interaction_bp.route('/comment/<int:story_id>', methods=['POST'])
@login_required
def add_comment(story_id):
    story = Story.query.filter_by(id=story_id, status='published').first_or_404()
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    content = request.form.get('content', '').strip()
    if not content or len(content) > 250:
        message = "Faalladu ma noqon karto mid madhan." if not content else "Faalladu ha ka badnaan 250 xaraf."
        if is_ajax:
            return jsonify({'success': False, 'message': message}), 400
        flash(message)
        return redirect(url_for('public.story_detail', slug=story.slug))
    
    comment = Comment(content=content, user_id=current_user.id, story_id=story_id)
    db.session.add(comment)
    db.session.commit()

    if is_ajax:
        return jsonify({
            'success': True,
            'comment': {'id': comment.id, 'name': current_user.full_name,
                        'content': comment.content,
                        'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')},
            'comments_count': Comment.query.filter_by(story_id=story.id).count()
        }), 201
    
    flash("Faalladaada waa lagu daray.", 'success')
    return redirect(url_for('public.story_detail', slug=story.slug))

@interaction_bp.route('/download-track/<int:story_id>', methods=['POST'])
def download_track(story_id):
    story = Story.query.get_or_404(story_id)
    story.downloads += 1
    db.session.commit()
    return jsonify({'success': True, 'downloads': story.downloads})


@interaction_bp.route('/contact', methods=['POST'])
@login_required
def send_contact_message():
    content = request.form.get('message', '').strip()
    if not content or len(content) > 250:
        return jsonify(success=False, message="Geli farriin aan ka badnayn 250 xaraf."), 400
    message = ContactMessage(user_id=current_user.id, email=current_user.email, content=content)
    db.session.add(message)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(success=False, message="Farriintaada lama diri karin. Fadlan mar kale isku day."), 500
    return jsonify(success=True, message="Mahadsanid, farriintaada waa la diray."), 201
