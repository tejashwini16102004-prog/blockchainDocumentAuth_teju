from flask import Flask

from email_service import send_notification_email, mail


def test_send_notification_email_uses_mailer(monkeypatch):
    app = Flask(__name__)
    app.config.update(
        MAIL_SERVER="smtp.example.com",
        MAIL_PORT=587,
        MAIL_USERNAME="demo@example.com",
        MAIL_PASSWORD="secret",
        MAIL_USE_TLS=True,
        MAIL_USE_SSL=False,
    )

    captured = {}

    def fake_send(message):
        captured["recipients"] = message.recipients
        captured["subject"] = message.subject
        captured["body"] = message.body

    monkeypatch.setattr(mail, "send", fake_send)

    with app.app_context():
        result = send_notification_email(
            "user@example.com",
            "Welcome",
            "Your document was uploaded successfully.",
        )

    assert result is True
    assert captured["recipients"] == ["user@example.com"]
    assert captured["subject"] == "Welcome"
    assert "uploaded successfully" in captured["body"]
