import os
import sqlite3
from flask import Flask, render_template, jsonify
from db import DB_PATH

# .env ファイルがあれば自動読み込み（python-dotenv 不要）
_env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(_env_path):
    with open(_env_path, encoding='utf-8') as _f:
        for _line in _f:
            _line = _line.strip()
            if not _line or _line.startswith('#') or '=' not in _line:
                continue
            _k, _, _v = _line.partition('=')
            os.environ.setdefault(_k.strip(), _v.strip())

_DDL = """
CREATE TABLE IF NOT EXISTS board_persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS board_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL REFERENCES board_persons(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    percent INTEGER DEFAULT 0,
    status TEXT DEFAULT '未着手',
    from_person TEXT DEFAULT '',
    note TEXT DEFAULT '',
    due_date TEXT DEFAULT '',
    priority TEXT DEFAULT 'なし',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS board_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL REFERENCES board_persons(id) ON DELETE CASCADE,
    date TEXT NOT NULL,
    task_name TEXT NOT NULL,
    hours REAL DEFAULT 1.0,
    done INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS board_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    color TEXT DEFAULT '#6b7280',
    sort_order INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS board_plan_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL REFERENCES board_persons(id) ON DELETE CASCADE,
    task_name TEXT NOT NULL,
    hours REAL DEFAULT 1.0,
    category TEXT DEFAULT '',
    start_time TEXT DEFAULT '',
    repeat_type TEXT NOT NULL DEFAULT 'daily',
    day_of_week INTEGER DEFAULT -1,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_no TEXT DEFAULT '',
    device_type TEXT DEFAULT '',
    maker TEXT DEFAULT '',
    model TEXT DEFAULT '',
    serial TEXT DEFAULT '',
    os TEXT DEFAULT '',
    cpu TEXT DEFAULT '',
    ram TEXT DEFAULT '',
    storage TEXT DEFAULT '',
    assigned_user TEXT DEFAULT '',
    location TEXT DEFAULT '',
    status TEXT DEFAULT '使用中',
    purchased_at TEXT DEFAULT '',
    warranty_until TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS setup_checklists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    item TEXT NOT NULL,
    done INTEGER DEFAULT 0,
    done_by TEXT DEFAULT '',
    done_at TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS smartphones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_no TEXT DEFAULT '',
    maker TEXT DEFAULT '',
    model TEXT DEFAULT '',
    assigned_user TEXT DEFAULT '',
    phone_number TEXT DEFAULT '',
    carrier TEXT DEFAULT '',
    sim_no TEXT DEFAULT '',
    status TEXT DEFAULT '使用中',
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    requester TEXT DEFAULT '',
    assignee TEXT DEFAULT '',
    status TEXT DEFAULT '未対応',
    priority TEXT DEFAULT '中',
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime')),
    resolved_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS meeting_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    date TEXT DEFAULT '',
    attendees TEXT DEFAULT '',
    content TEXT DEFAULT '',
    decisions TEXT DEFAULT '',
    action_items TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_columns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    color TEXT DEFAULT '#6b7280',
    sort_order INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS kb_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    column_id INTEGER REFERENCES kb_columns(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    assignee TEXT DEFAULT '',
    due_date TEXT DEFAULT '',
    label_text TEXT DEFAULT '',
    label_color TEXT DEFAULT '',
    cover_color TEXT DEFAULT '',
    archived INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES kb_tasks(id) ON DELETE CASCADE,
    author TEXT DEFAULT '',
    content TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_labels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT DEFAULT '',
    color TEXT DEFAULT '#6b7280',
    sort_order INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS kb_task_labels (
    task_id INTEGER NOT NULL REFERENCES kb_tasks(id) ON DELETE CASCADE,
    label_id INTEGER NOT NULL REFERENCES kb_labels(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, label_id)
);
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    color TEXT DEFAULT '#1878c8',
    status TEXT DEFAULT '進行中',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS project_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    assignee TEXT DEFAULT '',
    status TEXT DEFAULT 'やること',
    due_date TEXT DEFAULT '',
    priority TEXT DEFAULT '中',
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS project_task_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES project_tasks(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    author TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_checklists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES kb_tasks(id) ON DELETE CASCADE,
    title TEXT DEFAULT 'チェックリスト',
    collapsed INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_checklist_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    checklist_id INTEGER NOT NULL REFERENCES kb_checklists(id) ON DELETE CASCADE,
    text TEXT NOT NULL DEFAULT '',
    done INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS kb_attachments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES kb_tasks(id) ON DELETE CASCADE,
    filename TEXT DEFAULT '',
    url TEXT DEFAULT '',
    display_text TEXT DEFAULT '',
    file_type TEXT DEFAULT 'link',
    file_size INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS annual_flow_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL DEFAULT 'regular',
    category TEXT DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    detail TEXT DEFAULT '',
    person TEXT DEFAULT '',
    freq TEXT DEFAULT '',
    start_month INTEGER DEFAULT 0,
    end_month INTEGER DEFAULT 0,
    status TEXT DEFAULT '未',
    color TEXT DEFAULT '#6b7280',
    memo TEXT DEFAULT '',
    link TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS manual_pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    page_key TEXT NOT NULL UNIQUE,
    data_json TEXT NOT NULL,
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role TEXT DEFAULT 'user',
    avatar_color TEXT DEFAULT '#1878c8',
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS setup_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL DEFAULT '一般',
    item_name TEXT NOT NULL,
    value TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0,
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
"""


