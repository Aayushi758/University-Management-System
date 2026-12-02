"""Main Flask application entry point for the University Registration System."""

from flask import Flask, render_template

from config import Config
from database.db import init_db
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.student_routes import student_bp


def create_app(db_path=None):
    """Application factory that configures Flask, initializes DB, and registers blueprints."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if db_path:
        app.config["DATABASE_PATH"] = db_path

    # Ensure database tables exist before handling requests
    init_db(app.config["DATABASE_PATH"])

    # Register modular Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("errors/404.html"), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
