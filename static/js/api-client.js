/**
 * IT Portal API クライアント
 * localStorage → サーバーAPI 移行用ヘルパー
 *
 * 使い方:
 *   const tasks = await api.board.getTasks();
 *   const task  = await api.board.addTask({personId:1, name:"〇〇対応", status:"未着手"});
 *   await api.board.updateTask(task.id, {percent:50});
 *   await api.board.deleteTask(task.id);
 */

const api = (() => {
  async function request(method, path, body) {
    const opts = {
      method,
      headers: { "Content-Type": "application/json" },
    };
    if (body !== undefined) opts.body = JSON.stringify(body);
    const res = await fetch(path, opts);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }));
      throw Object.assign(new Error(err.error || res.statusText), { status: res.status });
    }
    if (res.status === 204) return null;
    return res.json();
  }

  const get  = (path)        => request("GET",    path);
  const post = (path, body)  => request("POST",   path, body);
  const put  = (path, body)  => request("PUT",    path, body);
  const del  = (path)        => request("DELETE", path);

  // ── チームボード ──────────────────────────────────────────────────────
  const board = {
    getPersons:   ()            => get("/api/board/persons"),
    addPerson:    (name)        => post("/api/board/persons", { name }),
    updatePerson: (id, name)    => put(`/api/board/persons/${id}`, { name }),
    updatePersonOrder: (id, sortOrder) => put(`/api/board/persons/${id}`, { sortOrder }),
    deletePerson: (id)          => del(`/api/board/persons/${id}`),

    getTasks:     (personId)    => get(`/api/board/tasks${personId ? "?personId="+personId : ""}`),
    addTask:      (data)        => post("/api/board/tasks", data),
    updateTask:   (id, data)    => put(`/api/board/tasks/${id}`, data),
    deleteTask:   (id)          => del(`/api/board/tasks/${id}`),

    getPlans:     (personId, date) => get(
      `/api/board/plans?${personId?"personId="+personId:""}${date?"&date="+date:""}`
    ),
    addPlan:      (data)        => post("/api/board/plans", data),
    updatePlan:   (id, data)    => put(`/api/board/plans/${id}`, data),
    deletePlan:   (id)          => del(`/api/board/plans/${id}`),

    getCategories:  ()            => get("/api/board/categories"),
    addCategory:    (data)        => post("/api/board/categories", data),
    updateCategory: (id, data)    => put(`/api/board/categories/${id}`, data),
    deleteCategory: (id)          => del(`/api/board/categories/${id}`),

    getTemplates:   (personId)    => get(`/api/board/templates${personId ? "?personId="+personId : ""}`),
    addTemplate:    (data)        => post("/api/board/templates", data),
    deleteTemplate: (id)          => del(`/api/board/templates/${id}`),
    applyTemplates: (data)        => post("/api/board/apply-templates", data),
  };

  // ── PC機器台帳 ────────────────────────────────────────────────────────
  const devices = {
    list:          ()            => get("/api/devices"),
    get:           (id)          => get(`/api/devices/${id}`),
    add:           (data)        => post("/api/devices", data),
    update:        (id, data)    => put(`/api/devices/${id}`, data),
    remove:        (id)          => del(`/api/devices/${id}`),
    addCheck:      (did, data)   => post(`/api/devices/${did}/checklist`, data),
    updateCheck:   (did, cid, d) => put(`/api/devices/${did}/checklist/${cid}`, d),
    deleteCheck:   (did, cid)    => del(`/api/devices/${did}/checklist/${cid}`),
  };

  // ── 問い合わせ ────────────────────────────────────────────────────────
  const inquiries = {
    list:   (status) => get(`/api/inquiries${status?"?status="+status:""}`),
    add:    (data)   => post("/api/inquiries", data),
    update: (id, d)  => put(`/api/inquiries/${id}`, d),
    remove: (id)     => del(`/api/inquiries/${id}`),
  };

  // ── 議事録 ────────────────────────────────────────────────────────────
  const meetings = {
    list:   ()       => get("/api/meetings"),
    add:    (data)   => post("/api/meetings", data),
    update: (id, d)  => put(`/api/meetings/${id}`, d),
    remove: (id)     => del(`/api/meetings/${id}`),
  };

  // ── スマホ管理 ────────────────────────────────────────────────────────
  const smartphones = {
    list:   ()       => get("/api/smartphones"),
    add:    (data)   => post("/api/smartphones", data),
    update: (id, d)  => put(`/api/smartphones/${id}`, d),
    remove: (id)     => del(`/api/smartphones/${id}`),
  };

  // ── プロジェクト管理 ──────────────────────────────────────────────────
  const projects = {
    list:          ()            => get("/api/projects"),
    add:           (data)        => post("/api/projects", data),
    update:        (id, data)    => put(`/api/projects/${id}`, data),
    remove:        (id)          => del(`/api/projects/${id}`),

    getTasks:      (pid)         => get(`/api/projects/${pid}/tasks`),
    addTask:       (pid, data)   => post(`/api/projects/${pid}/tasks`, data),
    updateTask:    (pid, tid, d) => put(`/api/projects/${pid}/tasks/${tid}`, d),
    deleteTask:    (pid, tid)    => del(`/api/projects/${pid}/tasks/${tid}`),

    getComments:   (pid, tid)         => get(`/api/projects/${pid}/tasks/${tid}/comments`),
    addComment:    (pid, tid, data)   => post(`/api/projects/${pid}/tasks/${tid}/comments`, data),
    deleteComment: (pid, tid, cid)    => del(`/api/projects/${pid}/tasks/${tid}/comments/${cid}`),
  };

  // ── タスクボード (kanban) ─────────────────────────────────────────────
  const kanban = {
    getColumns:    ()            => get("/api/kb/columns"),
    addColumn:     (data)        => post("/api/kb/columns", data),
    updateColumn:  (id, data)    => put(`/api/kb/columns/${id}`, data),
    deleteColumn:  (id)          => del(`/api/kb/columns/${id}`),

    getTasks:      (archived)    => get(`/api/kb/tasks${archived ? "?archived=1" : ""}`),
    addTask:       (data)        => post("/api/kb/tasks", data),
    updateTask:    (id, data)    => put(`/api/kb/tasks/${id}`, data),
    deleteTask:    (id)          => del(`/api/kb/tasks/${id}`),
    setTaskLabels: (tid, ids)    => post(`/api/kb/tasks/${tid}/labels`, {labelIds: ids}),

    getLabels:     ()            => get("/api/kb/labels"),
    addLabel:      (data)        => post("/api/kb/labels", data),
    updateLabel:   (id, data)    => put(`/api/kb/labels/${id}`, data),
    deleteLabel:   (id)          => del(`/api/kb/labels/${id}`),

    getNotifications:  ()          => get("/api/kb/notifications"),
    readNotifications: ()          => post("/api/kb/notifications/read", {}),

    getComments:    (tid)          => get(`/api/kb/tasks/${tid}/comments`),
    addComment:     (tid, data)   => post(`/api/kb/tasks/${tid}/comments`, data),
    updateComment:  (tid, cid, d) => put(`/api/kb/tasks/${tid}/comments/${cid}`, d),
    deleteComment:  (tid, cid)    => del(`/api/kb/tasks/${tid}/comments/${cid}`),

    getChecklists:      (tid)        => get(`/api/kb/tasks/${tid}/checklists`),
    addChecklist:       (tid, data)  => post(`/api/kb/tasks/${tid}/checklists`, data),
    updateChecklist:    (cid, data)  => put(`/api/kb/checklists/${cid}`, data),
    deleteChecklist:    (cid)        => del(`/api/kb/checklists/${cid}`),
    addChecklistItem:   (cid, data)  => post(`/api/kb/checklists/${cid}/items`, data),
    updateChecklistItem:(iid, data)  => put(`/api/kb/checklist-items/${iid}`, data),
    deleteChecklistItem:(iid)        => del(`/api/kb/checklist-items/${iid}`),

    getAttachments:    (tid)        => get(`/api/kb/tasks/${tid}/attachments`),
    addAttachment:     (tid, data)  => post(`/api/kb/tasks/${tid}/attachments`, data),
    deleteAttachment:  (aid)        => del(`/api/kb/attachments/${aid}`),
  };

  // ── マニュアルページ ──────────────────────────────────────────────────────
  const manuals = {
    get:    (key)       => get(`/api/manuals/${key}`),
    update: (key, data) => put(`/api/manuals/${key}`, data),
  };

  // ── セットアップ設定値 ────────────────────────────────────────────────────
  const setupConfig = {
    list:   ()         => get("/api/setup-config"),
    add:    (data)     => post("/api/setup-config", data),
    update: (id, data) => put(`/api/setup-config/${id}`, data),
    remove: (id)       => del(`/api/setup-config/${id}`),
  };

  // ── 認証 ──────────────────────────────────────────────────────────────────
  const auth = {
    login:          (email, password) => post("/api/auth/login", { email, password }),
    me:             ()                => get("/api/auth/me"),
    logout:         ()                => post("/api/auth/logout"),
    changePassword: (password)        => put("/api/auth/me/password", { password }),
    changeColor:    (color)           => put("/api/auth/me/color", { color }),
  };

  // ── ユーザー管理（管理者のみ） ────────────────────────────────────────────
  const users = {
    list:   ()         => get("/api/users"),
    add:    (data)     => post("/api/users", data),
    update: (id, data) => put(`/api/users/${id}`, data),
    remove: (id)       => del(`/api/users/${id}`),
  };

  return { board, devices, inquiries, meetings, smartphones, projects, kanban, auth, users, setupConfig, manuals };
})();
