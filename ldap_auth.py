# =============================================================
# ldap_auth.py  ─  統一ID認証モジュール
#
# 【本番への差し替え手順】
#   1. このファイルの `_ldap_exists()` 関数だけを書き換える
#   2. requests ライブラリが必要な場合は requirements.txt に追記
#   3. それ以外のファイルは変更不要
#
# 【戻り値の仕様】
#   check_unified_id(uid) -> (ok: bool, error_code: str | None)
#     ok=True               : 在籍確認OK
#     ok=False, 'empty'     : IDが空
#     ok=False, 'not_found' : IDがLDAPに存在しない
# =============================================================


# ─────────────────────────────────────────────────────────────
# ▼ここだけ本番LDAPに差し替える
# ─────────────────────────────────────────────────────────────
def _ldap_exists(uid: str) -> bool:
    """
    社内LDAPで uid が在籍者として存在するか確認する。

    【スタブ実装】
      常に True を返す（LDAPへの接続なし）。
      本番環境では下記のように社内APIを呼び出すこと。

    【本番実装例】
      import requests
      resp = requests.get(
          f"https://ldap.example.com/api/users/{uid}/exists",
          headers={"X-API-Key": "YOUR_API_KEY"},
          timeout=3,
      )
      # 存在するIDなら200+中身あり、存在しないなら空が返る想定
      return resp.status_code == 200 and bool(resp.json())
    """
    # スタブ：本番差し替え時はこの行を削除してLDAP APIの呼び出しに置き換える
    return True
# ─────────────────────────────────────────────────────────────


def check_unified_id(uid: str) -> tuple[bool, str | None]:
    """
    統一IDの妥当性を確認し、(ok, error_code) を返す。

    error_code:
        None          OK
        'empty'       IDが空
        'not_found'   IDがLDAPに存在しない
    """
    if not uid:
        return False, 'empty'

    if not _ldap_exists(uid):
        return False, 'not_found'

    return True, None


# エラーコード → 日本語メッセージ
LDAP_ERROR_MESSAGES: dict[str, str] = {
    'empty'    : '統一IDを入力してください。',
    'not_found': '統一IDが見つかりません。正しいIDを入力してください。',
}


def ldap_error_message(error_code: str) -> str:
    """error_code を日本語メッセージに変換する。"""
    return LDAP_ERROR_MESSAGES.get(error_code, '統一IDの確認に失敗しました。')
