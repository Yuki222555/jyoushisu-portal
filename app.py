import os
import sqlite3
from flask import Flask, render_template, jsonify
from sqlalchemy import event
from sqlalchemy.engine import Engine
from config import DevelopmentConfig, ProductionConfig
from extensions import db


# SQLiteのWALモードを有効化（複数ユーザーの同時アクセスに対応）
@event.listens_for(Engine, "connect")
def _set_sqlite_wal(dbapi_conn, _):
    if isinstance(dbapi_conn, sqlite3.Connection):
        dbapi_conn.execute("PRAGMA journal_mode=WAL")


def create_app(config_class=None):
    if config_class is None:
        config_class = (ProductionConfig if os.environ.get("FLASK_ENV") == "production"
                        else DevelopmentConfig)

    app = Flask(__name__)
    app.config.from_object(config_class)

    # instance/ ディレクトリを作成（SQLiteファイル置き場）
    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)

    db.init_app(app)

    # API Blueprint登録
    from api.board import board_bp
    from api.devices import devices_bp
    from api.inquiries import inquiries_bp
    from api.meetings import meetings_bp
    from api.smartphones import smartphones_bp

    app.register_blueprint(board_bp,       url_prefix="/api/board")
    app.register_blueprint(devices_bp,     url_prefix="/api/devices")
    app.register_blueprint(inquiries_bp,   url_prefix="/api/inquiries")
    app.register_blueprint(meetings_bp,    url_prefix="/api/meetings")
    app.register_blueprint(smartphones_bp, url_prefix="/api/smartphones")

    # エラーハンドラ
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error="not found"), 404

    @app.errorhandler(409)
    def conflict(e):
        return jsonify(error=str(e)), 409

    @app.route("/")
    def index():
        return render_template("index.html")

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=True)
