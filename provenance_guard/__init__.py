import os

from dotenv import load_dotenv
from flask import Flask

from provenance_guard.config import DEFAULT_DATABASE_NAME
from provenance_guard.db import close_db, init_db
from provenance_guard.extensions import limiter
from provenance_guard.routes.appeals import appeals_bp
from provenance_guard.routes.certificates import certificates_bp
from provenance_guard.routes.dashboard import dashboard_bp
from provenance_guard.routes.logs import logs_bp
from provenance_guard.routes.submissions import submissions_bp
from provenance_guard.routes.ui import ui_bp


def create_app(test_config=None):
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=os.path.join(app.instance_path, DEFAULT_DATABASE_NAME),
        GROQ_API_KEY=os.getenv("GROQ_API_KEY", ""),
    )

    if test_config:
        app.config.update(test_config)

    database_dir = os.path.dirname(app.config["DATABASE"])
    if database_dir:
        os.makedirs(database_dir, exist_ok=True)

    app.teardown_appcontext(close_db)
    limiter.init_app(app)
    app.extensions["provenance_guard_limiter"] = limiter

    with app.app_context():
        init_db()

    app.register_blueprint(submissions_bp)
    app.register_blueprint(appeals_bp)
    app.register_blueprint(certificates_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(ui_bp)
    app.register_blueprint(logs_bp)

    return app
