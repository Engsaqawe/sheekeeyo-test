import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request, session
from flask_login import login_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.reader_challenge import ReaderChallenge
from app.models.user import User
from app.notifications import notify_reader_registered, send_email


reader_auth_bp = Blueprint('reader_auth', __name__, url_prefix='/reader-auth')


@reader_auth_bp.route('/request-code', methods=['POST'])
def request_code():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    name = str(data.get('name', '')).strip()
    mode = data.get('mode', 'create')
    if (len(email) > 120 or not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+', email)
            or mode not in ('create', 'login')):
        return jsonify(success=False, message="Geli cinwaan iimayl oo sax ah."), 400
    user = User.query.filter(db.func.lower(User.email) == email).first()
    if user and user.is_admin:
        return jsonify(success=False, message="Akoonkan ku gal qaybta gelitaanka maamulka ee bogga hoose."), 403
    if mode == 'create' and user:
        return jsonify(success=False, exists=True, message="Akoonkan hore ayuu u jiray. Fadlan soo gal."), 409
    if mode == 'login' and not user:
        return jsonify(success=False, missing=True, message="Akoon akhriste oo iimaylkan leh lama helin. Fadlan is diiwaangeli."), 404
    if mode == 'create' and (not name or len(name) > 30):
        return jsonify(success=False, message="Geli magacaaga; ugu badnaan 30 xaraf."), 400

    now = datetime.utcnow()
    ip_hash = hmac.new(current_app.secret_key.encode(),
                       (request.remote_addr or '').encode(), hashlib.sha256).hexdigest()
    recent = ReaderChallenge.query.filter(ReaderChallenge.created_at > now - timedelta(hours=1))
    latest = recent.filter_by(email=email).order_by(ReaderChallenge.created_at.desc()).first()
    if (latest and latest.created_at > now - timedelta(seconds=60)
            or recent.filter_by(email=email).count() >= 5
            or recent.filter_by(ip_hash=ip_hash).count() >= 20):
        return jsonify(success=False, message="Fadlan sug ka hor intaadan codsan koodh kale."), 429

    code = f'{secrets.randbelow(1000000):06d}'
    if mode == 'create':
        user = User(email=email, full_name=name, is_admin=False)
        db.session.add(user)
        db.session.add(ReaderChallenge(id=uuid4().hex, email=email, full_name=name,
                       code_hash=generate_password_hash(secrets.token_hex(16)), ip_hash=ip_hash,
                       expires_at=now, used=True))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(success=False, exists=True, message="Akoonkan hore ayuu u jiray. Fadlan soo gal."), 409
        session.pop('reader_challenge', None)
        login_user(user)
        notify_reader_registered(user)
        return jsonify(success=True, authenticated=True, name=user.full_name, email=user.email)
    challenge = ReaderChallenge(id=uuid4().hex, email=email,
                                full_name=name if mode == 'create' else None,
                                code_hash=generate_password_hash(code), ip_hash=ip_hash,
                                expires_at=now + timedelta(minutes=10))
    db.session.add(challenge)
    db.session.commit()
    body = (f'Koodhkaaga gelitaanka Sheekeeye.com waa:\n\n{code}\n\n'
            'Koodhkani wuxuu dhacayaa 10 daqiiqo kadib. Cidna ha la wadaagin.\n'
            'Haddii aadan codsan koodhkan, iska dhaaf iimaylkan.\n\nSheekeeye.com')
    html_body = (f'<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:28px;color:#17302a">'
                 '<h2>Sheekeeye.com</h2><p>Koodhkaaga gelitaanka Sheekeeye.com waa:</p>'
                 f'<div style="background:#e8f6f1;border:1px solid #b8dfd0;border-radius:6px;padding:20px;text-align:center;font-size:32px;font-weight:bold;letter-spacing:6px">{code}</div>'
                 '<p>Koodhkani wuxuu dhacayaa 10 daqiiqo kadib. Cidna ha la wadaagin.</p>'
                 '<p>Haddii aadan codsan koodhkan, iska dhaaf iimaylkan.</p><p>Sheekeeye.com</p></div>')
    if not send_email(email, 'Koodhka gelitaanka Sheekeeye.com', body, html_body=html_body):
        challenge.used = True
        db.session.commit()
        return jsonify(success=False, message="Iimaylka lama diri karin. Fadlan mar kale isku day."), 503
    session['reader_challenge'] = challenge.id
    return jsonify(success=True, message="Hubi sanduuqa iimaylkaaga si aad u hesho koodhka lixda lambar ah.")


@reader_auth_bp.route('/verify', methods=['POST'])
def verify_code():
    data = request.get_json(silent=True) or {}
    code = str(data.get('code', '')).strip()
    challenge = db.session.get(ReaderChallenge, session.get('reader_challenge', ''))
    now = datetime.utcnow()
    if (not challenge or challenge.used or challenge.expires_at <= now
            or challenge.attempts >= 5):
        return jsonify(success=False, message="Koodhku wuu dhacay ama lama heli karo. Codso koodh cusub."), 400
    if not re.fullmatch(r'\d{6}', code) or not check_password_hash(challenge.code_hash, code):
        ReaderChallenge.query.filter_by(id=challenge.id).update({
            'attempts': ReaderChallenge.attempts + 1})
        db.session.commit()
        return jsonify(success=False, message="Koodhku ma saxna. Fadlan mar kale isku day."), 400

    user = User.query.filter(db.func.lower(User.email) == challenge.email).first()
    if user and user.is_admin:
        return jsonify(success=False, message="Akoonkan ku gal qaybta gelitaanka maamulka ee bogga hoose."), 403
    # Consume the code atomically so simultaneous verification cannot reuse it.
    claimed = ReaderChallenge.query.filter_by(id=challenge.id, used=False).filter(
        ReaderChallenge.attempts < 5, ReaderChallenge.expires_at > now).update({'used': True})
    if not claimed:
        db.session.rollback()
        return jsonify(success=False, message="Koodhkan hore ayaa loo isticmaalay. Codso koodh cusub."), 400
    new_user = user is None
    if new_user:
        if not challenge.full_name:
            db.session.rollback()
            return jsonify(success=False, message="Marka hore samee akoon akhriste."), 400
        user = User(email=challenge.email,
                    full_name=challenge.full_name, is_admin=False)
        db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(success=False, message="Akoonkan hore ayuu u jiray. Fadlan soo gal."), 409
    session.pop('reader_challenge', None)
    login_user(user)
    if new_user:
        notify_reader_registered(user)
    return jsonify(success=True, authenticated=True, name=user.full_name, email=user.email)
