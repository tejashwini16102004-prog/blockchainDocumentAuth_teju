from flask import current_app
from flask_mail import Mail, Message

mail = Mail()


def send_notification_email(recipient_email, subject, body):
    try:
        app = current_app._get_current_object()
        if "mail" not in app.extensions:
            mail.init_app(app)

        msg = Message(subject=subject, recipients=[recipient_email], body=body)
        mail.send(msg)
        return True
    except Exception:
        return False
