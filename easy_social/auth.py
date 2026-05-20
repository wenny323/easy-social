from __future__ import annotations

import secrets

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from . import captcha
from .extensions import db
from .models import User

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.get("/captcha.png")
def captcha_image():
    if current_user.is_authenticated:
        return redirect(url_for("social.feed"))

    fixed = current_app.config.get("CAPTCHA_FIXED_ANSWER")
    if isinstance(fixed, str) and fixed.strip():
        code = fixed.strip().upper()
    else:
        code = captcha.generate_captcha_text()

    session[captcha.SESSION_CAPTCHA_KEY] = code
    png = captcha.render_captcha_png(code)
    return Response(
        png,
        mimetype="image/png",
        headers={"Cache-Control": "no-store, max-age=0, must-revalidate"},
    )


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("social.feed"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        captcha_input = request.form.get("captcha", "").strip()

        error = None
        fixed = current_app.config.get("CAPTCHA_FIXED_ANSWER")
        if isinstance(fixed, str) and fixed.strip():
            if not captcha_input or not secrets.compare_digest(
                captcha_input.upper(), fixed.strip().upper()
            ):
                error = "Verification code does not match. Please try again."
        else:
            expected = session.get(captcha.SESSION_CAPTCHA_KEY)
            if not expected:
                error = (
                    "Verification code expired or missing. "
                    "Please refresh the verification image and try again."
                )
            elif not secrets.compare_digest(captcha_input.upper(), expected.upper()):
                session.pop(captcha.SESSION_CAPTCHA_KEY, None)
                error = "Verification code does not match. Please try again."

        if not error:
            if not username or not email or not password:
                error = "Username, email, and password are required."
            elif len(username) > 40:
                error = "Username must be 40 characters or fewer."
            elif User.query.filter_by(username=username).first():
                error = "That username is already taken."
            elif User.query.filter_by(email=email).first():
                error = "That email is already registered."

        if error:
            flash(error, "error")
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session.pop(captcha.SESSION_CAPTCHA_KEY, None)
            login_user(user)
            return redirect(url_for("social.feed"))

    return render_template("auth/register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("social.feed"))

    if request.method == "POST":
        username_or_email = request.form.get("username_or_email", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter(
            (User.username == username_or_email)
            | (User.email == username_or_email.lower())
        ).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("social.feed"))

        flash("Invalid username/email or password.", "error")

    return render_template("auth/login.html")


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

