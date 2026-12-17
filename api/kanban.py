import os
import time
from collections import defaultdict
from flask import Blueprint, request, jsonify, session
from werkzeug.utils import secure_filename
from db import get_conn

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'uploads', 'kanban')

kanban_bp = Blueprint("kanban", __name__)


def _col(row):
    d = dict(row)
    return {"id": d["id"], "name": d["name"], "color": d["color"], "sortOrder": d["sort_order"]}


def _task(row):
    d = dict(row)
    return {
        "id": d["id"], "columnId": d["column_id"], "title": d["title"],
        "description": d["description"], "assignee": d["assignee"],
        "dueDate": d["due_date"], "coverColor": d["cover_color"],
        "archived": bool(d["archived"]), "sortOrder": d["sort_order"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
        "labels": [],
        "startDate": d["start_date"] if "start_date" in d.keys() else "",
        "dueTime": d["due_time"] if "due_time" in d.keys() else "",
        "repeatRule": d["repeat_rule"] if "repeat_rule" in d.keys() else "送信しない",
        "reminder": d["reminder"] if "reminder" in d.keys() else "",
    }


def _label(row):
    d = dict(row)
    return {"id": d["id"], "name": d["name"], "color": d["color"], "sortOrder": d["sort_order"]}


def _attach_labels(conn, tasks):
    if not tasks:
        return
    ids = [t["id"] for t in tasks]
    ph = ",".join("?" * len(ids))
    rows = conn.execute(
        f"SELECT tl.task_id, l.id, l.name, l.color FROM kb_task_labels tl "
        f"JOIN kb_labels l ON l.id=tl.label_id WHERE tl.task_id IN ({ph}) "
        f"ORDER BY l.sort_order, l.id",
        ids
    ).fetchall()
    lmap = defaultdict(list)
    for r in rows:
        lmap[r["task_id"]].append({"id": r["id"], "name": r["name"], "color": r["color"]})
    for t in tasks:
        t["labels"] = lmap[t["id"]]


# ── カラム ─────────────────────────────────────────────────
@kanban_bp.get("/columns")
def get_columns():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM kb_columns ORDER BY sort_order, id").fetchall()
    return jsonify([_col(r) for r in rows])


@kanban_bp.post("/columns")
def add_column():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name required"), 400
    with get_conn() as conn:
        max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_columns").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO kb_columns (name, color, sort_order) VALUES (?,?,?)",
            (name, data.get("color", "#6b7280"), max_order + 10)
        )
        row = conn.execute("SELECT * FROM kb_columns WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_col(row)), 201


@kanban_bp.put("/columns/<int:cid>")
def update_column(cid):
    data = request.get_json(force=True) or {}
    _KEY_MAP_COL = {"sortOrder": "sort_order"}
    fields = {}
    for k, v in data.items():
        col = _KEY_MAP_COL.get(k, k)
        if col in ("name", "color", "sort_order"):
            fields[col] = v
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE kb_columns SET {sets} WHERE id=?", list(fields.values()) + [cid])
        row = conn.execute("SELECT * FROM kb_columns WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_col(row))


@kanban_bp.delete("/columns/<int:cid>")
def delete_column(cid):
    with get_conn() as conn:
        conn.execute("UPDATE kb_tasks SET column_id=NULL WHERE column_id=?", (cid,))
        conn.execute("DELETE FROM kb_columns WHERE id=?", (cid,))
    return "", 204


# ── タスク ─────────────────────────────────────────────────
@kanban_bp.get("/tasks")
def get_tasks():
    archived = request.args.get("archived", "0")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM kb_tasks WHERE archived=? ORDER BY sort_order, id",
            (1 if archived == "1" else 0,)
        ).fetchall()
        tasks = [_task(r) for r in rows]
        _attach_labels(conn, tasks)
    return jsonify(tasks)


@kanban_bp.post("/tasks")
def add_task():
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title required"), 400
    col_id = data.get("columnId")
    with get_conn() as conn:
        max_order = conn.execute(
            "SELECT COALESCE(MAX(sort_order),0) FROM kb_tasks WHERE column_id IS ?", (col_id,)
        ).fetchone()[0]
        cur = conn.execute(
            "INSERT INTO kb_tasks (column_id, title, description, assignee, due_date, "
            "cover_color, sort_order, created_by) VALUES (?,?,?,?,?,?,?,?)",
            (col_id, title, data.get("description", ""), data.get("assignee", ""),
             data.get("dueDate", ""), data.get("coverColor", ""), max_order + 10,
             session.get("user_id"))
        )
        row = conn.execute("SELECT * FROM kb_tasks WHERE id=?", (cur.lastrowid,)).fetchone()
        tasks = [_task(row)]
        _attach_labels(conn, tasks)
    return jsonify(tasks[0]), 201


TASK_COLS = {"column_id", "title", "description", "assignee", "due_date",
             "cover_color", "archived", "sort_order", "start_date", "due_time",
             "repeat_rule", "reminder"}

_KEY_MAP = {
    "columnId": "column_id", "dueDate": "due_date",
    "coverColor": "cover_color", "sortOrder": "sort_order",
    "startDate": "start_date", "dueTime": "due_time",
    "repeatRule": "repeat_rule",
}


@kanban_bp.put("/tasks/<int:tid>")
def update_task(tid):
    data = request.get_json(force=True) or {}
    fields = {}
    for k, v in data.items():
        col = _KEY_MAP.get(k, k)
        if col in TASK_COLS:
            fields[col] = v
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE kb_tasks SET {sets}, updated_at=datetime('now','localtime') WHERE id=?",
            list(fields.values()) + [tid]
        )
        row = conn.execute("SELECT * FROM kb_tasks WHERE id=?", (tid,)).fetchone()
        if not row:
            return jsonify(error="not found"), 404
        tasks = [_task(row)]
        _attach_labels(conn, tasks)
    return jsonify(tasks[0])


