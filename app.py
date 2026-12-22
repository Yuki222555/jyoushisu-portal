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
CREATE TABLE IF NOT EXISTS license_software (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    total_count INTEGER DEFAULT 0,
    color TEXT DEFAULT '#6b7280',
    renewal_date TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS license_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    software_id INTEGER NOT NULL,
    employee_name TEXT NOT NULL,
    email TEXT DEFAULT '',
    department TEXT DEFAULT '',
    assigned_date TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    updated_at TEXT DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (software_id) REFERENCES license_software(id)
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
        "ALTER TABLE license_assignments ADD COLUMN email TEXT DEFAULT ''",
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
    # Seed annual flow items (re-seed if sparse initial data)
    _af_count = conn.execute("SELECT COUNT(*) FROM annual_flow_items").fetchone()[0]
    if _af_count < 25:
        conn.execute("DELETE FROM annual_flow_items")
        af_seed = [
            # ===== 定常業務 =====
            # 年間行事・社内教育
            ('regular', '年間行事・社内教育', '社内教育', 'セキュリティ定期研修（全体）', 'オンライン講座', '年1回+α', 0, 11, '未', '#3b82f6', '', '', 10),
            ('regular', '年間行事・社内教育', '社内教育', '入社時システム・セキュリティレクチャー', '丹羽、横井', '適宜', 0, 11, '未', '#3b82f6', '', '', 20),
            ('regular', '年間行事・社内教育', 'IT監査（かがやき監査法人）', 'IT環境調査書定期更新（年2回）', '横井', '7月・12月', 3, 8, '未', '#3b82f6', 'かがやき監査法人', '', 30),
            # 入退社管理 / アカウント管理
            ('regular', '入退社管理', 'アカウント管理', 'LANSCOPEインストール・削除', '情報システム課', '入退社時', 0, 11, '未', '#10b981', '', '', 100),
            ('regular', '入退社管理', 'アカウント管理', 'メールアカウント作成・削除', '情報システム課', '入退社時', 0, 11, '未', '#10b981', '', '', 110),
            ('regular', '入退社管理', 'アカウント管理', '従業者証明書更新', '人事総務部', '8月', 4, 4, '未', '#10b981', '', '', 120),
            ('regular', '入退社管理', 'アカウント管理', '異動に伴う権限管理', '人事総務部・情報システム課', '異動時', 0, 11, '未', '#10b981', '', '', 130),
            ('regular', '入退社管理', 'アカウント管理', 'wawa名簿更新', '人事総務部', '異動時', 0, 11, '未', '#10b981', '', '', 140),
            # 入退社管理 / 機器管理
            ('regular', '入退社管理', '機器管理', 'PCレンタル手配・初期設定', '情報システム課', '増員時', 0, 11, '未', '#10b981', '', '', 150),
            ('regular', '入退社管理', '機器管理', '退社者PC回収・データ確認・初期化', '情報システム課', '入退社時', 0, 11, '未', '#10b981', '', '', 160),
            ('regular', '入退社管理', '機器管理', 'スマホ初期設定', '情報システム課', '入退社時', 0, 11, '未', '#10b981', '', '', 170),
            ('regular', '入退社管理', '機器管理', '退社者スマホ回収・初期化', '情報システム課', '入退社時', 0, 11, '未', '#10b981', '', '', 180),
            # 人事組織変更対応
            ('regular', '人事組織変更対応', '組織変更対応', '異動に伴う権限管理', '情報システム課', '異動時', 0, 11, '未', '#06b6d4', '', '', 200),
            ('regular', '人事組織変更対応', '組織変更対応', 'LINEWORKS組織調整', '人事総務部', '組織変更時', 0, 11, '未', '#06b6d4', '', '', 210),
            ('regular', '人事組織変更対応', '異動時作業', 'wawaOffice名簿対応', '人事総務部', '入退社・異動時', 0, 11, '未', '#06b6d4', '', '', 220),
            ('regular', '人事組織変更対応', '異動時作業', 'lineworks部署変更', '人事総務部', '入退社・異動時', 0, 11, '未', '#06b6d4', '', '', 230),
            # 社内OAサポート / wawaOffice
            ('regular', '社内OAサポート', 'wawaOffice', '既存機能のメンテナンス', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 300),
            ('regular', '社内OAサポート', 'wawaOffice', '軽度な見直し・変更依頼対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 310),
            ('regular', '社内OAサポート', 'wawaOffice', '規約メンテナンス', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 320),
            ('regular', '社内OAサポート', 'wawaOffice', '質問対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 330),
            # 社内OAサポート / PC・OA機器管理
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'PC管理台帳メンテナンス', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 350),
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'OA回りの依頼・質問対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 360),
            ('regular', '社内OAサポート', 'PC・OA機器管理', '日々の持出申請対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 370),
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'PC交換対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 380),
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'PC・OA機器の在庫管理（台帳棚卸）', '情報システム課', '随時', 0, 11, '未', '#8b5cf6', '', '', 390),
            ('regular', '社内OAサポート', 'PC・OA機器管理', 'PC・OA機器廃棄', '情報システム課', '年2回', 0, 11, '未', '#8b5cf6', '', '', 400),
            # 社内OAサポート / その他社内サポート
            ('regular', '社内OAサポート', 'その他社内サポート', 'ネットワークトラブル対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 420),
            ('regular', '社内OAサポート', 'その他社内サポート', '複合機・スキャナ不具合対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 430),
            ('regular', '社内OAサポート', 'その他社内サポート', 'PC・スマホ等端末故障対応', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 440),
            ('regular', '社内OAサポート', 'その他社内サポート', 'wawa規約更新', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 445),
            ('regular', '社内OAサポート', 'その他社内サポート', '名刺作成', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 450),
            ('regular', '社内OAサポート', 'その他社内サポート', 'アンケート作成・集計', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 460),
            ('regular', '社内OAサポート', 'その他社内サポート', '月次報告書・歩合計算表等メンテ', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 470),
            ('regular', '社内OAサポート', 'その他社内サポート', '買取計画書メンテ', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 475),
            ('regular', '社内OAサポート', 'その他社内サポート', 'Sharepoint利用サポート', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 480),
            ('regular', '社内OAサポート', 'その他社内サポート', '全社AIアカウント管理（GPT・Claude・Gemini等）', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 490),
            ('regular', '社内OAサポート', 'その他社内サポート', '利用マニュアル作成・展開', '情報システム課', '適宜', 0, 11, '未', '#8b5cf6', '', '', 500),
            # 社内OAサポート / アカウント管理
            ('regular', '社内OAサポート', 'アカウント管理', 'wawaOfficeユーザ追加・削除', '人事総務部', '入退社時', 0, 11, '未', '#8b5cf6', '', '', 550),
            ('regular', '社内OAサポート', 'アカウント管理', 'lineworksユーザ追加・削除', '人事総務部', '入退社時', 0, 11, '未', '#8b5cf6', '', '', 560),
            ('regular', '社内OAサポート', 'アカウント管理', 'いえらぶユーザ追加・削除', '情報システム課', '入退社時', 0, 11, '未', '#8b5cf6', '', '', 565),
            ('regular', '社内OAサポート', 'アカウント管理', 'Microsoft365ユーザ追加・削除', '情報システム課', '入退社時', 0, 11, '未', '#8b5cf6', '', '', 570),
            ('regular', '社内OAサポート', 'アカウント管理', 'その他システムユーザ追加・削除', '各部門担当者', '入退社時', 0, 11, '未', '#8b5cf6', '', '', 580),
            # E.セキュリティ強化 / ログ監視
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'ファイルサーバーログ取得', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 600),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'メールログ取得', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 610),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'PCログ取得', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 620),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'スマホ位置情報取得', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 630),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'ネットワークログ監視', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 640),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', 'スマートフォン音声録音ログ取得・文字起こし', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 650),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', '社内規定ダウンロード履歴取得', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 660),
            ('regular', 'E.セキュリティ強化', 'ログ監視・運用点検', '入退室ログ取得', '人事総務部', '随時', 0, 11, '未', '#ef4444', '', '', 670),
            # E.セキュリティ強化 / データ持ち出し管理
            ('regular', 'E.セキュリティ強化', 'データ持ち出し管理（PC）', 'USB等のアクセス制限調査', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 700),
            ('regular', 'E.セキュリティ強化', 'データ持ち出し管理（PC）', '端末持ち出し管理', '情報システム課', '随時', 0, 11, '未', '#ef4444', '', '', 710),
            # D.業務効率化
            ('regular', 'D.業務効率化', '社内イントラ整備', 'ZOOMアカウント管理', '情報システム課', '随時', 0, 11, '未', '#f59e0b', '', '', 800),
            ('regular', 'D.業務効率化', '社内コミュニケーションツール', 'LINEWORKSを利用した施設予約管理', '情報システム課', '随時', 0, 11, '未', '#f59e0b', '', '', 810),
            ('regular', 'D.業務効率化', '社内コミュニケーションツール', '社内メンバー有給カレンダー', '人事総務部', '随時', 0, 11, '未', '#f59e0b', '', '', 820),
            # ガバナンス / JSOX対応
            ('regular', 'ガバナンス', 'JSOX対応', 'IT全般統制', '横井', '随時', 0, 11, '未', '#64748b', '', '', 900),
            ('regular', 'ガバナンス', 'JSOX対応', '全社ソフトウェア一覧表の作成', '横井', '随時', 0, 11, '未', '#64748b', '', '', 910),
            ('regular', 'ガバナンス', 'JSOX対応', '障害対策記録簿', '横井', '随時', 0, 11, '未', '#64748b', '', '', 920),
            ('regular', 'ガバナンス', 'JSOX対応', 'システム変更依頼書の整備（wawa）', '情報システム課', '随時', 0, 11, '未', '#64748b', '', '', 930),
            ('regular', 'ガバナンス', 'JSOX対応', '中長期計画', '管理本部長・情報システム課長', '期末', 0, 11, '未', '#64748b', '', '', 940),
            ('regular', 'ガバナンス', 'JSOX対応', '情報システム規約の調整・整備', '情報システム課', '随時', 0, 11, '未', '#64748b', '', '', 950),
            ('regular', 'ガバナンス', '内部監査', '監査項目回答', '横井', '年2回', 3, 8, '未', '#64748b', 'かがやき監査法人', '', 960),
            ('regular', 'ガバナンス', '経営会議', '資料準備・参加・議事録作成', '横井', '月1回', 0, 11, '未', '#64748b', '', '', 970),
            # その他
            ('regular', 'その他', 'サーバ管理', 'サーバ管理（社内サーバー）', '情報システム課', '適宜', 0, 11, '未', '#84cc16', '', '', 1000),
            ('regular', 'その他', 'サーバ管理', 'ミロククラウドサーバ管理', '財務経理部長', '月1回', 0, 11, '未', '#84cc16', '', '', 1010),
            # ===== 改善業務・スポット対応 =====
            # 不動産DX / aiipo
            ('improve', '不動産DX', 'aiipo', '設定作業', 'Valleyin・情報システム課', '7月', 1, 3, '対応中', '#8b5cf6', '', '', 10),
            ('improve', '不動産DX', 'aiipo', 'データ移行（17期継続）', '情報システム課・経営企画室', '17期継続', 0, 11, '未', '#8b5cf6', '', '', 20),
            ('improve', '不動産DX', 'aiipo二次開発', '追加開発事項対応', 'Valleyin・情報システム課', '随時', 0, 11, '未', '#8b5cf6', '', '', 30),
            # AI活用
            ('improve', 'AI活用', 'AI全社教育', '全社教育（2期生以降継続）', 'DXPJ', '継続', 0, 11, '対応中', '#8b5cf6', '', '', 100),
            ('improve', 'AI活用', 'AI導入・活用', '文字起こしPCへのデータ自動読み込み', '古庄・山田', '17期継続', 0, 11, '未', '#8b5cf6', '', '', 110),
            ('improve', 'AI活用', 'AI導入・活用', '営業データ分析・改善試行', 'GPTチーム', '1月', 0, 9, '未', '#8b5cf6', '', '', 120),
            ('improve', 'AI活用', 'AI導入・活用', 'AI総務試行', '横井・古庄', '1月', 0, 9, '対応中', '#8b5cf6', 'テスト開始済み', '', 130),
            ('improve', 'AI活用', 'AI導入・活用', '新卒マニュアル作成試行', 'GPTチーム', '17期継続', 0, 11, '未', '#8b5cf6', '', '', 140),
            # 情報セキュリティ（済）
            ('improve', '情報セキュリティ', '共用サーバリプレイス', 'リプレイス先選定・契約', '横井', '3月', 11, 11, '済', '#ef4444', '', '', 200),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', '既存データの整理', '横井・各部署', '4月', 0, 0, '済', '#ef4444', '', '', 210),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', '新フォルダへの移行・並行稼働', '横井', '4月', 0, 1, '済', '#ef4444', '', '', 220),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', '旧サーバ廃止（共有サーバー）', '横井', '5月', 0, 1, '済', '#ef4444', '', '', 225),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', 'Officeインストール入替（約50台）', '横井・奥村・鈴木', '4月', 0, 1, '済', '#ef4444', '', '', 227),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', 'ZOOMからTeamsへの乗り換え', '横井・古庄', '8月', 0, 4, '済', '#ef4444', '', '', 230),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', '動作安定化・マニュアル作成', '横井', '10月', 0, 6, '済', '#ef4444', '', '', 240),
            ('improve', '情報セキュリティ', '共用サーバリプレイス', 'メール送信制限サービス調査', '横井', '12月', 0, 8, '済', '#ef4444', '', '', 250),
            # 情報セキュリティ（未）
            ('improve', '情報セキュリティ', 'メールサーバリプレイス', 'メールサーバリプレイス', '横井', '来期', 0, 11, '未', '#ef4444', '', '', 300),
            ('improve', '情報セキュリティ', 'メールサーバリプレイス', '旧サーバの廃止（メールサーバー）', '横井', '来期', 7, 11, '未', '#ef4444', '', '', 310),
            # 業務改善（済）
            ('improve', '業務改善', '部署内業務マニュアル整備', '入退社異動時マニュアル', '福島', '7月', 0, 3, '済', '#10b981', '', '', 400),
            ('improve', '業務改善', '部署内業務マニュアル整備', '会社ロゴ・東証ロゴ使用マニュアル', '福島', '7月', 0, 3, '済', '#10b981', '', '', 405),
            ('improve', '業務改善', '部署内業務マニュアル整備', '印刷物発注マニュアル', '福島', '7月', 0, 3, '済', '#10b981', '', '', 407),
            ('improve', '業務改善', '部署内業務マニュアル整備', '稟議・支払申請マニュアル', '福島', '7月', 0, 3, '済', '#10b981', '', '', 408),
            ('improve', '業務改善', '部署内業務マニュアル整備', 'WPバックアップマニュアル', '福島', '7月', 0, 3, '済', '#10b981', '', '', 409),
            ('improve', '業務改善', '部署内業務マニュアル整備', 'PC・スマホ設定マニュアル整備', '奥村・横井', '7月', 0, 3, '済', '#10b981', '', '', 410),
            ('improve', '業務改善', '部署内業務マニュアル整備', 'LIMEX名刺発注マニュアル', '福島', '10月', 0, 6, '済', '#10b981', '', '', 420),
            ('improve', '業務改善', '部署内業務マニュアル整備', '従業者証明書作成マニュアル', '福島', '11月', 0, 7, '済', '#10b981', '', '', 430),
            ('improve', '業務改善', 'コンプライアンス遵守', '退社時のPCバックアップルール強化', '横井・奥村', '', 0, 3, '済', '#10b981', '', '', 440),
            ('improve', '業務改善', 'コンプライアンス遵守', '退社者PCデータ確認とクリーンアップ', '奥村・横井', '入退社時', 0, 11, '済', '#10b981', '', '', 450),
            ('improve', '業務改善', 'コンプライアンス遵守', 'PC廃棄時ルール策定', '奥村・横井', '', 0, 3, '済', '#10b981', '', '', 460),
            ('improve', '業務改善', '電子承認システム改善', '出張費申請の電子フロー化', '横井・鈴木', '8月', 0, 4, '済', '#10b981', '', '', 470),
            ('improve', '業務改善', '電子承認システム改善', '出張費申請の調整', '横井', '10月', 4, 6, '済', '#10b981', '', '', 475),
            ('improve', '業務改善', '電子承認システム改善', 'マニュアル掲示版作成', '古庄', '10月', 4, 6, '済', '#10b981', '', '', 478),
            ('improve', '業務改善', '投資計画', '下期投資計画の見直し', '横井', '12月', 0, 8, '済', '#10b981', '', '', 480),
            # 業務改善（未）
            ('improve', '業務改善', '電子承認システム改善', '交際費申請における経理システム連携', '安田', '随時', 0, 11, '未', '#10b981', '', '', 500),
            ('improve', '業務改善', '電子承認システム改善', '立替経費の電子フロー化', 'DXPJ', '保留', 0, 11, '未', '#10b981', '保留中', '', 510),
            ('improve', '業務改善', '投資計画', 'デザイン人材の確保（Webディレクター・IT）', '福島', '今期', 0, 11, '未', '#10b981', '', '', 520),
            ('improve', '業務改善', '投資計画', 'OAサポート人材の確保', '眞野・落合・横井', '今期', 0, 11, '未', '#10b981', '', '', 530),
            ('improve', '業務改善', '投資計画', '全体コンサル人材確保', '眞野・落合・横井', '今期', 0, 11, '未', '#10b981', '', '', 540),
            ('improve', '業務改善', '投資計画', 'データ入力人材採用', '落合・眞野・横井', '', 0, 11, '済', '#10b981', '', '', 545),
        ]
        for row in af_seed:
            conn.execute(
                "INSERT INTO annual_flow_items"
                " (type, category, content, detail, person, freq,"
                "  start_month, end_month, status, color, memo, link, sort_order)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                row
            )
    # Seed license software if empty
    if not conn.execute("SELECT 1 FROM license_software LIMIT 1").fetchone():
        for _swname, _swtotal, _swcolor, _swsort in [
            ('ウイルスバスター', 20, '#3b82f6', 10),
            ('Lanscope', 50, '#10b981', 20),
            ('Microsoft 365', 97, '#8b5cf6', 30),
        ]:
            conn.execute(
                "INSERT INTO license_software (name, total_count, color, sort_order) VALUES (?,?,?,?)",
                (_swname, _swtotal, _swcolor, _swsort)
            )
    else:
        conn.execute(
            "UPDATE license_software SET total_count=97 WHERE name='Microsoft 365' AND total_count<97"
        )
    # Seed license assignments from initial M365 user list if empty
    if not conn.execute("SELECT 1 FROM license_assignments LIMIT 1").fetchone():
        _m365 = conn.execute(
            "SELECT id FROM license_software WHERE name='Microsoft 365' LIMIT 1"
        ).fetchone()
        if _m365:
            _m365id = _m365[0]
            _lc_users = [
                ('admin 2','admin2@nf5100.onmicrosoft.com','2025-08-22'),
                ('asai','asai_voyager-web.com#EXT#@nf5100.onmicrosoft.com','2026-04-10'),
                ('インターン アカウント','Intern@nf5100.onmicrosoft.com','2026-11-17'),
                ('nakayamafudousan5100','nakayamafudousan5100_gmail.com#EXT#@nf5100.onmicrosoft.com','2025-08-29'),
                ('nakayamofudousan.line','nakayamofudousan.line_gmail.com#EXT#@nf5100.onmicrosoft.com','2025-08-22'),
                ('NPC 1','npc.01@nf5100.onmicrosoft.com','2024-07-22'),
                ('NPC 2','npc.02@nf5100.onmicrosoft.com','2024-07-22'),
                ('NPC 3','npc.03@nf5100.onmicrosoft.com','2024-07-22'),
                ('NPC 4','npc.04@nf5100.onmicrosoft.com','2024-07-22'),
                ('recordingdata.server','recordingdata.server_gmail.com#EXT#@nf5100.onmicrosoft.com','2025-08-22'),
                ('yaza','yaza_crestworksllc.com#EXT#@nf5100.onmicrosoft.com','2026-04-10'),
                ('オリベイラ レビ','revi@nf5100.onmicrosoft.com','2024-03-28'),
                ('管理 システム','admin@nf5100.onmicrosoft.com','2024-03-27'),
                ('耕一 中山','k.nakayama@nf5100.onmicrosoft.com','2024-03-27'),
                ('恭伺 中川','k.nakagawa@nf5100.onmicrosoft.com','2024-03-27'),
                ('暁友 中野','a.nakano@nf5100.onmicrosoft.com','2024-03-27'),
                ('井上 香乃','k.inoue@nf5100.onmicrosoft.com','2026-06-24'),
                ('菜莉亜 今村','n.imamura@nf5100.onmicrosoft.com','2024-05-09'),
                ('今枝 利夫','t.imaeda@nf5100.onmicrosoft.com','2026-07-28'),
                ('仙田 尚宏','n.senda@nf5100.onmicrosoft.com','2025-10-29'),
                ('伊藤 典子','n.ito@nf5100.onmicrosoft.com','2026-05-14'),
                ('伊藤 遥人','h.ito@nf5100.onmicrosoft.com','2026-09-11'),
                ('明代 伊藤','a.ito@nf5100.onmicrosoft.com','2024-03-27'),
                ('住田 拓也','t.sumida@nf5100.onmicrosoft.com','2026-07-08'),
                ('佐山 湊十','m.sayama@nf5100.onmicrosoft.com','2026-01-12'),
                ('佐野 和大','k.sano@nf5100.onmicrosoft.com','2024-05-09'),
                ('前川 紗也加','s.maegawa@nf5100.onmicrosoft.com','2025-07-14'),
                ('恭子 前川','k.maekawa@nf5100.onmicrosoft.com','2024-03-27'),
                ('前田 武乃','t.maeda@nf5100.onmicrosoft.com','2024-12-25'),
                ('加藤 義一','y.kato@nf5100.onmicrosoft.com','2026-03-21'),
                ('古田 光宏','m.furuta@nf5100.onmicrosoft.com','2024-09-25'),
                ('浩二郎 吉田','k.yoshida@nf5100.onmicrosoft.com','2024-03-27'),
                ('土江 祐生','y.tsuchie@nf5100.onmicrosoft.com','2024-03-28'),
                ('土沢 歌澄','k.tsuchizawa@nf5100.onmicrosoft.com','2026-10-05'),
                ('大部 理英','r.obu@nf5100.onmicrosoft.com','2025-06-25'),
                ('太田 世那','s.ota@nf5100.onmicrosoft.com','2024-09-04'),
                ('陽子 奥村','y.okumura@nf5100.onmicrosoft.com','2024-03-27'),
                ('宮崎 哲','s.miyazaki@nf5100.onmicrosoft.com','2024-03-27'),
                ('小島 夕季','y.kojima@nf5100.onmicrosoft.com','2026-09-28'),
                ('小林 幸子','s.kobayashi@nf5100.onmicrosoft.com','2026-04-20'),
                ('山中 琉聖','r.yamanaka@nf5100.onmicrosoft.com','2025-03-19'),
                ('山本 壮士郎','s.yamamoto@nf5100.onmicrosoft.com','2026-11-02'),
                ('山田 新之助','s.yamada@nf5100.onmicrosoft.com','2025-03-19'),
                ('山田 紘菜','h.yamada@nf5100.onmicrosoft.com','2025-08-19'),
                ('香奈 岡﨑','k.okazaki@nf5100.onmicrosoft.com','2024-03-27'),
                ('川角 知弘','t.kawasumi@nf5100.onmicrosoft.com','2026-07-28'),
                ('市橋 賢','k.ichihashi@nf5100.onmicrosoft.com','2024-03-27'),
                ('平野 浩太郎','k.hirano@nf5100.onmicrosoft.com','2025-03-19'),
                ('懸崎 諒','r.kakezaki@nf5100.onmicrosoft.com','2026-01-23'),
                ('成田 翔紀','s.narita@nf5100.onmicrosoft.com','2026-01-12'),
                ('日下部 麟乙','r.kusakabe@nf5100.onmicrosoft.com','2026-04-13'),
                ('早川 綾','r.hayakawa@nf5100.onmicrosoft.com','2024-03-28'),
                ('服部 拓也','t.hattori@nf5100.onmicrosoft.com','2024-03-27'),
                ('村上 昌陽','m.murakami@nf5100.onmicrosoft.com','2025-03-31'),
                ('村中 智光','t.muranaka@nf5100.onmicrosoft.com','2024-12-25'),
                ('東川 雄哉','y.higashikawa@nf5100.onmicrosoft.com','2024-09-11'),
                ('松山 慎','s.matsuyama@nf5100.onmicrosoft.com','2026-08-17'),
                ('松浦 吉孝','y.matsuura@nf5100.onmicrosoft.com','2024-06-11'),
                ('林 勇多','y.lin@nf5100.onmicrosoft.com','2025-04-30'),
                ('槙坪 幸来','k.makitsubo@nf5100.onmicrosoft.com','2025-11-06'),
                ('里枝 横井','r.yokoi@nf5100.onmicrosoft.com','2024-03-27'),
                ('美幸 櫻井','m.sakurai@nf5100.onmicrosoft.com','2024-03-27'),
                ('武仲 雅晴','m.takenaka@nf5100.onmicrosoft.com','2026-12-10'),
                ('武田 諒','r.takeda@nf5100.onmicrosoft.com','2025-03-19'),
                ('武藤 瑛美','e.muto@nf5100.onmicrosoft.com','2026-06-01'),
                ('比嘉 優成','y.higa@nf5100.onmicrosoft.com','2026-10-26'),
                ('沖廣 美保子','m.okihiro@nf5100.onmicrosoft.com','2024-05-28'),
                ('清水 裕登','h.shimizu@nf5100.onmicrosoft.com','2024-03-27'),
                ('渡邊 皓貴','k.watanabe@nf5100.onmicrosoft.com','2024-03-27'),
                ('片桐 健成','k.katagiri@nf5100.onmicrosoft.com','2025-11-25'),
                ('田中 美幸','m.tanaka@nf5100.onmicrosoft.com','2024-03-27'),
                ('晶子 田富','a.tadomi@nf5100.onmicrosoft.com','2024-03-27'),
                ('沙江 町田','s.maeda@nf5100.onmicrosoft.com','2024-03-27'),
                ('益川 音々','n.masukawa@nf5100.onmicrosoft.com','2025-03-18'),
                ('省二 相馬','s.souma@nf5100.onmicrosoft.com','2024-03-27'),
                ('有希 福島','y.fukushima@nf5100.onmicrosoft.com','2024-03-27'),
                ('稲葉 有俊','a.inaba@nf5100.onmicrosoft.com','2025-09-25'),
                ('篤志 立石','a.tateishi@nf5100.onmicrosoft.com','2024-03-27'),
                ('竹内 寛','h.takeuchi@nf5100.onmicrosoft.com','2025-03-07'),
                ('筒井 敬士','t.tsutsui@nf5100.onmicrosoft.com','2025-09-11'),
                ('米澤 由莉','y.yonezawa@nf5100.onmicrosoft.com','2026-04-16'),
                ('経 理','keiripc@nf5100.onmicrosoft.com','2024-04-03'),
                ('花木 美有紀','m.hanaki@nf5100.onmicrosoft.com','2026-06-30'),
                ('落合 佑介','y.ochiai@nf5100.onmicrosoft.com','2024-04-23'),
                ('赤廣 英駿','h.ako@nf5100.onmicrosoft.com','2025-01-31'),
                ('越智 紘希','h.ochi@nf5100.onmicrosoft.com','2024-03-27'),
                ('近藤 あかり','a.kondo@nf5100.onmicrosoft.com','2026-07-28'),
                ('道岡 芳夫','y.michioka@nf5100.onmicrosoft.com','2024-03-27'),
                ('野田 泰幸','y.noda@nf5100.onmicrosoft.com','2026-05-14'),
                ('直希 野田','n.noda@nf5100.onmicrosoft.com','2024-03-27'),
                ('金澤 駿','s.kanazawa@nf5100.onmicrosoft.com','2025-11-06'),
                ('大地 鈴木','d.suzuki@nf5100.onmicrosoft.com','2024-03-27'),
                ('長谷川 良江','y.hasegawa@nf5100.onmicrosoft.com','2026-12-18'),
                ('青木 茉莉菜','m.aoki@nf5100.onmicrosoft.com','2026-12-17'),
                ('翔 青木','s.aoki@nf5100.onmicrosoft.com','2024-03-27'),
                ('奕忱 韓','e.kan@nf5100.onmicrosoft.com','2024-03-27'),
                ('高松 孝次','k.takamatsu@nf5100.onmicrosoft.com','2024-03-27'),
                ('和寿 鷲見','k.sumi@nf5100.onmicrosoft.com','2025-10-24'),
            ]
            for _uname, _uemail, _udate in _lc_users:
                conn.execute(
                    "INSERT OR IGNORE INTO license_assignments "
                    "(software_id, employee_name, email, assigned_date) VALUES (?,?,?,?)",
                    (_m365id, _uname, _uemail, _udate)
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
    from api.licenses import licenses_bp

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
    app.register_blueprint(licenses_bp,     url_prefix="/api/licenses")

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
