# 情報システム IT ポータル

エヌバイテクノロジーズ 情報システム課向けの社内管理ポータルです。

## 機能一覧

### タスクボード（カンバン）
- カラム管理・カード追加・ドラッグ&ドロップで並び替え・カラム間移動
- 担当者・ラベル・期限日・カバー色・説明・チェックリスト・添付ファイル・コメント
- 担当・ラベルでの絞り込み、カード全文検索
- 期限日が近いカードを色で警告（7日以内：黄、2日以内：橙、当日/超過：赤）
- アーカイブ・アーカイブ一覧表示
- タスク作成時、ログイン者の苗字を担当に自動セット（担当者マスタと照合）

### スケジュール管理（ボード）
- 担当者別・日付別のタスク管理（時間・実績・カテゴリ）
- 日次／週次ビュー切り替え、カレンダー選択
- AI提案機能：過去の平日パターンから当日スケジュールを自動生成
- **LINE WORKS カレンダー連携**
  - タスクを時間軸プレビューとして表示（8:00〜19:00）
  - ドラッグ&ドロップで時間変更（30分スナップ）
  - 開始時間・お昼休憩（1時間）の設定
  - ▶ 反映ボタンで LINE WORKS カレンダーへ自動登録
  - JWT RS256 認証（サービスアカウント方式）

### 問い合わせ・依頼管理
- 社内からの問い合わせ受付・ステータス管理
- 担当割り当て・返信・クローズ

### PC・機器台帳
- 機器情報の登録・編集・検索
- セットアップ進捗チェックリスト管理

### アカウント管理
- ユーザー登録・編集（管理者のみ）
- パスワード変更・アバター色設定

### ナレッジ・マニュアル
- 手順書・マニュアルの登録・検索・閲覧

---

## 技術スタック

| 項目 | 内容 |
|---|---|
| バックエンド | Python 3.13 / Flask 3.x |
| サーバー | Waitress（本番）/ Flask 開発サーバー（開発） |
| DB | SQLite3（`instance/portal.db`） |
| フロントエンド | Vanilla JS / Single Page Application（`templates/index.html`） |
| 外部連携 | LINE WORKS Calendar API（JWT RS256） |

> **注意：** ORM（SQLAlchemy等）は使用していません。`sqlite3` モジュールを直接使用しています。

---

## セットアップ（Windows）

### 必要なもの
- Python 3.10 以上
- Git

### 手順

```powershell
# リポジトリをクローン
git clone https://github.com/Yuki222555/jyoushisu-portal.git
cd jyoushisu-portal

# 依存パッケージをインストール
pip install -r requirements.txt

# サーバーを起動
python app.py
```

ブラウザで `http://localhost:5000` を開いてください。

初期ログイン情報は管理者に確認してください。

---

## 本番環境

| 項目 | 値 |
|---|---|
| サーバー | Windows PC（社内）|
| URL | `http://192.168.11.129:5000` |
| 起動方法 | `start_server.bat` を実行、またはサービス登録（`install_service.bat`） |
| デプロイ | `main` ブランチへ push → 自動デプロイ |

---

## LINE WORKS 連携設定

プロジェクトルートに `.env` ファイルを作成し、以下を設定してください（git にはコミットされません）：

```
LW_CLIENT_ID=
LW_CLIENT_SECRET=
LW_SERVICE_ACCOUNT=
LW_PRIVATE_KEY=-----BEGIN RSA PRIVATE KEY-----\n...\n-----END RSA PRIVATE KEY-----
LW_DOMAIN_ID=
LW_CALENDAR_ID=primary
LW_USER_MAP={"花木": "hanaki@example.com", "小島": "kojima@example.com"}
```

設定後にサーバーを再起動すると連携が有効になります。  
Developer Console: https://dev.worksmobile.com

---

## 複数人での開発

1. GitHub でコラボレーターを追加（Settings → Collaborators）
2. 各自がリポジトリをクローンして開発
3. 作業前に `git pull`、作業後に `git push`
4. `main` ブランチへの push で本番に自動デプロイ

---

## ディレクトリ構成

```
jyoushisu-portal/
├── app.py                  # Flaskアプリ本体・DB初期化
├── db.py                   # DB接続ユーティリティ
├── requirements.txt        # 依存パッケージ
├── start_server.bat        # 起動スクリプト（Windows）
├── install_service.bat     # Windowsサービス登録
├── .env                    # 認証情報（git管理外）
├── api/
│   ├── auth.py             # 認証（ログイン・ログアウト・パスワード変更）
│   ├── board.py            # スケジュール管理
│   ├── kanban.py           # タスクボード
│   ├── lineworks.py        # LINE WORKS カレンダー連携
│   ├── inquiries.py        # 問い合わせ管理
│   ├── devices.py          # PC・機器台帳
│   ├── manuals.py          # ナレッジ・マニュアル
│   ├── users.py            # ユーザー管理
│   └── ...
├── templates/
│   └── index.html          # フロントエンド（SPA）
├── static/
│   └── uploads/            # アップロードファイル
└── instance/
    └── portal.db           # SQLiteデータベース（git管理外）
```
