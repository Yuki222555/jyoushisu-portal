import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "it-portal-dev-key-change-in-prod")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # SQLite（デフォルト）─ 将来SQL Serverへ移行する際はここを変えるだけ
    SQLALCHEMY_DATABASE_URI = (
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'portal.db')}"
    )


class ProductionConfig(Config):
    DEBUG = False


class DevelopmentConfig(Config):
    DEBUG = True


# ── SQL Server移行時はこちらを使用 ────────────────────────────────────────
# class SqlServerConfig(Config):
#     SQLALCHEMY_DATABASE_URI = (
#         "mssql+pyodbc://{user}:{pw}@{host}/{db}"
#         "?driver=ODBC+Driver+17+for+SQL+Server"
#     ).format(
#         user=os.environ["DB_USER"],
#         pw=os.environ["DB_PASS"],
#         host=os.environ["DB_HOST"],
#         db=os.environ["DB_NAME"],
#     )