def _init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.commit()
    conn.executescript(_DDL)
    for sql in [
        "ALTER TABLE inquiries ADD COLUMN category TEXT DEFAULT '依頼系'",
        "ALTER TABLE inquiries ADD COLUMN subcategory TEXT DEFAULT 'その他依頼'",
        "ALTER TABLE inquiries ADD COLUMN solution TEXT DEFAULT ''",
        "ALTER TABLE inquiries ADD COLUMN faq INTEGER DEFAULT 0",
        "ALTER TABLE project_tasks ADD COLUMN tags TEXT DEFAULT ''",
        "ALTER TABLE kb_tasks ADD COLUMN start_date TEXT DEFAULT ''",
        "ALTER TABLE kb_tasks ADD COLUMN due_time TEXT DEFAULT ''",
        "ALTER TABLE kb_tasks ADD COLUMN repeat_rule TEXT DEFAULT '送信しない'",
        "ALTER TABLE kb_tasks ADD COLUMN reminder TEXT DEFAULT ''",
        "ALTER TABLE board_plans ADD COLUMN actual_hours REAL DEFAULT NULL",
        "ALTER TABLE board_plans ADD COLUMN category TEXT DEFAULT ''",
        "ALTER TABLE board_plans ADD COLUMN start_time TEXT DEFAULT ''",
        "ALTER TABLE board_plans ADD COLUMN template_id INTEGER DEFAULT NULL",
        "ALTER TABLE kb_tasks ADD COLUMN created_by INTEGER DEFAULT NULL",
        "ALTER TABLE users ADD COLUMN notif_read_at TEXT DEFAULT NULL",
    ]:
        try:
            conn.execute(sql)
        except Exception:
            pass
    # Seed default board categories if empty
    if not conn.execute("SELECT 1 FROM board_categories LIMIT 1").fetchone():
        cat_defaults = [
            ('サポート', '#1878c8', 0), ('システム変更', '#c97010', 10),
            ('セットアップ', '#1a9444', 20), ('障害対応', '#c43030', 30),
            ('ネットワーク管理', '#0e7a9e', 40), ('セキュリティ対応', '#7a3ea8', 50),
            ('ベンダー対応', '#1a7a7a', 60), ('社内教育', '#a89010', 70),
            ('その他', '#6b7280', 80),
        ]
        for name, color, order in cat_defaults:
            conn.execute("INSERT INTO board_categories (name, color, sort_order) VALUES (?,?,?)",
                         (name, color, order))
    # Seed default admin user if no users
    if not conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        conn.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
            ("システム管理者", "admin@company.co.jp", "sys5100", "admin")
        )
    # Seed default kanban columns if empty
    if not conn.execute("SELECT 1 FROM kb_columns LIMIT 1").fetchone():
        defaults = [('未着手', '#6b7280', 0), ('進行中', '#1878c8', 10),
                    ('依頼中', '#c97010', 20), ('保留', '#9a7200', 30), ('完了', '#1a9444', 40)]
        for name, color, order in defaults:
            conn.execute("INSERT INTO kb_columns (name, color, sort_order) VALUES (?,?,?)",
                         (name, color, order))
    # Seed default labels if empty
    if not conn.execute("SELECT 1 FROM kb_labels LIMIT 1").fetchone():
        label_defaults = [
            ('', '#1a9444', 0), ('', '#c97010', 10), ('', '#b83030', 20),
            ('', '#1878c8', 30), ('', '#7c3aed', 40), ('', '#9a7200', 50),
            ('', '#6b7280', 60), ('FAQ', '#b83030', 70),
        ]
        for name, color, order in label_defaults:
            conn.execute("INSERT INTO kb_labels (name, color, sort_order) VALUES (?,?,?)",
                         (name, color, order))
    # Seed annual flow items if empty
    if not conn.execute("SELECT 1 FROM annual_flow_items LIMIT 1").fetchone():
        af_seed = [
            ('regular', '年間行事・社内教育', '社内教育', 'セキュリティ定期研修（全体）', 'オンライン講座', '年1回+α', 0, 0, '未', '#3b82f6', '追加開催は横井が対応', '', 10),
            ('regular', '入退社管理', 'アカウント管理', 'LANSCOPEインストール・削除', '情報システム課', '入退社時', 0, 0, '未', '#10b981', '', '', 20),
            ('regular', '入退社管理', 'アカウント管理', 'メールアカウント作成・削除', '情報システム課', '入退社時', 0, 0, '未', '#10b981', '', '', 30),
            ('regular', '入退社管理', '機器管理', 'PCレンタル手配・初期設定', '情報システム課', '増員時', 0, 0, '未', '#f59e0b', '', '', 40),
            ('regular', '社内OAサポート', 'wawaOffice', '既存機能のメンテナンス・質問対応', '情報システム課', '適宜', 0, 0, '未', '#8b5cf6', '', '', 50),
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'PC管理台帳メンテナンス', '情報システム課', '適宜', 0, 0, '未', '#6b7280', '', '', 60),
            ('improve', 'IT整備', 'IT監査対応', 'IT環境調査書定期更新（年2回）', '横井', '', 0, 3, '未', '#3b82f6', 'かがやき監査法人', '', 10),
            ('improve', 'インフラ整備', 'SharePoint整備', 'フォルダ権限の見直し・整理', '情報システム課', '', 1, 5, '未', '#f59e0b', '', '', 20),
            ('improve', 'セキュリティ', 'セキュリティ規程の見直し', '社内セキュリティポリシーの更新', '丹羽・横井', '', 5, 8, '未', '#ef4444', 'M&A管理表を基準に', '', 30),
            ('improve', '業務改善', 'AiiPo機能改善', '仕様変更・追加要件の対応', '情報システム課', '', 0, 11, '未', '#8b5cf6', '随時対応', '', 40),
            ('improve', '業務効率化', 'マニュアル整備', '各種マニュアルの作成・NAVIサイト掲載', '情報システム課', '', 2, 7, '未', '#10b981', 'NAVIサイトに掲載予定', '', 50),
        ]
        for row in af_seed:
            conn.execute(
                "INSERT INTO annual_flow_items"
                " (type, category, content, detail, person, freq,"
                "  start_month, end_month, status, color, memo, link, sort_order)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                row
            )
    # Seed setup config if empty
    if not conn.execute("SELECT 1 FROM setup_config LIMIT 1").fetchone():
        seed_cfg = [
            ('Windows', 'ユーザーPW', 'nakayama5100', 'Ctrl+Alt+Delete → パスワードの変更', 10),
            ('Windows', '管理者PW', '2!qaZxc', '管理者アカウントのパスワード', 20),
            ('Wi-Fi', 'SSID（2.4GHz）', 'aterm-722f7f-g', '先に「-g」に接続してから「-a」へ', 30),
            ('Wi-Fi', 'SSID（5GHz）', 'aterm-722f7f-a', '最終的にこちらを使用', 40),
            ('Wi-Fi', 'パスワード', '47814a1f6ff22a', '-g / -a 共通', 50),
            ('メール設定', '受信サーバー', 'pop.nakayamafudousan.co.jp', 'POP3', 60),
            ('メール設定', '送信サーバー', 'mail.nakayamafudousan.co.jp', 'SMTP（info@は smtp.nakayamafudousan.co.jp）', 70),
            ('メール設定', '受信ポート', '110', 'SSLなし', 80),
            ('メール設定', '送信ポート', '587', '暗号化なし', 90),
            ('Zenlogic', 'URL', 'https://my.zenlogic.jp/', 'メールアカウント管理', 100),
            ('Zenlogic', 'ID', 'new_nakayama', '', 110),
            ('Zenlogic', 'PW', 'w94eUz', '', 120),
            ('セキュリティソフト', 'ソースネクスト URL', 'https://www.sourcenext.com/', '', 130),
            ('セキュリティソフト', 'ソースネクスト ID', 'pc@nakayamafudousan.co.jp', '', 140),
            ('セキュリティソフト', 'ソースネクスト PW', 'ko5100ss', '⚠ ブラウザに保存しない', 150),
            ('LANSCOPE', 'URL', '', '要確認', 160),
            ('LANSCOPE', 'ID', 'kikaku@nakayamafudousan.co.jp', '', 170),
            ('LANSCOPE', 'PW', 'NakayamA5100', '', 180),
            ('複合機', '1F 複合機 IP', '', '要確認', 190),
            ('複合機', '2F 複合機 IP', '', '要確認', 200),
            ('複合機', '8F Brother IP', '192.168.11.133', 'MFC-J7500CDW', 210),
            ('複合機', '管理者ログインID', 'admin', '', 220),
            ('複合機', '管理者PW', '（空欄）', 'パスワードなし', 230),
            ('業務サイト', 'WaWa URL', '', '要確認', 240),
            ('業務サイト', 'aiipo URL', '', '要確認', 250),
            ('業務サイト', 'freee URL', 'https://app.freee.co.jp/', '', 260),
            ('業務サイト', 'LINE WORKS', 'https://line.worksmobile.com/jp/download/', 'ダウンロードURL', 270),
            ('その他', 'NX Technologies URL', 'https://nxtechnologies.jp', 'Node導入', 280),
        ]
        for cat, name, val, notes, order in seed_cfg:
            conn.execute(
                "INSERT INTO setup_config (category, item_name, value, notes, sort_order)"
                " VALUES (?,?,?,?,?)",
                (cat, name, val, notes, order)
            )
    # Migrate old single-label tasks to kb_task_labels
    tasks_with_labels = conn.execute(
        "SELECT id, label_color, label_text FROM kb_tasks WHERE label_color != '' AND label_color IS NOT NULL"
    ).fetchall()
    for t in tasks_with_labels:
        already = conn.execute("SELECT 1 FROM kb_task_labels WHERE task_id=?", (t['id'],)).fetchone()
        if already:
            continue
        existing_label = conn.execute(
            "SELECT id FROM kb_labels WHERE color=? AND name=?", (t['label_color'], t['label_text'] or '')
        ).fetchone()
        if existing_label:
            lid = existing_label['id']
        else:
            cur = conn.execute(
                "INSERT INTO kb_labels (name, color, sort_order) VALUES (?,?,?)",
                (t['label_text'] or '', t['label_color'], 999)
            )
            lid = cur.lastrowid
        conn.execute("INSERT OR IGNORE INTO kb_task_labels (task_id, label_id) VALUES (?,?)", (t['id'], lid))
    conn.commit()
    conn.close()