@kanban_bp.delete("/tasks/<int:tid>")
def delete_task(tid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_tasks WHERE id=?", (tid,))
    return "", 204


# ── タスクのラベル設定 ──────────────────────────────────────
@kanban_bp.post("/tasks/<int:tid>/labels")
def set_task_labels(tid):
    data = request.get_json(force=True) or {}
    label_ids = data.get("labelIds", [])
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_task_labels WHERE task_id=?", (tid,))
        for lid in label_ids:
            conn.execute("INSERT OR IGNORE INTO kb_task_labels (task_id, label_id) VALUES (?,?)", (tid, lid))
        row = conn.execute("SELECT * FROM kb_tasks WHERE id=?", (tid,)).fetchone()
        if not row:
            return jsonify(error="not found"), 404
        tasks = [_task(row)]
        _attach_labels(conn, tasks)
    return jsonify(tasks[0])


# ── ラベルマスタ ───────────────────────────────────────────
@kanban_bp.get("/labels")
def get_labels():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM kb_labels ORDER BY sort_order, id").fetchall()
    return jsonify([_label(r) for r in rows])


@kanban_bp.post("/labels")
def add_label():
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_labels").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO kb_labels (name, color, sort_order) VALUES (?,?,?)",
            (data.get("name", ""), data.get("color", "#6b7280"), max_order + 10)
        )
        row = conn.execute("SELECT * FROM kb_labels WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_label(row)), 201


@kanban_bp.put("/labels/<int:lid>")
def update_label(lid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in ("name", "color", "sort_order")}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE kb_labels SET {sets} WHERE id=?", list(fields.values()) + [lid])
        row = conn.execute("SELECT * FROM kb_labels WHERE id=?", (lid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_label(row))


@kanban_bp.delete("/labels/<int:lid>")
def delete_label(lid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_labels WHERE id=?", (lid,))
    return "", 204


# ── コメント ───────────────────────────────────────────────
@kanban_bp.get("/tasks/<int:tid>/comments")
def get_comments(tid):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM kb_comments WHERE task_id=? ORDER BY id", (tid,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@kanban_bp.post("/tasks/<int:tid>/comments")
def add_comment(tid):
    data = request.get_json(force=True) or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify(error="content required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO kb_comments (task_id, author, content) VALUES (?,?,?)",
            (tid, data.get("author", ""), content)
        )
        row = conn.execute("SELECT * FROM kb_comments WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@kanban_bp.put("/tasks/<int:tid>/comments/<int:cid>")
def update_comment(tid, cid):
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    data = request.get_json(force=True) or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify(error="content required"), 400
    with get_conn() as conn:
        conn.execute(
            "UPDATE kb_comments SET content=? WHERE id=? AND task_id=?",
            (content, cid, tid)
        )
        row = conn.execute("SELECT * FROM kb_comments WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(dict(row))


@kanban_bp.delete("/tasks/<int:tid>/comments/<int:cid>")
def delete_comment(tid, cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_comments WHERE id=? AND task_id=?", (cid, tid))
    return "", 204


# ── 通知 ─────────────────────────────────────────────────────────
@kanban_bp.get("/notifications")
def get_notifications():
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    with get_conn() as conn:
        user = conn.execute("SELECT name, notif_read_at FROM users WHERE id=?", (uid,)).fetchone()
        read_at = user["notif_read_at"] if user else None
        user_name = user["name"] if user else ""
        rows = conn.execute("""
            SELECT c.id, c.task_id, c.author, c.content, c.created_at,
                   t.title AS task_title
            FROM kb_comments c
            JOIN kb_tasks t ON t.id = c.task_id
            WHERE (t.created_by = ? OR t.assignee = ?)
              AND t.archived = 0
              AND c.author != ?
            ORDER BY c.created_at DESC
            LIMIT 50
        """, (uid, user_name, user_name)).fetchall()
        notifs = [dict(r) for r in rows]
        unread = sum(1 for n in notifs if not read_at or n["created_at"] > read_at)
    return jsonify({"notifications": notifs, "unreadCount": unread, "readAt": read_at})


@kanban_bp.post("/notifications/read")
def mark_notifications_read():
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET notif_read_at=datetime('now','localtime') WHERE id=?",
            (uid,)
        )
    return jsonify({"ok": True})


# ── チェックリスト ─────────────────────────────────────────────────
@kanban_bp.get("/tasks/<int:tid>/checklists")
def get_checklists(tid):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM kb_checklists WHERE task_id=? ORDER BY sort_order, id", (tid,)).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            items = conn.execute("SELECT * FROM kb_checklist_items WHERE checklist_id=? ORDER BY sort_order, id", (d['id'],)).fetchall()
            d['items'] = [dict(i) for i in items]
            result.append(d)
    return jsonify(result)


@kanban_bp.post("/tasks/<int:tid>/checklists")
def add_checklist(tid):
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_checklists WHERE task_id=?", (tid,)).fetchone()[0]
        cur = conn.execute("INSERT INTO kb_checklists (task_id, title, sort_order) VALUES (?,?,?)",
                           (tid, data.get('title', 'チェックリスト'), max_order + 10))
        d = dict(conn.execute("SELECT * FROM kb_checklists WHERE id=?", (cur.lastrowid,)).fetchone())
        d['items'] = []
    return jsonify(d), 201


@kanban_bp.put("/checklists/<int:cid>")
def update_checklist(cid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in ('title', 'collapsed', 'sort_order')}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE kb_checklists SET {sets} WHERE id=?", list(fields.values()) + [cid])
        row = conn.execute("SELECT * FROM kb_checklists WHERE id=?", (cid,)).fetchone()
        if not row:
            return jsonify(error="not found"), 404
        d = dict(row)
        items = conn.execute("SELECT * FROM kb_checklist_items WHERE checklist_id=? ORDER BY sort_order, id", (cid,)).fetchall()
        d['items'] = [dict(i) for i in items]
    return jsonify(d)


@kanban_bp.delete("/checklists/<int:cid>")
def delete_checklist(cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_checklists WHERE id=?", (cid,))
    return "", 204


@kanban_bp.post("/checklists/<int:cid>/items")
def add_checklist_item(cid):
    data = request.get_json(force=True) or {}
    text = data.get('text', '').strip()
    if not text:
        return jsonify(error="text required"), 400
    with get_conn() as conn:
        max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_checklist_items WHERE checklist_id=?", (cid,)).fetchone()[0]
        cur = conn.execute("INSERT INTO kb_checklist_items (checklist_id, text, sort_order) VALUES (?,?,?)",
                           (cid, text, max_order + 10))
        row = conn.execute("SELECT * FROM kb_checklist_items WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@kanban_bp.put("/checklist-items/<int:iid>")
def update_checklist_item(iid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in ('text', 'done', 'sort_order')}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE kb_checklist_items SET {sets} WHERE id=?", list(fields.values()) + [iid])
        row = conn.execute("SELECT * FROM kb_checklist_items WHERE id=?", (iid,)).fetchone()
        if not row:
            return jsonify(error="not found"), 404
    return jsonify(dict(row))


@kanban_bp.delete("/checklist-items/<int:iid>")
def delete_checklist_item(iid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_checklist_items WHERE id=?", (iid,))
    return "", 204


# ── 添付ファイル ─────────────────────────────────────────────────
@kanban_bp.get("/tasks/<int:tid>/attachments")
def get_attachments(tid):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM kb_attachments WHERE task_id=? ORDER BY sort_order, id", (tid,)).fetchall()
    return jsonify([dict(r) for r in rows])


@kanban_bp.post("/tasks/<int:tid>/attachments")
def add_attachment(tid):
    if 'file' in request.files:
        f = request.files['file']
        if not f.filename:
            return jsonify(error="no file"), 400
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        fname = f"{int(time.time())}_{secure_filename(f.filename)}"
        path = os.path.join(UPLOAD_DIR, fname)
        f.save(path)
        url = f"/static/uploads/kanban/{fname}"
        display = request.form.get('display_text', '') or f.filename
        fsize = os.path.getsize(path)
        with get_conn() as conn:
            max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_attachments WHERE task_id=?", (tid,)).fetchone()[0]
            cur = conn.execute(
                "INSERT INTO kb_attachments (task_id, filename, url, display_text, file_type, file_size, sort_order) VALUES (?,?,?,?,?,?,?)",
                (tid, f.filename, url, display, 'file', fsize, max_order + 10)
            )
            row = conn.execute("SELECT * FROM kb_attachments WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201
    else:
        data = request.get_json(force=True) or {}
        url = data.get('url', '').strip()
        if not url:
            return jsonify(error="url required"), 400
        display = data.get('display_text', '') or url
        with get_conn() as conn:
            max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_attachments WHERE task_id=?", (tid,)).fetchone()[0]
            cur = conn.execute(
                "INSERT INTO kb_attachments (task_id, filename, url, display_text, file_type, sort_order) VALUES (?,?,?,?,?,?)",
                (tid, '', url, display, 'link', max_order + 10)
            )
            row = conn.execute("SELECT * FROM kb_attachments WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201


@kanban_bp.delete("/attachments/<int:aid>")
def delete_attachment(aid):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM kb_attachments WHERE id=?", (aid,)).fetchone()
        if row:
            d = dict(row)
            if d.get('file_type') == 'file' and d.get('url'):
                path = os.path.join(UPLOAD_DIR, os.path.basename(d['url']))
                if os.path.exists(path):
                    os.remove(path)
        conn.execute("DELETE FROM kb_attachments WHERE id=?", (aid,))
    return "", 204
