from flask import Flask, render_template, request, redirect, session, jsonify
from functools import wraps
from datetime import datetime, timedelta, UTC
import jwt
from database import db, User, Document
from hashing import generate_hash
from qrcode_generator import generate_qr
from blockchain import Blockchain
from email_service import mail, send_notification_email
from storage import create_storage, StorageError
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
APP_VERSION = "1.0"

app.config["SECRET_KEY"] = "blockchain123-secret-key-should-be-long-and-random"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["BLOCKCHAIN"] = Blockchain()
app.config["JWT_ALGORITHM"] = "HS256"
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "your-email@gmail.com"
app.config["MAIL_PASSWORD"] = "your-app-password"
app.config["MAIL_DEFAULT_SENDER"] = "your-email@gmail.com"
app.config["CLOUD_STORAGE_PROVIDER"] = os.getenv("CLOUD_STORAGE_PROVIDER", "local")
app.config["CLOUD_STORAGE_BUCKET"] = os.getenv("CLOUD_STORAGE_BUCKET")
app.config["CLOUD_STORAGE_PREFIX"] = os.getenv("CLOUD_STORAGE_PREFIX", "documents")
app.config["AWS_REGION"] = os.getenv("AWS_REGION")

storage = create_storage(app.config)

mail.init_app(app)


def create_token(user):
    payload = {
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "exp": datetime.now(UTC) + timedelta(hours=12),
    }
    return jwt.encode(payload, app.config["SECRET_KEY"], algorithm=app.config["JWT_ALGORITHM"])


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")

        user = db.session.get(User, session["user_id"])
        if not user or user.role != "admin":
            return "Access denied. Admin privileges required.", 403
        return f(*args, **kwargs)
    return decorated_function


db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form["fullname"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form.get("role", "user")

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            return "Email already registered. Please login."

        if role not in ["user", "admin", "verifier"]:
            role = "user"

        user = User(
            fullname=fullname,
            email=email,
            password=password,
            role=role
        )

        db.session.add(user)
        db.session.commit()

        send_notification_email(
            user.email,
            "Registration Successful",
            "Welcome to the Blockchain Document Authentication System. Your account has been created successfully.",
        )

        return redirect("/login")

    return render_template("register.html")


@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    fullname = data.get("fullname")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "user")

    if not fullname or not email or not password:
        return jsonify({"error": "fullname, email and password are required"}), 400

    if role not in ["user", "admin", "verifier"]:
        role = "user"

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered."}), 409

    user = User(fullname=fullname, email=email, password=password, role=role)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "id": user.id,
        "fullname": user.fullname,
        "email": user.email,
        "role": user.role,
    }), 201


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    password = data.get("password")

    user = User.query.filter_by(email=email, password=password).first()
    if not user:
        return jsonify({"error": "Invalid Email or Password"}), 401

    token = create_token(user)
    return jsonify({
        "token": token,
        "user": {
            "id": user.id,
            "fullname": user.fullname,
            "email": user.email,
            "role": user.role,
        },
    }), 200


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(
            email=email,
            password=password
        ).first()

        if user:
            session["user_id"] = user.id
            session["role"] = user.role
            session["email"] = user.email
            return redirect("/dashboard")

        return "Invalid Email or Password"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():

    if request.method == "POST":

        file = request.files["document"]

        if file:

            filename = secure_filename(file.filename)

            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )

            file.save(filepath)

            document_hash = generate_hash(filepath)
            try:
                storage_key = storage.save(filepath, filename)
            except StorageError as exc:
                return f"Document storage failed: {exc}", 500

            document = Document(
                filename=filename,
                filehash=document_hash,
                storage_key=storage_key
            )

            db.session.add(document)
            db.session.commit()

            blockchain = app.config["BLOCKCHAIN"]
            blockchain_record = blockchain.add_document(filename, document_hash)
            qr_path = generate_qr(filename, document_hash)

            send_notification_email(
                session.get("email", "demo@example.com"),
                "Document Uploaded",
                f"Your document '{filename}' was uploaded successfully. Hash: {document_hash}",
            )

            return render_template(
                "upload_success.html",
                filename=filename,
                document_hash=document_hash,
                qr_image="/static/qr/" + filename + ".png",
                blockchain_record=blockchain_record,
                blockchain_valid=blockchain.is_valid_chain()
            )

    return render_template("upload.html")

@app.route("/verify", methods=["GET", "POST"])
@login_required
def verify():

    if request.method == "POST":

        file = request.files["document"]

        if file:

            filename = secure_filename(file.filename)

            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )

            file.save(filepath)

            new_hash = generate_hash(filepath)

            document = Document.query.filter_by(
                filename=filename
            ).first()

            if document:

                if document.filehash == new_hash:

                    send_notification_email(
                        session.get("email", "demo@example.com"),
                        "Document Verified",
                        f"Your document '{document.filename}' has been verified successfully.",
                    )

                    return render_template(
                        "verified.html",
                        filename=document.filename,
                        document_hash=document.filehash
                    )

                else:

                    send_notification_email(
                        session.get("email", "demo@example.com"),
                        "Document Tampering Detected",
                        f"Your document '{document.filename}' may have been modified or tampered with.",
                    )

                    return render_template("tampered.html")

            else:

                return """
                <h2>No Record Found.</h2>

                <a href='/dashboard'>Back</a>
                """

    return render_template("verify.html")
@app.route("/admin")
@login_required
@admin_required
def admin():

    documents = Document.query.all()
    blockchain = app.config["BLOCKCHAIN"]

    return render_template(
        "admin.html",
        documents=documents,
        blockchain=blockchain,
        blockchain_valid=blockchain.is_valid_chain(),
        chain_length=len(blockchain.chain)
    )
if __name__ == "__main__":
    app.run(debug=True)