def create_app():
    _init_db()
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'it-portal-dev-key')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    from api.board import board_bp
    from api.devices import devices_bp
    from api.inquiries import inquiries_bp
    from api.meetings import meetings_bp
    from api.smartphones import smartphones_bp
    from api.projects import projects_bp
    from api.kanban import kanban_bp
    from api.auth import auth_bp
    from api.users import users_bp
    from api.setup_config import setup_config_bp
    from api.manuals import manuals_bp
    from api.lineworks import lw_bp
    from api.annual_flow import annual_flow_bp

    app.register_blueprint(board_bp,        url_prefix="/api/board")
    app.register_blueprint(devices_bp,      url_prefix="/api/devices")
    app.register_blueprint(inquiries_bp,    url_prefix="/api/inquiries")
    app.register_blueprint(meetings_bp,     url_prefix="/api/meetings")
    app.register_blueprint(smartphones_bp,  url_prefix="/api/smartphones")
    app.register_blueprint(projects_bp,     url_prefix="/api/projects")
    app.register_blueprint(kanban_bp,       url_prefix="/api/kb")
    app.register_blueprint(auth_bp,         url_prefix="/api/auth")
    app.register_blueprint(users_bp,        url_prefix="/api/users")
    app.register_blueprint(setup_config_bp, url_prefix="/api/setup-config")
    app.register_blueprint(manuals_bp,      url_prefix="/api/manuals")
    app.register_blueprint(lw_bp,           url_prefix="/api/lw")
    app.register_blueprint(annual_flow_bp,  url_prefix="/api/annual-flow")

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error="not found"), 404

    @app.route("/")
    def index():
        return render_template("index.html")

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=True)
