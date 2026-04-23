# 社内アンケートWebアプリ

労働組合向け要望投稿・賛成システム（Flask + SQLite）

---

## ディレクトリ構成

```
ankeeet/
├── app.py            # Flaskエントリーポイント（ルート登録・起動）
├── config.py         # 定数・設定（年代/カテゴリ選択肢、上限値）
├── database.py       # DB接続・テーブル初期化
├── ldap_auth.py      # ★ 統一ID認証（LDAP差し替えはここだけ）
├── routes/
│   ├── opinions.py   # 意見 CRUD API・履歴取得
│   └── agrees.py     # 賛成・賛成取り消し API
├── templates/
│   └── index.html    # フロントエンド（HTML/CSS/JS 単一ファイル）
├── requirements.txt
└── survey.db         # SQLiteデータベース（初回起動時に自動生成）
```

---

## セットアップ & 起動

```bash
cd C:\MCP_Learning\chapter01\ankeeet

# venv 作成 & 有効化（初回のみ）
python -m venv venv
venv\Scripts\activate

# 依存ライブラリのインストール
pip install -r requirements.txt

# 起動
python app.py
```

ブラウザで → **http://localhost:5000**

---

## 機能一覧

| 機能 | 詳細 |
|------|------|
| 統一ID入力 | LDAP連携で在籍確認（空欄・存在しないIDで異なる警告） |
| 年代選択 | 10代〜60代以上のプルダウン |
| カテゴリ選択 | 6カテゴリのプルダウン |
| 意見投稿 | 1ユーザー最大3回まで |
| 賛成 | 1ユーザー最大3回まで（自分の意見・重複不可） |
| 賛成取り消し | 賛成済みボタンを再クリックで取り消し |
| 編集 | 自分の意見のみ。編集後は賛成数リセット・履歴保存 |
| 削除 | 自分の意見のみ。削除前の内容を履歴に保存 |
| 並び替え | 新着順▲▼ / 賛成数順▲▼ のトグル切り替え |
| カテゴリフィルター | プルダウンでカテゴリ絞り込み |
| 自分の投稿のみ | ボタンで自分の投稿だけ表示 |

---

## LDAP連携への差し替え方法

**`ldap_auth.py` の `_ldap_exists()` 関数だけを書き換えるだけです。**
それ以外のファイルは変更不要です。

```python
# ldap_auth.py の _ldap_exists() を以下に差し替える

import requests

def _ldap_exists(uid: str) -> bool:
    resp = requests.get(
        f"https://ldap.example.com/api/users/{uid}/exists",
        headers={"X-API-Key": "YOUR_API_KEY"},
        timeout=3,
    )
    return resp.status_code == 200 and resp.json().get("exists") is True
```

### 統一IDエラーの種類

| エラーコード | 状況 | 表示メッセージ |
|---|---|---|
| `empty` | IDが空欄 | 統一IDを入力してください。 |
| `not_found` | IDが存在しない | 統一IDが見つかりません。正しいIDを入力してください。 |
| `unavailable` | LDAP接続不可 | 認証サーバーに接続できません。しばらく待ってから再試行してください。 |

---

## 本番運用時の注意

- `app.run(debug=True)` を `debug=False` に変更し、Gunicorn等のWSGIサーバーを使用
- `survey.db` のバックアップを定期的に取得
- LDAP APIキーは環境変数で管理（`config.py` または `.env` ファイル）
