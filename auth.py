"""
auth.py
-------
Flask session authentication, role protection and lockout logic.
"""

from functools import wraps

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import get_db_connection

auth_bp = Blueprint("auth", __name__)

MAX_FAILED_ATTEMPTS = 3


def _normalize_username(username):
    return (username or "").strip().lower()


def authenticate_user(username, password):
    """
    Verify credentials and apply the 3-strike lockout rule.

    Returns (user_dict, error_message). Exactly one of the two is non-None.
    """
    username = _normalize_username(username)
    conn = get_db_connection()
    try:
        # Fetch the row first; writes below happen only after the checks so a
        # locked account stays locked even with the correct password.
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        # Use the same message for unknown users and wrong passwords so that
        # the login form does not disclose which usernames exist.
        invalid_message = "Invalid username or password."

        if user is None:
            return None, invalid_message

        if user["is_locked"]:
            return None, (
                "Account locked after 3 consecutive failed attempts. "
                "Ask the administrator to unlock it, or run: "
                "python app.py --unlock " + username
            )

        if not check_password_hash(user["password_hash"], password or ""):
            attempts = user["failed_attempts"] + 1
            locked = 1 if attempts >= MAX_FAILED_ATTEMPTS else 0
            conn.execute(
                "UPDATE users SET failed_attempts = ?, is_locked = ? WHERE id = ?",
                (attempts, locked, user["id"]),
            )
            if locked:
                return None, (
                    "Account locked after 3 consecutive failed attempts. "
                    "Ask the administrator to unlock it, or run: "
                    "python app.py --unlock " + username
                )
            remaining = MAX_FAILED_ATTEMPTS - attempts
            return None, f"{invalid_message} {remaining} attempt(s) remaining."

        # Successful sign-in clears previous failures.
        conn.execute(
            "UPDATE users SET failed_attempts = 0, is_locked = 0 WHERE id = ?",
            (user["id"],),
        )
        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
        }, None
    finally:
        conn.close()


def login_required(view_function):
    """Require an authenticated session for a route."""
    return role_required()(view_function)


def role_required(*allowed_roles):
    """Require an authenticated session whose role is in allowed_roles."""

    def decorator(view_function):
        @wraps(view_function)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please sign in to access that page.", "warning")
                return redirect(url_for("auth.login", next=request.path))

            if allowed_roles and session.get("role") not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("parking.dashboard"))

            return view_function(*args, **kwargs)

        return wrapped

    return decorator


def _safe_redirect_target(target):
    """Only allow same-site relative paths from the `next` parameter."""
    if not target or not isinstance(target, str):
        return None
    if not target.startswith("/") or target.startswith("//"):
        return None
    return target


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render the login form and process sign-in attempts."""
    if session.get("user_id"):
        return redirect(url_for("parking.dashboard"))

    next_target = _safe_redirect_target(
        request.form.get("next") or request.args.get("next")
    )

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user, error = authenticate_user(username, password)

        if error:
            flash(error, "danger")
            return render_template(
                "login.html",
                username=username,
                next_target=next_target or "",
            )

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['username'].title()}!", "success")
        return redirect(next_target or url_for("parking.dashboard"))

    return render_template("login.html", username="", next_target=next_target or "")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Destroy the session completely and return to the login page."""
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for("auth.login"))
