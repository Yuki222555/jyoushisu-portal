# 情報システム IT ポータル

情報システム部門向けの社内ポータルアプリです。

## 機能

- チームボード（タスク進捗・期限別カンバン・担当者別表示）
- スケジュール管理（日次・週次・チーム全体）
- 社内ドキュメント・マニュアル管理
- PC / スマートフォン セットアップ進捗管理
- 月次Excel出力（担当者別シート）
- クイックリンク・お気に入り管理

データはブラウザの localStorage に保存されます。

---

## ローカル起動

```bash
pip install -r requirements.txt
python app.py
```

ブラウザで `http://localhost:5000` を開いてください。

---

## サーバーデプロイ（192.168.11.160）

### 初回セットアップ

```bash
# サーバーにSSHログイン後
cd /opt
git clone https://github.com/Yuki222555/it-portal.git
cd it-portal
pip3 install -r requirements.txt
pip3 install gunicorn
```

**systemdサービス作成** `/etc/systemd/system/it-portal.service`：

```ini
[Unit]
Description=IT Portal
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/it-portal
ExecStart=/usr/local/bin/gunicorn -w 2 -b 127.0.0.1:5001 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable it-portal
sudo systemctl start it-portal
```

**nginx設定** `/etc/nginx/sites-available/it-portal`：

```nginx
server {
    listen 80;
    server_name 192.168.11.160;

    location /it-portal/ {
        proxy_pass http://127.0.0.1:5001/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/it-portal /etc/nginx/sites-enabled/
sudo nginx -t && sudo nginx -s reload
```

アクセス: `http://192.168.11.160/it-portal/`

---

### GitHub Actions 自動デプロイ設定

GitHubリポジトリの **Settings → Secrets → Actions** に以下を登録：

| シークレット名 | 値 |
|---|---|
| `DEPLOY_HOST` | `192.168.11.160` |
| `DEPLOY_USER` | SSHユーザー名 |
| `DEPLOY_KEY` | SSH秘密鍵（`cat ~/.ssh/id_rsa`） |

登録後、`main` ブランチへのpushで自動デプロイされます。
