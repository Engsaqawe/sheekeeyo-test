import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app, url_for


def send_email(to_email, subject, body, html_body=None):
    smtp_host = current_app.config.get('SMTP_HOST')
    if not smtp_host or not to_email:
        current_app.logger.info('Email skipped: SMTP_HOST or recipient is missing.')
        return False

    from_email = current_app.config.get('SMTP_FROM_EMAIL') or current_app.config.get('SMTP_USERNAME')
    if not from_email:
        current_app.logger.info('Email skipped: SMTP_FROM_EMAIL or SMTP_USERNAME is missing.')
        return False

    message = EmailMessage()
    message['From'] = from_email
    message['To'] = to_email
    message['Subject'] = subject
    message.set_content(body)
    if html_body:
        message.add_alternative(html_body, subtype='html')

    port = int(current_app.config.get('SMTP_PORT') or 587)
    username = current_app.config.get('SMTP_USERNAME')
    password = current_app.config.get('SMTP_PASSWORD')
    use_tls = current_app.config.get('SMTP_USE_TLS', True)
    if username and not password:
        current_app.logger.warning('Email skipped: SMTP_PASSWORD is missing.')
        return False
    if smtp_host == 'smtp.gmail.com' and password:
        password = password.replace(' ', '')

    try:
        with smtplib.SMTP(smtp_host, port, timeout=15) as smtp:
            if use_tls:
                smtp.starttls(context=ssl.create_default_context())
            if username and password:
                smtp.login(username, password)
            smtp.send_message(message)
        return True
    except Exception:
        current_app.logger.exception('Unable to send email notification.')
        return False


def notify_reader_registered(user):
    login_link = url_for('public.login', _external=True)
    body = (
        f"Salaan {user.full_name},\n\n"
        "Ku soo dhowow Sheekeeye.com! Akoonkaaga waa la sameeyay.\n"
        "Waxaad hadda akhrisan kartaa sheekooyinka, keydsan kartaa kuwa aad\n"
        "jeceshahay, kana qayb qaadan kartaa faallooyinka.\n\n"
        f"Iimaylkaaga: {user.email}\n"
        f"Soo gal: {login_link}\n\n"
        "Sheekeeye.com"
    )
    return send_email(user.email, 'Ku soo dhowow Sheekeeye.com', body)


def notify_admin_story_submitted(story, admin_email):
    story_link = url_for('admin.edit_story', story_id=story.id, _external=True)
    body = (
        "Sheeko cusub oo akhriste soo diray ayaa sugaysa dib u eegis.\n\n"
        f"Qoraaga: {story.submitter_name}\n"
        f"Iimaylka: {story.submitter_email}\n"
        f"Qoraalka aqoonsiga sheekada: {story.title_eng}\n\n"
        f"Halkan dib ugu eeg: {story_link}"
    )
    return send_email(admin_email, 'Sheeko cusub ayaa sugaysa dib u eegis', body)


def notify_writer_story_submitted(story):
    body = (
        f"Salaan {story.submitter_name},\n\n"
        f"Waad ku mahadsan tahay sheekadaada: {story.title_eng}.\n"
        "Waan helnay, waxaana hadda lagu samaynayaa dib u eegis.\n"
        "Waxaan iimayl kuu soo diri doonaa marka la daabaco.\n\n"
        "Sheekeeye.com"
    )
    return send_email(story.submitter_email, 'Waad ku mahadsan tahay sheekadaada | Sheekeeye.com', body)


def notify_writer_story_published(story, story_url):
    if not story.submitter_email:
        return False
    name = story.submitter_name or 'qoraa'
    body = (
        f"Salaan {name},\n\n"
        "Sheekadaada waxaa lagu daabacay Sheekeeye.com.\n\n"
        f"Halkan ka akhri: {story_url}\n\n"
        "Waad ku mahadsan tahay wadaagista sheekadaada.\n\nSheekeeye.com"
    )
    return send_email(story.submitter_email, 'Sheekadaada waa la daabacay', body)
