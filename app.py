"""
app.py
------
SmartPark Pro Flask application factory and entry point.

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

import argparse
import os
from datetime import timedelta

from flask import Flask, redirect, render_template, session, url_for

from auth import auth_bp
from database import init_db, unlock_user
from parking import parking_bp


def create_app():
    """Build and configure the Flask application."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SMARTPARK_SECRET_KEY", "smartpark-pro-dev-secret-key-2026"
    )
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

    init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(parking_bp)

    @app.route("/")
    def index():
        """Route visitors to the login page or to their role dashboard."""
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return redirect(url_for("parking.dashboard"))

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("error.html", code=404, message="Page not found"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        return (
            render_template(
                "error.html",
                code=500,
                message="Something went wrong. Please try again.",
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SmartPark Pro")
    parser.add_argument(
        "--unlock",
        metavar="USERNAME",
        help="Unlock a demo account locked after 3 failed logins",
    )
    parser.add_argument("--port", type=int, default=5000, help="Server port")
    args = parser.parse_args()

    if args.unlock:
        if unlock_user(args.unlock):
            print(f"Account '{args.unlock.lower()}' has been unlocked.")
        else:
            print(f"Unknown user: {args.unlock}")
    else:
        print("SmartPark Pro running at http://127.0.0.1:5000")
        app.run(host="127.0.0.1", port=args.port, debug=True)
